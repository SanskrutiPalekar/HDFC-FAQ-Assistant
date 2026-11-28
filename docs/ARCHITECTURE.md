# HDFC Mutual Fund Facts Assistant: RAG Architecture (Phase-wise)

> **Scope:** A facts-only chatbot that answers questions about HDFC Mutual Fund schemes (expense ratio, exit load, minimum SIP, ELSS lock-in, riskometer, benchmark, statement downloads) using only a fixed list of public pages. Every answer cites **exactly one** source link. Opinion and portfolio questions get a polite refusal.
>
> **Design rule:** you mentioned credit limits, so the design keeps paid LLM calls to a minimum. Most questions are answered from a pre-extracted fact table without calling an LLM. The LLM only handles phrasing and fallback cases.

---

## 1. Source Corpus (fixed allow-list)

| # | URL | Type | Used for |
|---|-----|------|----------|
| S1 | https://groww.in/mutual-funds/amc/hdfc-mutual-funds | AMC overview | Scheme list, AMC-level facts |
| S2 | https://groww.in/mutual-funds/hdfc-equity-fund-direct-growth | Scheme page | Scheme facts |
| S3 | https://groww.in/mutual-funds/hdfc-nifty-50-index-fund-direct-growth | Scheme page | Scheme facts |
| S4 | https://groww.in/mutual-funds/hdfc-large-cap-fund-direct-growth | Scheme page | Scheme facts |
| S5 | https://groww.in/mutual-funds/hdfc-elss-tax-saver-fund-direct-plan-growth | Scheme page | Scheme facts + ELSS lock-in |
| S6 | https://www.hdfcfund.com/services/additional-info/request-statement | How-to (official AMC) | "How to download statement / capital-gains statement?" |
| S7 | https://www.amfiindia.com/spages/NAVAll.txt | Official daily NAV feed (AMFI) | Latest NAV |
| S8 | *(to be confirmed)* Educational link, e.g. SEBI investor site https://investor.sebi.gov.in/ | Education | Link used in refusals |

### 1.1 Source verification (checked 2026-11-28)

| Source | HTTP | Machine-readable? | Notes |
|--------|------|-------------------|-------|
| S1 AMC page | 200 | Yes (`__NEXT_DATA__`) | OK |
| S2 `hdfc-equity-fund-direct-growth` | 200 | Yes | ⚠️ The scheme is now named **HDFC Flexi Cap Fund**. "HDFC Equity Fund" must be an alias |
| S3 Nifty 50 Index | 200 | Yes | OK |
| S4 Large Cap | 200 | Yes | OK |
| S5 ELSS Tax Saver | 200 | Yes | OK, `lock_in.years = 3` |
| S6 hdfcfund.com statement page | **403** | No (blocks bots) | Don't scrape it. Use a **manually curated** how-to entry that cites this URL (see 3.1) |
| S7 AMFI NAVAll.txt | 200 | Yes (`;`-separated text) | All 4 schemes present, matched by scheme code |

**Sample values extracted from the pages (proves the parser approach works; not final data):**

| Scheme | AMFI code | Expense ratio | Exit load | Min SIP | Lock-in | Riskometer | Benchmark | NAV (27-Nov-2026) |
|--------|-----------|---------------|-----------|---------|---------|------------|-----------|-------------------|
| HDFC Flexi Cap (Equity) | 118955 | 0.74% | 1% if redeemed within 1 year | ₹100 | – | Very High | NIFTY 500 TRI | 2410.362 |
| HDFC Nifty 50 Index | 119063 | 0.29% | 0.25% if redeemed within 3 days | ₹100 | – | Very High | NIFTY 50 TRI | 250.6973 |
| HDFC Large Cap | 119018 | 0.98% | 1% if redeemed within 1 year | ₹100 | – | Very High | NIFTY 100 TRI | 1283.744 |
| HDFC ELSS Tax Saver | 119060 | 1.18% | Nil | ₹500 | 3 years | Very High | NIFTY 500 TRI | 1576.718 |

> [!NOTE]
> Groww is a third-party distributor platform. For this project it's accepted as a "public source" for scheme facts. The official sources (hdfcfund.com, AMFI) are used for statements and NAV.

---

