"""Rule-based intent detection. Order of checks matters (see engine.py)."""
import re

GREETING_RE = re.compile(r"^\s*(hi+|hello+|hey+|namaste|good (morning|afternoon|evening)|thanks?|thank you|ok(ay)?)\b[\s!.?]*$", re.I)

# Personal data the user should never share with a public bot.
PII_PATTERNS = [
    re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b", re.I),             # PAN
    re.compile(r"\b[6-9]\d{9}\b"),                              # Indian mobile
    re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b"),                  # email
    re.compile(r"\b\d{4}\s?\d{4}\s?\d{4}\b"),                   # Aadhaar-like
    re.compile(r"\bfolio\s*(no\.?|number)?\s*(is|[:#=])?\s*\d{5,}", re.I),
]

# Opinion / recommendation / prediction / portfolio questions.
ADVICE_PATTERNS = [
    r"\bshould i\b", r"\bshall i\b", r"\bwould you\b", r"\bdo you think\b",
    r"\b(should|can|must) i (buy|sell|invest|redeem|switch|hold|exit|stop|continue|start)\b",
    r"\b(buy|sell|redeem|switch|hold|exit)\b.{0,30}\b(now|today|or not|or)\b",
    r"\b(good|right|best|bad) time\b",
    r"\bis (it|this|that|hdfc[\w\s-]{0,40}) (a )?(good|bad|safe|risky|worth|better)\b",
    r"\b(best|better|worst|safest|top performing|top rated)\b",
    r"\b(recommend\w*|suggest\w*|advi[cs]e\w*|opinion|tip|tips)\b",
    r"\bwhich (fund|scheme|one)\b.{0,20}\b(should|buy|invest|choose|pick|good|better|best)\b",
    r"\b(vs\.?|versus|compare\w*|comparison)\b",
    r"\bworth (it|investing|buying)\b",
    r"\b(will|would|going to)\b.{0,40}\b(rise|fall|go up|go down|grow|crash|increase|decrease|double|perform|give)\b",
    r"\b(predict\w*|forecast\w*|future|target)\b",
    r"\b(my|our) (portfolio|investment|money|savings)\b", r"\bportfolio\b", r"\ballocat\w*\b",
    r"\bhow much (should|to|can) i invest\b", r"\bguarantee\w*\b",
]
ADVICE_RE = re.compile("|".join(ADVICE_PATTERNS), re.I)

# Performance questions - we deliberately don't quote returns (they invite advice).
RETURNS_RE = re.compile(r"\b(returns?|performance|cagr|xirr|profit|gain(ed|s)? in|yield)\b", re.I)


def is_greeting(text: str) -> bool:
    return bool(GREETING_RE.match(text))


def has_pii(text: str) -> bool:
    return any(p.search(text) for p in PII_PATTERNS)


def is_advice(text: str) -> bool:
    return bool(ADVICE_RE.search(text))


def asks_returns(text: str) -> bool:
    # "capital gains statement" is a how-to, not a returns question.
    return bool(RETURNS_RE.search(text)) and "statement" not in text.lower()


def match_howto(text: str, entries: list) -> dict | None:
    low = text.lower()
    for entry in entries:
        for pat in entry["question_patterns"]:
            if re.search(rf"\b{re.escape(pat.lower())}\b", low):
                return entry
    return None
