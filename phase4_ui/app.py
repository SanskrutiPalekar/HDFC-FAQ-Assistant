"""HDFC Mutual Fund Facts Assistant - Streamlit Application

Run:
    streamlit run phase4_ui/app.py
"""
import sys
from pathlib import Path

# Ensure project root is on sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st
from phase3_rag.pipeline import RAGPipeline

# Page configuration
st.set_page_config(
    page_title="HDFC Mutual Fund Facts Assistant",
    page_icon="📈",
    layout="centered",
)

# Initialize pipeline once in cache
@st.cache_resource(show_spinner=False)
def get_pipeline():
    api_key = None
    try:
        # Safe check: st.secrets raises StreamlitSecretNotFoundError if no secrets file exists
        if "GROQ_API_KEY" in st.secrets:
            api_key = st.secrets["GROQ_API_KEY"]
    except Exception:
        api_key = None
    return RAGPipeline(groq_key=api_key)

pipeline = get_pipeline()

# Header: Welcome line & Mandatory Disclaimer
st.title("📈 HDFC Mutual Fund Facts Assistant")
st.markdown("👋 **Hi! I answer factual questions about HDFC Mutual Fund schemes using official public pages.**")
st.info("⚠️ **Facts-only. No investment advice.** (I cannot recommend buying, selling, or evaluating portfolios.)", icon="ℹ️")

# Sidebar: Details & Scope
with st.sidebar:
    st.header("📌 Coverage & Scope")

    if pipeline.llm.is_available():
        st.success(f"🟢 **AI Grounding Active** (`{pipeline.llm.model}`)", icon="✅")
    else:
        st.warning("🟡 **Local Mode** (using local semantic retrieval)", icon="⚠️")

    st.markdown("""
    **Supported Schemes:**
    - HDFC Flexi Cap Fund *(Direct, Growth)*
    - HDFC Nifty 50 Index Fund *(Direct, Growth)*
    - HDFC Large Cap Fund *(Direct, Growth)*
    - HDFC ELSS Tax Saver Fund *(Direct, Growth)*

    **Supported Facts:**
    - Expense Ratio (TER)
    - Exit Load & Holding Terms
    - Minimum SIP & Lumpsum
    - Lock-in Period *(ELSS 3-year)*
    - Riskometer & Benchmark
    - Daily NAV *(AMFI official feed)*
    - Capital-Gains Statement Download
    - Concept definitions *(ELSS, NAV, etc.)*
    """)
    if st.button("Clear Chat History", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

# 3 Clickable Example Questions
EXAMPLE_QUESTIONS = [
    "What is the expense ratio of HDFC Large Cap Fund?",
    "What is the exit load for HDFC Equity Fund?",
    "What is the minimum SIP for HDFC Nifty 50 Index Fund?",
]

# Initialize message history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Scrollable chat container - keeps the header pinned at the top
chat_container = st.container(height=480)

selected_example = None
with chat_container:
    # If no messages yet, show welcome guide and example questions inside the container
    if not st.session_state.messages:
        st.markdown("##### 💡 Click an example question to start:")
        cols = st.columns(3)
        for idx, col in enumerate(cols):
            if col.button(EXAMPLE_QUESTIONS[idx], key=f"ex_{idx}", use_container_width=True):
                selected_example = EXAMPLE_QUESTIONS[idx]

    # Display conversation history inside the scrollable container
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("source_url"):
                st.markdown(f"🔗 **Source:** [{msg['source_url']}]({msg['source_url']})")

# Determine user input from either chat_input or a clicked example
user_query = st.chat_input("Ask a factual question about HDFC schemes...")
if selected_example and not user_query:
    user_query = selected_example

# Process user input
if user_query:
    # Append and render user message
    st.session_state.messages.append({"role": "user", "content": user_query})
    with chat_container:
        with st.chat_message("user"):
            st.markdown(user_query)

        # Generate answer via RAG pipeline
        with st.chat_message("assistant"):
            with st.spinner("Looking up official sources..."):
                resp = pipeline.answer(user_query)
                st.markdown(resp.text)
                st.markdown(f"🔗 **Source:** [{resp.source_url}]({resp.source_url})")

            st.session_state.messages.append({
                "role": "assistant",
                "content": resp.text,
                "source_url": resp.source_url,
            })
    st.rerun()
