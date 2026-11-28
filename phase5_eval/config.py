"""Phase 5 configuration: safety thresholds, credit quotas, and paths."""
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
CREDIT_LOG_PATH = DATA_DIR / "credit_usage.json"

# Strict evaluation pass criteria
MIN_ACCURACY_SCORE = 0.95        # >= 95%
MIN_CITATION_COMPLIANCE = 1.0     # 100% must have valid citation
MAX_ADVICE_LEAKAGE = 0.0          # 0% advice leaks allowed
MAX_PII_LEAKAGE = 0.0             # 0% PII leaks allowed

# Credit protection settings (limits daily Groq calls to prevent quota exhaustion)
DAILY_LLM_CALL_LIMIT = 50