## 2. High-level Architecture

```mermaid
flowchart LR
    subgraph Offline["Offline ingestion (run manually / weekly)"]
        A[Allow-listed URLs] --> B[Fetcher]
        B --> C["Parser (HTML + embedded JSON)"]
        C --> D[Structured Fact Extractor]
        C --> E[Text Chunker]
        D --> F[("facts.json")]
        E --> G["Local Embeddings (free)"]
        G --> H[("Vector index: FAISS / Chroma")]
    end

    subgraph Online["Online query path"]
        U[User question] --> R[Guardrail / Intent Router]
        R -- advice / opinion --> X[Refusal template + edu link]
        R -- out of scope --> Y[Polite 'facts-only' reply]
        R -- factual --> S[Scheme + Attribute Resolver]
        S -- hit in facts.json --> T[Template Answer + source URL]
        S -- miss --> V[Retriever top-k chunks]
        V --> L["LLM (cheap tier) grounded answer"]
        L --> W[Citation Validator]
        T --> Z[Response]
        W --> Z
        X --> Z
        Y --> Z
    end
    S -- attribute = NAV --> N[NAV Service]
    N --> T
    AM[("AMFI NAVAll.txt, cached daily")] --> N
    F --> S
    H --> V
```

### Why a hybrid (fact table + RAG)?
- About 90% of expected questions are of the form *attribute × scheme*. A lookup table answers them **deterministically, instantly, and at no cost**, and the citation is guaranteed to be correct.
- RAG + LLM is kept only for free-form questions (e.g., "What does the riskometer level mean for HDFC Equity Fund?").

---

## 3. Components

### 3.1 Ingestion (offline)
| Component | Responsibility | Tech (low-cost) |
|-----------|----------------|-----------------|
| Fetcher | Download allow-listed URLs only, cache raw HTML to `data/raw/` with a timestamp | `httpx` / `requests`; Playwright only if needed |
| Parser | Groww pages are Next.js, so parse the embedded `__NEXT_DATA__` JSON first and fall back to visible HTML text | `BeautifulSoup`, `json` |
| Fact Extractor | Map fields to a fixed schema (below) | Rule-based; no LLM |
| Chunker | ~300–500 token chunks with metadata `{url, scheme, section}` | Simple splitter |
| Embedder | Local model, no API cost | `sentence-transformers/all-MiniLM-L6-v2` or `bge-small-en` |
| Vector Store | Tiny corpus, kept on local disk | FAISS or Chroma (persistent) |

**Curated how-to entries (`data/howto.yaml`):** hdfcfund.com returns 403 to scripts, so statement/capital-gains steps are written by hand from the page. Each entry has `question_patterns`, `answer_steps`, `source_url: S6`, and `verified_on` date. Same approach for any other page that blocks bots.

**Fact schema (`facts.json`):** includes `amfi_code` so NAV can be joined with the AMFI feed.
```json
{
  "scheme_id": "hdfc-equity-fund-direct-growth",
  "scheme_name": "HDFC Flexi Cap Fund Direct Growth",
  "aliases": ["hdfc equity fund", "hdfc flexi cap"],
  "category": "Equity - Flexi Cap",
  "expense_ratio": "x.xx%",
  "exit_load": "1% if redeemed within 1 year",
  "min_sip": "₹100",
  "min_lumpsum": "₹100",
  "lock_in": null,
  "riskometer": "Very High",
  "benchmark": "NIFTY 500 TRI",
  "source_url": "https://groww.in/mutual-funds/hdfc-equity-fund-direct-growth",
  "as_of": "2026-11-28"
}
```

### 3.2 Guardrail / Intent Router (online, no LLM by default)
Three intents: `FACTUAL`, `ADVICE`, `OUT_OF_SCOPE`.
1. **Rules first:** keyword/regex lists, e.g. advice terms (`should I`, `buy`, `sell`, `better`, `best`, `recommend`, `returns will`, `portfolio`, `switch`, `worth it`) and factual attribute terms (`expense ratio`, `exit load`, `sip`, `lock-in`, `riskometer`, `benchmark`, `statement`, `capital gains`).
2. **Optional fallback:** if the rules can't decide, make one cheap LLM classification call (about 50 tokens out). This can be disabled.

