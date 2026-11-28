"""Phase 3 configuration: Groq LLM settings, retriever parameters, and caching."""
import os
from pathlib import Path
from dotenv import load_dotenv
from phase1_ingestion import config as p1
from phase2_router import config as p2

PROJECT_ROOT = Path(__file__).resolve().parent.parent
# Load .env file from the project root if present
load_dotenv(PROJECT_ROOT / ".env")
DATA_DIR = PROJECT_ROOT / "data"
RAG_CACHE_PATH = DATA_DIR / "rag_cache.json"

# Groq LLM settings (available on your Groq key)
DEFAULT_GROQ_MODEL = "openai/gpt-oss-20b"
GROQ_MODEL = os.getenv("GROQ_MODEL", DEFAULT_GROQ_MODEL)
GROQ_TEMPERATURE = 0.0
GROQ_MAX_TOKENS = 250

# Retrieval settings
TOP_K = 3
SIMILARITY_THRESHOLD = 0.52  # below this score, question is considered unrelated / off-topic

# Citation settings
ALLOWED_CITATIONS = p2.ALLOWED_CITATIONS
GENERAL_URL = p2.GENERAL_URL
