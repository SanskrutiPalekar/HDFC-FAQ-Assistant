# 📈 HDFC Mutual Fund Facts Assistant

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://hdfc-faq-assistant.streamlit.app/)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

> A deterministic, low-cost, facts-only RAG assistant that answers questions about HDFC Mutual Fund schemes (expense ratio, exit load, minimum SIP, ELSS lock-in, riskometer, benchmark, live NAV, and statement downloads) with 100% citation grounding and strict guardrails.

🔗 **Live Application:** [https://hdfc-faq-assistant.streamlit.app/](https://hdfc-faq-assistant.streamlit.app/)

---

## 🚀 Key Highlights

- **🎯 100% Fact-Grounded Answers:** Answers are sourced strictly from official verified pages (Groww, AMFI, and HDFCFund.com). Every factual answer cites **exactly one** verifiable source URL.
- **🛡️ Strict Regulatory Guardrails:** Refuses portfolio advice, stock picking, or buy/sell recommendations with a polite disclaimer and educational link (SEBI Investor Education).
- **⚡ Cost-Optimized Hybrid Architecture:** Over 85% of queries are served instantly via a pre-extracted structured fact table without invoking an LLM. Paid LLM calls (Groq / Llama 3) are only triggered for open-ended semantic queries.
- **📊 Real-Time AMFI Daily NAV Feed:** Automatically parses daily NAVs directly from AMFI India's official feed (`NAVAll.txt`).
- **💡 Fast Local Semantic Search:** Uses lightweight CPU embeddings (`fastembed` / `all-MiniLM-L6-v2`) with cosine similarity for fast vector retrieval.

---

## 📌 Coverage & Supported Scope

### Supported Schemes (Direct, Growth)
1. **HDFC Flexi Cap Fund** *(formerly known as HDFC Equity Fund)*
2. **HDFC Nifty 50 Index Fund**
3. **HDFC Large Cap Fund**
4. **HDFC ELSS Tax Saver Fund**

### Supported Attributes & Queries
- **Expense Ratio (TER)**
- **Exit Load & Redemption Terms**
- **Minimum SIP & Lumpsum Investment**
- **ELSS 3-Year Mandatory Lock-in Period**
- **Riskometer Rating & Benchmark Index**
- **Live Daily Net Asset Value (NAV)** via AMFI
- **Capital-Gains & Account Statement Download Steps**
- **Educational Concepts** (e.g., *"What is NAV?"*, *"What does ELSS lock-in mean?"*)

---

## 🏗️ Architecture & Pipeline

```mermaid
flowchart LR
    subgraph Ingestion["Offline Ingestion & Extraction"]
        A[Allow-listed URLs] --> B[Fetcher & Parser]
        B --> C[Structured Fact Table]
        B --> D[Text Chunker & FastEmbed]
        C --> E[("data/facts.json")]
        D --> F[("data/rag_cache.json")]
    end

    subgraph QueryPath["Online Query Execution"]
        Q[User Query] --> G[Guardrail & Intent Router]
        G -- Investment Advice / Opinion --> H[Refusal + SEBI Edu Link]
        G -- Out of Scope --> I[Polite Scope Boundary Reply]
        G -- Structured Scheme Fact --> J[Fact Table Lookup + Source URL]
        G -- Live Daily NAV --> K[Live AMFI NAVAll.txt Feed]
        G -- Open Semantic Query --> L[Vector Search + Groq Grounded LLM]
    end

    E --> J
    F --> L
    J --> Out[Formatted Answer + Citation]
    K --> Out
    L --> Out
    H --> Out
    I --> Out
```

---

## 📂 Project Structure

```bash
Groww- HDFC App/
├── app.py                     # Streamlit frontend entrypoint (Local & Cloud)
├── requirements.txt           # Python dependencies
├── .env.example               # Environment variables template
├── data/
│   ├── facts.json             # Pre-extracted structured scheme facts
│   ├── rag_cache.json         # Embedded chunk index for semantic fallback
│   └── raw/                   # Cached source HTML & AMFI text feeds
├── docs/
│   └── ARCHITECTURE.md        # Comprehensive technical architecture
├── phase1_ingestion/          # Ingestion, parsing, and structured extraction
├── phase2_router/             # Intent classification and guardrail routing
├── phase3_rag/                # Vector store, FastEmbed, and Groq LLM pipeline
├── phase4_ui/                 # Streamlit UI components and styling
├── phase5_eval/               # Evaluation test suites and grounding benchmarks
└── phase6_deploy/             # Deployment configurations & secrets setup
```

---

## 🛠️ Local Installation & Setup

### Prerequisites
- Python 3.10 or higher
- Git

### 1. Clone the Repository
```bash
git clone https://github.com/SanskrutiPalekar/HDFC-FAQ-Assistant.git
cd HDFC-FAQ-Assistant
```

### 2. Set Up a Virtual Environment
```bash
# Windows (PowerShell)
python -m venv venv
.\venv\Scripts\Activate.ps1

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables (Optional for LLM features)
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```
Inside `.env`:
```env
# Optional: Required only for free-form semantic queries (Groq API Key)
GROQ_API_KEY=your_groq_api_key_here
```
> *Note: If `GROQ_API_KEY` is omitted, the app will run in **Local Mode**, answering all structured queries and local semantic search without external API dependencies.*

### 5. Run the Streamlit Application
```bash
streamlit run app.py
```
Open your browser at **`http://localhost:8501`**.

---

## 🌐 Cloud Deployment (Streamlit Cloud)

The application is deployed on **Streamlit Community Cloud**:

🔗 **Live Link:** [https://hdfc-faq-assistant.streamlit.app/](https://hdfc-faq-assistant.streamlit.app/)

### To deploy your own instance:
1. Fork or push this repository to GitHub.
2. Sign in to [share.streamlit.io](https://share.streamlit.io).
3. Click **"New App"**, select this repository, branch `main`, and main file path `app.py`.
4. In **Advanced Settings > Secrets**, configure:
   ```toml
   GROQ_API_KEY = "your_groq_api_key_here"
   ```
5. Click **Deploy**.

---

## 🛡️ Guardrails & Compliance Disclaimer

> **Disclaimer:** This project is an independent educational tool. It is **not** affiliated with HDFC AMC, Groww, or AMFI India. It does not provide financial planning, portfolio evaluation, or investment advice. Mutual fund investments are subject to market risks; please read all scheme-related documents carefully before investing.
