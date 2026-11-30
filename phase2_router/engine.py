"""Phase 2 engine: question -> Response (text + exactly one source link). No LLM.

Decision order:
  empty -> PII -> greeting -> advice (refuse) -> how-to -> returns -> scheme/attribute facts
Anything it cannot answer is marked needs_llm=True so Phase 3 can try RAG.
"""
import re
from dataclasses import dataclass, field

from . import answers, config, intents, resolver
from .citation import enforce_single_citation
from .data_store import DataStore


@dataclass
class Response:
    text: str
    source_url: str
    kind: str                       # fact | nav | overview | howto | refusal | returns | clarify | greeting | pii | not_found
    scheme_id: str | None = None
    attributes: list = field(default_factory=list)
    needs_llm: bool = False         # True -> Phase 3 RAG may improve this answer

    def render(self) -> str:
        return f"{self.text}\n\nSource: {self.source_url}"


class Engine:
    def __init__(self, store: DataStore | None = None):
        self.store = store or DataStore()
        self.scheme_names = [f["display_name"] for f in self.store.facts]

    def _reply(self, text, url, kind, fallback=config.GENERAL_URL, **kw) -> Response:
        text, url = enforce_single_citation(text, url, fallback)
        return Response(text=text, source_url=url, kind=kind, **kw)

    def answer(self, question: str) -> Response:
        q = (question or "").strip()
        if not q:
            return self._reply(answers.GREETING, config.GENERAL_URL, "greeting")
        if intents.has_pii(q):
            return self._reply(answers.PII_WARNING, config.GENERAL_URL, "pii")
        if intents.is_greeting(q):
            return self._reply(answers.GREETING, config.GENERAL_URL, "greeting")
        if intents.is_advice(q):
            return self._reply(answers.REFUSAL, config.EDUCATION_URL, "refusal")

        # Check for external bank accounts or personal banking services (e.g. ICICI, SBI)
        other_bank = re.search(
            r"\b(icici|sbi|axis(?:\s*bank)?|kotak|pnb|bob|bank of baroda|canara|yes bank|indusind|idfc)\b",
            q,
            re.I
        )
        if other_bank:
            bank_name = other_bank.group(1).upper()
            statement_url = "https://www.hdfcfund.com/services/additional-info/request-statement"
            text = (
                f"I can only answer factual questions about HDFC Mutual Fund schemes and official statements. "
                f"I do not have access to {bank_name} or personal bank account services."
            )
            return self._reply(text, statement_url, "out_of_scope")

        schemes = resolver.find_schemes(q, self.store.facts)
        attrs = resolver.find_attributes(q)

        # Check for explicitly unsupported schemes (e.g. Mid Cap, Small Cap, etc.)
        unsupported = re.search(
            r"\b(mid\s*cap|small\s*cap|multi\s*cap|large\s*&\s*mid\s*cap|hybrid|arbitrage|debt|liquid|overnight|gold|balanced\s*advantage)\b",
            q,
            re.I
        )
        if unsupported and not schemes:
            return self._reply(
                answers.unsupported_scheme(unsupported.group(1), self.scheme_names),
                config.GENERAL_URL,
                "unsupported",
            )

        # If multiple schemes mentioned, ask to specify one scheme at a time
        if len(schemes) > 1:
            names = [self.store.by_id[s]["display_name"] for s in schemes]
            return self._reply(answers.one_scheme_at_a_time(names), config.GENERAL_URL, "clarify", attributes=attrs)

        # If a single scheme AND attribute were both identified, prioritize answering the specific scheme fact
        if len(schemes) == 1 and attrs:
            f = self.store.by_id[schemes[0]]
            if attrs[0] == "nav":
                nav = self.store.get_nav(f)
                text = answers.nav_answer(f, nav)
                if len(attrs) > 1:
                    text += " Please ask about the other details separately."
                return self._reply(text, f["source_url"], "nav",
                                   fallback=f["source_url"], scheme_id=f["scheme_id"], attributes=["nav"])

            page_attrs = [a for a in attrs if a != "nav"]
            text, missing = answers.facts_answer(page_attrs, f)
            if "nav" in attrs:
                text += " Ask me separately for the latest NAV."
            return self._reply(text, f["source_url"], "fact", fallback=f["source_url"], scheme_id=f["scheme_id"],
                               attributes=page_attrs, needs_llm=bool(missing))

        # Check how-to / concept definitions (e.g. what is ELSS, what is NAV, how to download statement)
        howto = intents.match_howto(q, self.store.howto)
        if howto:
            return self._reply(howto["answer"], howto["source_url"], "howto")

        if intents.asks_returns(q):
            url = self.store.by_id[schemes[0]]["source_url"] if len(schemes) == 1 else config.GENERAL_URL
            return self._reply(answers.RETURNS_REFUSAL, url, "returns")

        if len(schemes) > 1:
            names = [self.store.by_id[s]["display_name"] for s in schemes]
            return self._reply(answers.one_scheme_at_a_time(names), config.GENERAL_URL, "clarify", attributes=attrs)

        if not schemes:
            if attrs:
                # If asking for NAV without specifying a scheme, show actual NAVs for all 4 funds!
                if "nav" in attrs:
                    return self._reply(
                        answers.all_navs_answer(self.store.facts, self.store),
                        config.p1.AMC_PAGE["url"],
                        "nav",
                        attributes=["nav"],
                    )
                return self._reply(answers.clarify_scheme(self.scheme_names, attrs), config.GENERAL_URL,
                                   "clarify", attributes=attrs)
            return self._reply(answers.not_found(self.scheme_names), config.GENERAL_URL, "not_found", needs_llm=True)

        f = self.store.by_id[schemes[0]]
        if not attrs:
            return self._reply(answers.overview_answer(f), f["source_url"], "overview", scheme_id=f["scheme_id"])

        # NAV has a different source (AMFI) - answer it on its own to keep one citation.
        if attrs[0] == "nav":
            nav = self.store.get_nav(f)
            text = answers.nav_answer(f, nav)
            if len(attrs) > 1:
                text += " Please ask about the other details separately."
            return self._reply(text, nav["source_url"] if nav else f["source_url"], "nav",
                               fallback=f["source_url"], scheme_id=f["scheme_id"], attributes=["nav"])

        page_attrs = [a for a in attrs if a != "nav"]
        text, missing = answers.facts_answer(page_attrs, f)
        if "nav" in attrs:
            text += " Ask me separately for the latest NAV."
        return self._reply(text, f["source_url"], "fact", fallback=f["source_url"], scheme_id=f["scheme_id"],
                           attributes=page_attrs, needs_llm=bool(missing))


_engine = None


def answer(question: str) -> Response:
    """Convenience wrapper with a shared Engine instance."""
    global _engine
    if _engine is None:
        _engine = Engine()
    return _engine.answer(question)
