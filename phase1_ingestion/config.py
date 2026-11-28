"""Central configuration: allow-listed sources, scheme aliases and output paths.

Only URLs listed here are ever fetched or cited by the assistant.
"""
from pathlib import Path

# ---------------------------------------------------------------- paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"          # shared output, read by later phases
RAW_DIR = DATA_DIR / "raw"                # cached HTML / NAV file
MANIFEST_PATH = RAW_DIR / "manifest.json"
FACTS_PATH = DATA_DIR / "facts.json"
NAV_PATH = DATA_DIR / "nav.json"
HOWTO_SRC_PATH = Path(__file__).resolve().parent / "howto.json"
HOWTO_PATH = DATA_DIR / "howto.json"
CHUNKS_PATH = DATA_DIR / "chunks.json"
EMBEDDINGS_PATH = DATA_DIR / "embeddings.npy"

# ---------------------------------------------------------------- fetching
USER_AGENT = "Mozilla/5.0 (compatible; HDFC-MF-FactsBot/0.1; educational project)"
REQUEST_TIMEOUT = 25      # seconds
REQUEST_RETRIES = 2
REQUEST_DELAY = 1.0       # polite pause between requests (seconds)

# ---------------------------------------------------------------- sources
AMC_PAGE = {
    "id": "hdfc-amc",
    "url": "https://groww.in/mutual-funds/amc/hdfc-mutual-funds",
}

SCHEMES = [
    {
        "id": "hdfc-flexi-cap",
        "url": "https://groww.in/mutual-funds/hdfc-equity-fund-direct-growth",
        "display_name": "HDFC Flexi Cap Fund (Direct, Growth)",
        # Page URL still says "equity fund" - the scheme was renamed to Flexi Cap.
        "aliases": ["hdfc flexi cap", "hdfc flexicap", "hdfc equity fund", "hdfc equity", "flexi cap", "flexicap"],
    },
    {
        "id": "hdfc-nifty-50-index",
        "url": "https://groww.in/mutual-funds/hdfc-nifty-50-index-fund-direct-growth",
        "display_name": "HDFC Nifty 50 Index Fund (Direct, Growth)",
        "aliases": ["hdfc nifty 50 index", "hdfc nifty 50", "hdfc nifty", "nifty 50 index fund", "nifty 50", "index fund"],
    },
    {
        "id": "hdfc-large-cap",
        "url": "https://groww.in/mutual-funds/hdfc-large-cap-fund-direct-growth",
        "display_name": "HDFC Large Cap Fund (Direct, Growth)",
        "aliases": ["hdfc large cap", "hdfc largecap", "hdfc top 100", "large cap", "largecap"],
    },
    {
        "id": "hdfc-elss-tax-saver",
        "url": "https://groww.in/mutual-funds/hdfc-elss-tax-saver-fund-direct-plan-growth",
        "display_name": "HDFC ELSS Tax Saver Fund (Direct, Growth)",
        "aliases": ["hdfc elss tax saver", "hdfc elss", "hdfc tax saver", "hdfc taxsaver", "elss", "tax saver"],
    },
]

# Official AMFI daily NAV file (free, no API key, published nightly).
AMFI_NAV_URL = "https://www.amfiindia.com/spages/NAVAll.txt"

# Official HDFC AMC statement page. It returns 403 to scripts, so it is NOT
# fetched - its content is curated by hand in howto.json and cited as the source.
STATEMENT_PAGE_URL = "https://www.hdfcfund.com/services/additional-info/request-statement"

# Every URL the assistant is allowed to cite.
ALLOWED_CITATIONS = {AMC_PAGE["url"], AMFI_NAV_URL, STATEMENT_PAGE_URL, *(s["url"] for s in SCHEMES)}

# ---------------------------------------------------------------- embeddings
# Small local model (ONNX via fastembed) - no API cost.
EMBED_MODEL = "BAAI/bge-small-en-v1.5"
MODEL_CACHE_DIR = PROJECT_ROOT / ".model_cache"   # keeps the ~70 MB model out of %TEMP%
