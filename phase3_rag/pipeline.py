"""Complete RAG pipeline: Phase 2 rule router -> Cache check -> Semantic retrieval -> Groq LLM -> Citation enforcement."""
import re
from phase2_router.engine import Engine, Response
from phase2_router.citation import enforce_single_citation
from . import config, prompts
from .cache import RAGCache
from .retriever import Retriever
from .llm import GroqClient

SOURCE_EXTRACT_RE = re.compile(r"SOURCE:\s*(https?://\S+)", re.I)

class RAGPipeline:
    def __init__(self, groq_key: str | None = None):
        self.engine = Engine()
        self.cache = RAGCache()
        self.retriever = Retriever()
        self.llm = GroqClient(api_key=groq_key)

    def answer(self, question: str) -> Response:
        # Step 1: Run through Phase 2 rule/fact engine first (zero tokens)
        resp = self.engine.answer(question)

        # If Phase 2 handled it definitively (fact, nav, howto, refusal, pii, greeting, clarify),
        # return immediately without touching Groq or vector search.
        if not resp.needs_llm and resp.kind != "not_found":
            return resp

        # Step 2: Check persistent RAG cache
        cached = self.cache.get(question)
        if cached:
            return Response(
                text=cached["answer_text"],
                source_url=cached["source_url"],
                kind="rag_cached",
                needs_llm=False,
            )

        # Step 3: Semantic retrieval
        chunks = self.retriever.retrieve(question, top_k=config.TOP_K)
        if not chunks or chunks[0]["score"] < config.SIMILARITY_THRESHOLD:
            # Query is out of scope / unrelated to any scheme chunks
            return resp

        top_url = chunks[0]["source_url"]

        # Step 4: If Groq is not configured or unavailable, return the top chunk text as grounded answer
        if not self.llm.is_available():
            fallback_text = (
                f"Based on official documents: {chunks[0]['text']}"
            )
            clean_text, valid_url = enforce_single_citation(fallback_text, top_url, config.GENERAL_URL)
            self.cache.set(question, clean_text, valid_url)
            return Response(
                text=clean_text,
                source_url=valid_url,
                kind="rag_retrieval_only",
                needs_llm=False,
            )

        # Step 5: Groq LLM Call
        user_prompt = prompts.format_context_prompt(question, chunks)
        try:
            raw_output = self.llm.generate(prompts.SYSTEM_PROMPT, user_prompt)
        except Exception as exc:
            # On LLM error, gracefully fall back to top retrieved chunk
            fallback_text = f"Based on official documents: {chunks[0]['text']}"
            clean_text, valid_url = enforce_single_citation(fallback_text, top_url, config.GENERAL_URL)
            return Response(
                text=clean_text,
                source_url=valid_url,
                kind="rag_fallback",
                needs_llm=False,
            )

        # Step 6: Parse and enforce single citation
        match = SOURCE_EXTRACT_RE.search(raw_output)
        extracted_url = match.group(1).rstrip(".") if match else top_url
        clean_body = SOURCE_EXTRACT_RE.sub("", raw_output).strip()

        # Fallback if LLM generated an empty string or trivial non-answer
        if not clean_body or len(clean_body) < 15:
            clean_body = (
                "I can only answer factual questions about HDFC Mutual Fund schemes and official statements. "
                "I do not have access to external banking services or other bank accounts."
            )

        clean_text, valid_url = enforce_single_citation(clean_body, extracted_url, top_url)

        # Cache the validated response if it has content
        if clean_text:
            self.cache.set(question, clean_text, valid_url)

        return Response(
            text=clean_text,
            source_url=valid_url,
            kind="rag_llm",
            needs_llm=False,
        )
