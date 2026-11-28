"""Interactive terminal test for the complete Phase 3 RAG pipeline.

Run from project root:
    python -m phase3_rag.cli
"""
from phase2_router.config import DISCLAIMER
from .pipeline import RAGPipeline

def main():
    pipeline = RAGPipeline()
    has_llm = pipeline.llm.is_available()
    print("=" * 65)
    print(f"HDFC Mutual Fund Assistant - Terminal Test ({DISCLAIMER})")
    print(f"Groq LLM Active: {'YES (' + pipeline.llm.model + ')' if has_llm else 'NO (running in local retrieval mode)'}")
    print("Type your question below (or 'exit' to quit):")
    print("=" * 65 + "\n")

    while True:
        try:
            q = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not q:
            continue
        if q.lower() in {"exit", "quit"}:
            break

        resp = pipeline.answer(q)
        print(f"\nBot [{resp.kind}]:")
        print(resp.text)
        print(f"\nSource: {resp.source_url}\n")
        print("-" * 65 + "\n")

if __name__ == "__main__":
    main()