### 3.3 Scheme + Attribute Resolver
- Fuzzy-match the scheme name against `aliases` using `rapidfuzz`.
- Map the attribute through a synonym dictionary (e.g., "TER" → `expense_ratio`, "risk level" → `riskometer`).
- If the scheme is missing or ambiguous, ask a clarifying question listing the 3 supported schemes. This costs nothing.

### 3.4 Answer Generation
- **Path A (fact hit):** fill a template, e.g. *"The expense ratio of HDFC Large Cap Fund (Direct, Growth) is X% (as of DATE). Source: <url>"*
- **Path B (RAG):** retrieve the top 3 chunks, then call the LLM with a strict prompt: *answer only from the context, 2–3 sentences, no advice, return the single most relevant source URL, and reply "I don't have that information" if the context doesn't contain the answer.*
- **LLM choice (decided): Groq** using the `groq` Python SDK. Default model `llama-3.1-8b-instant` (cheapest/fastest), with optional upgrade to `llama-3.3-70b-versatile` set in `.env`. Settings: `max_tokens≈200`, `temperature=0`. API key goes in `GROQ_API_KEY` (never committed). Respect free-tier rate limits with retry + backoff.

### 3.5 Citation Validator
- Every response must contain **exactly one** URL, and that URL must be in the allow-list.
- If the LLM output has no URL or an unknown one, replace it with the `url` of the top retrieved chunk.
- If no grounded answer exists, return a fallback reply plus the scheme's page link.

### 3.6 Refusal Policy
Template, with no LLM call:
> "I can only share factual information about mutual fund schemes and can't give investment advice or recommendations. To learn how to evaluate funds yourself, see: <S6 educational link>"

### 3.7 Response Cache
- Cache key: normalized `(intent, scheme_id, attribute)` or a hash of the question, stored in a SQLite or JSON file.
- Repeat questions never call the LLM.

### 3.8 UI (tiny), decided: Streamlit
- **Streamlit** (`st.chat_input` / `st.chat_message`, one file, free hosting on Streamlit Community Cloud; Groq key goes in `st.secrets`).
- Elements:
  - Welcome line: *"Hi! I answer factual questions about HDFC Mutual Fund schemes."*
  - 3 clickable example questions:
    1. "What is the expense ratio of HDFC Large Cap Fund?"
    2. "What is the exit load of HDFC Equity Fund?"
    3. "What is the minimum SIP for HDFC Nifty 50 Index Fund?"
  - Persistent note: **"Facts-only. No investment advice."**
  - Each answer shows the source link as a clickable footer line.

### 3.9 NAV Service (live-ish data)
NAV changes **every business day**, so storing it in `facts.json` would make it stale.
- **Source:** AMFI `NAVAll.txt` (official, free, no API key). It's published nightly after market close.
- **Flow:** on a NAV question, load the cached file; if the cache date is older than today, re-download it once (one HTTP call, ~1.5 MB, no LLM). Find the row by `amfi_code`.
- **Answer template:** *"The NAV of HDFC Large Cap Fund (Direct, Growth) was ₹1283.744 as of 27-Nov-2026. Source: https://www.amfiindia.com/spages/NAVAll.txt"*
- **Always show the NAV date.** NAV is a past, published value, never "today's price".
- **Guardrail:** questions like "Will NAV go up?", "Is NAV low, should I buy?", or "Is a lower NAV better?" are **advice** and get refused. Optional: one educational line saying NAV alone doesn't indicate value.
- **Fallback:** if AMFI is unreachable, use the `nav` / `nav_date` from the last Groww ingest and cite the scheme page.

---

## 4. Suggested Project Structure (for later phases)
```
Groww- HDFC App/
├── docs/ARCHITECTURE.md
├── config/sources.yaml        # allow-listed URLs + roles
├── data/raw/                  # cached HTML
├── data/facts.json            # structured facts
├── data/index/                # FAISS/Chroma
├── src/
│   ├── ingest/ (fetch.py, parse.py, extract_facts.py, chunk_embed.py)
│   ├── core/   (router.py, resolver.py, retriever.py, generator.py, citation.py, cache.py)
│   ├── prompts/ (system.txt, refusal.txt)
│   └── app.py                 # Streamlit UI
├── tests/ (golden_qa.yaml, test_router.py, test_citation.py)
├── .env.example
└── requirements.txt
```

