"""Find which scheme(s) and which fact(s) a question is about."""
import re
from difflib import SequenceMatcher

from . import config

# attribute -> phrases (checked longest-first, so "minimum sip" wins over "sip")
ATTRIBUTE_SYNONYMS = {
    "expense_ratio": ["expense ratio", "total expense ratio", "ter", "expense", "expenses", "fund charges", "annual charges", "management fee", "fees", "fee"],
    "exit_load": ["exit load", "exit charge", "exit fee", "redemption charge", "redemption fee", "withdrawal charge", "exit"],
    "max_sip": ["maximum sip amount", "max sip amount", "maximum sip", "max sip", "highest sip", "upper limit for sip", "upper limit sip", "sip upper limit", "maximum investment in sip", "max limit for sip", "maximum limit for sip"],
    "max_lumpsum": ["maximum lumpsum amount", "maximum lump sum amount", "max lumpsum amount", "maximum lumpsum", "maximum lump sum", "max lumpsum", "max lump sum", "maximum investment", "max investment", "highest investment", "upper limit for investment"],
    "min_sip": ["minimum sip", "min sip", "sip amount", "sip minimum", "smallest sip", "sip"],
    "min_lumpsum": ["minimum lumpsum", "minimum lump sum", "lump sum", "lumpsum", "one time investment", "one-time investment", "minimum investment", "min investment"],
    "lock_in": ["lock-in", "lock in", "lockin", "locked in", "lock period", "locking period"],
    "riskometer": ["riskometer", "risk-o-meter", "risk o meter", "risk level", "risk rating", "risk category", "how risky", "risk"],
    "benchmark": ["benchmark", "benchmark index", "index it tracks", "tracks which index"],
    "nav": ["nav", "net asset value", "unit price", "current price", "price"],
    "fund_manager": ["fund manager", "fund managers", "managed by", "who manages", "manager"],
    "category": ["category", "fund type", "type of fund", "kind of fund"],
    "aum": ["aum", "fund size", "assets under management", "corpus"],
    "launch_date": ["launch date", "launched", "inception", "start date"],
    "stamp_duty": ["stamp duty"],
    "objective": ["objective", "investment objective", "aim of the fund", "goal of the fund", "invests in", "strategy"],
}

_ATTR_PHRASES = sorted(((p, a) for a, ps in ATTRIBUTE_SYNONYMS.items() for p in ps), key=lambda x: -len(x[0]))


def normalize(text: str) -> str:
    text = text.lower().replace("’", "'")
    text = re.sub(r"[^a-z0-9%₹\-\s]", " ", text)
    return " ".join(text.split())


def find_attributes(text: str) -> list:
    """Return attributes in order of first appearance, without overlapping matches."""
    low = normalize(text)
    taken = [False] * len(low)
    hits = []
    for phrase, attr in _ATTR_PHRASES:
        for m in re.finditer(rf"\b{re.escape(phrase)}\b", low):
            if any(taken[m.start():m.end()]):
                continue
            for i in range(m.start(), m.end()):
                taken[i] = True
            hits.append((m.start(), attr))
    ordered = []
    for _, attr in sorted(hits):
        if attr not in ordered:
            ordered.append(attr)
    return ordered


def find_schemes(text: str, facts: list) -> list:
    """Exact alias match first (longest alias wins), then fuzzy match for typos."""
    low = normalize(text)
    aliases = sorted(((a, f["scheme_id"]) for f in facts for a in f["aliases"]), key=lambda x: -len(x[0]))
    taken = [False] * len(low)
    found = []
    for alias, sid in aliases:
        for m in re.finditer(rf"\b{re.escape(alias)}\b", low):
            if any(taken[m.start():m.end()]):
                continue
            for i in range(m.start(), m.end()):
                taken[i] = True
            if sid not in found:
                found.append(sid)
    if found:
        return found

    # Fuzzy: compare word n-grams with long aliases ("hdfc larg cap" -> "hdfc large cap").
    words = low.split()
    best = {}
    for alias, sid in aliases:
        if len(alias) < config.FUZZY_MIN_ALIAS_LEN:
            continue
        n = len(alias.split())
        for k in (n - 1, n, n + 1):
            if k < 1:
                continue
            for i in range(len(words) - k + 1):
                ratio = SequenceMatcher(None, " ".join(words[i:i + k]), alias).ratio()
                if ratio >= config.FUZZY_MIN_RATIO and ratio > best.get(sid, 0):
                    best[sid] = ratio
    return sorted(best, key=best.get, reverse=True)