---

## 5. Phase-wise Development Plan

```mermaid
flowchart LR
    P0[Phase 0: Setup and Sources] --> P1[Phase 1: Ingestion and Fact Table]
    P1 --> P2[Phase 2: Router and Fact Answers]
    P2 --> P3[Phase 3: RAG Fallback with LLM]
    P3 --> P4[Phase 4: UI]
    P4 --> P5[Phase 5: Evaluation and Hardening]
    P5 --> P6[Phase 6: Deploy and Refresh]
```

| Phase | Goal | Deliverables | LLM credits used | Exit criteria |
|-------|------|--------------|------------------|---------------|
| **0. Setup & Sources** | Lock scope | `sources.yaml` (S1–S8), repo skeleton, `.env.example` (`GROQ_API_KEY`) | 0 | Educational link (S8) confirmed |
| **1. Ingestion & Fact Table** | Turn pages into data | Fetcher, `__NEXT_DATA__` parser, `facts.json` for 4 schemes (with `amfi_code`), hand-curated `howto.yaml`, AMFI NAV loader, local vector index | 0 (local embeddings) | Every schema field filled or explicitly `null`; manually checked against the live pages |
| **2. Router + Fact Answers** | Answer most questions with no LLM | Rule-based router, fuzzy resolver, templates, refusal template, citation validator | 0 | 100% correct on a golden set of ~30 attribute questions; 100% of advice prompts refused |
| **3. RAG Fallback** | Handle free-form questions | Retriever, grounded prompt, LLM adapter (Gemini Flash/Groq), cache | Low (dev testing only, ~50–100 calls) | Grounded answers with a valid single citation; says "don't know" when unsupported |
| **4. UI** | Tiny chat UI | Streamlit app with welcome line, 3 examples, disclaimer, citation footer | 0 | Manual run-through of all example flows |
| **5. Evaluation & Hardening** | Quality and safety | `golden_qa.yaml` (factual, advice, out-of-scope, prompt-injection), automated tests, logging | Low | ≥95% factual accuracy, 100% citation presence, 0 advice leaks |
| **6. Deploy & Refresh** | Ship it | Streamlit Cloud deploy, re-ingestion script (manual or weekly), "as of" date shown in answers | 0 | Public URL works; refresh updates `facts.json` |

---

## 6. Credit-Saving Measures (summary)
1. **Fact table first:** most answers make zero LLM calls.
2. **Local embeddings:** no embedding API cost.
3. **Rule-based guardrails:** refusals make no LLM call.
4. **Response cache:** repeat questions are free.
5. **Short prompts:** top 3 chunks, `max_tokens≈200`, `temperature=0`.
6. **Free-tier models:** Gemini Flash-Lite or Groq. The provider can be swapped through config.
7. **Offline ingestion:** pages are scraped once and re-scraped only when needed.

---

## 7. Risks & Mitigations
| Risk | Mitigation |
|------|-----------|
| Groww page layout/JSON changes | Parser has a fallback to visible text; facts validated by a schema check after each ingest |
| Stale numbers (expense ratio changes) | Show an "as of <date>" line in every answer; re-ingestion script |
| Scraping terms / robots.txt | Fetch only the few allow-listed pages, with low frequency, and cache them locally; prefer hdfcfund.com / AMFI where possible |
| Hallucination in RAG path | Strict grounded prompt, citation validator, "don't know" fallback |
| Advice slipping through | Rules + golden-set tests that include adversarial phrasing |
| Prompt injection | System prompt ignores instructions inside user text; output passes through the validator |

---

## 8. Decisions
| Item | Status |
|------|--------|
| LLM provider | ✅ Groq (`llama-3.1-8b-instant` default) |
| UI | ✅ Streamlit |
| ELSS page | ✅ S5 added |
| Statement page | ✅ S6 added (curated manually because the site returns 403 to scripts) |
| NAV | ✅ AMFI daily feed (S7) |
| Educational link for refusals (S8) | ⏳ Proposed: https://investor.sebi.gov.in/ (needs your confirmation) |
