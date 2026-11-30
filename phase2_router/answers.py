"""Answer templates. Every sentence is built only from stored facts."""

ATTRIBUTE_LABELS = {
    "expense_ratio": "expense ratio", "exit_load": "exit load", "min_sip": "minimum SIP",
    "min_lumpsum": "minimum lump-sum investment", "max_sip": "maximum SIP", "max_lumpsum": "maximum lump-sum investment",
    "lock_in": "lock-in period", "riskometer": "riskometer",
    "benchmark": "benchmark", "nav": "NAV", "fund_manager": "fund manager", "category": "category",
    "aum": "fund size (AUM)", "launch_date": "launch date", "stamp_duty": "stamp duty", "objective": "objective",
}

SUPPORTED_TOPICS = "expense ratio, exit load, minimum SIP, lock-in, riskometer, benchmark, NAV, fund manager, AUM, or how to download statements"


def _exit_load_value(v: str) -> str:
    """'Exit load of 1% if redeemed within 1 year' -> '1% if redeemed within 1 year'."""
    v = v.strip().rstrip(".")
    low = v.lower()
    for prefix in ("exit load of ", "exit load: ", "exit load "):
        if low.startswith(prefix):
            return v[len(prefix):]
    return v


def _exit_load_sentence(name, v):
    if v.strip().lower() in ("nil", "none", "0", "0%"):
        return f"{name} has no exit load (Nil)."
    return f"The exit load for {name} is {_exit_load_value(v)}."


def fact_sentence(attr: str, f: dict) -> str | None:
    """One sentence for one attribute, or None if the value is unavailable."""
    name = f["display_name"]
    if attr == "max_sip":
        min_v = f.get("min_sip", "₹100")
        return f"There is no upper or maximum limit for SIP investments in {name} (investors can invest any amount, subject to banking mandate/KYC limits). The minimum SIP amount is {min_v}."
    if attr == "max_lumpsum":
        min_v = f.get("min_lumpsum", "₹100")
        return f"There is no upper or maximum limit for lump-sum (one-time) investments in {name} (investors can invest any amount, subject to banking mandate/KYC limits). The minimum lump-sum investment is {min_v}."
    v = f.get(attr)
    if attr == "lock_in":
        return f"{name} has a lock-in period of {v}." if v else f"{name} has no lock-in period."
    if attr == "aum":
        v = f.get("aum_cr")
        return f"The fund size (AUM) of {name} is ₹{v:,.2f} crore." if v else None
    if attr == "category":
        cat, sub = f.get("category"), f.get("sub_category")
        return f"{name} is an {cat} fund in the {sub} category." if cat and sub else None
    if v in (None, ""):
        return None
    templates = {
        "expense_ratio": "The expense ratio of {n} is {v}.",
        "min_sip": "The minimum SIP amount for {n} is {v}.",
        "min_lumpsum": "The minimum lump-sum (one-time) investment for {n} is {v}.",
        "riskometer": "{n} is rated '{v}' on the riskometer.",
        "benchmark": "The benchmark of {n} is the {v}.",
        "fund_manager": "{n} is managed by {v}.",
        "launch_date": "{n} was launched on {v}.",
        "stamp_duty": "Stamp duty applicable on {n} purchases: {v}.",
        "objective": "Investment objective of {n}: {v}",
    }
    if attr == "exit_load":
        return _exit_load_sentence(name, v)
    return templates[attr].format(n=name, v=v)


def facts_answer(attrs: list, f: dict) -> tuple[str, list]:
    """Combine several page facts (same source) into one answer. Returns (text, missing_attrs)."""
    sentences, missing = [], []
    for a in attrs:
        s = fact_sentence(a, f)
        (sentences.append(s) if s else missing.append(a))
    text = " ".join(sentences)
    if missing:
        text += " " if text else ""
        text += f"I don't have the {', '.join(ATTRIBUTE_LABELS[m] for m in missing)} for {f['display_name']} in my sources."
    return f"{text} (Data as of {f['as_of']}.)", missing


def nav_answer(f: dict, nav: dict | None) -> str:
    if not nav:
        return f"I don't have a NAV for {f['display_name']} right now."
    return (f"The latest published NAV for {f['display_name']} is ₹{nav['value']} (as of {nav['date']}). "
            "NAV is updated once per business day after market close.")


def all_navs_answer(facts: list, store) -> str:
    lines = ["Here are the latest published NAV values for all 4 HDFC schemes:\n"]
    for f in facts:
        nav = store.get_nav(f)
        val = f"₹{nav['value']}" if nav else "N/A"
        date = nav["date"] if nav else "N/A"
        lines.append(f"• **{f['display_name']}**: {val} *(as of {date})*\n")
    lines.append("\n*(Note: Mutual fund NAVs are updated once per business day after market close).*")
    return "".join(lines)


def overview_answer(f: dict) -> str:
    rows = [
        ("Category", f"{f.get('category')} ({f.get('sub_category')})" if f.get("category") else None),
        ("Expense ratio", f.get("expense_ratio")),
        ("Exit load", _exit_load_value(f["exit_load"]) if f.get("exit_load") else None),
        ("Minimum SIP", f.get("min_sip")),
        ("Lock-in", f.get("lock_in") or "None"),
        ("Riskometer", f.get("riskometer")),
        ("Benchmark", f.get("benchmark")),
    ]
    body = "; ".join(f"{k}: {v}" for k, v in rows if v)
    return f"Key facts for {f['display_name']} - {body}. (Data as of {f['as_of']}.)"


REFUSAL = ("I can only share factual information about mutual fund schemes, so I can't give opinions, "
           "recommendations or predictions. To learn how to evaluate mutual funds yourself, see the investor "
           "education resources linked below.")

RETURNS_REFUSAL = ("I don't quote returns or performance figures, because past performance can be misleading "
                   "without context. You can see the published performance details on the scheme page linked below.")

PII_WARNING = ("Please don't share personal details such as PAN, folio number, phone number, email or Aadhaar here. "
               "I only answer general factual questions about HDFC Mutual Fund schemes.")

GREETING = (f"Hi! I answer factual questions about HDFC Mutual Fund schemes - {SUPPORTED_TOPICS}. "
            "Which scheme would you like to know about?")


def clarify_scheme(scheme_names: list, attrs: list) -> str:
    what = ", ".join(ATTRIBUTE_LABELS[a] for a in attrs) if attrs else "that"
    return f"Which scheme do you want the {what} for? I cover: " + "; ".join(scheme_names) + "."


def one_scheme_at_a_time(names: list) -> str:
    return ("Please ask about one scheme at a time, so I can give you a single, clearly sourced answer. "
            f"You mentioned: {'; '.join(names)}.")


def unsupported_scheme(category: str, scheme_names: list) -> str:
    return (f"I do not have facts for HDFC {category.title()} Fund in my sources. "
            f"I currently cover these schemes: {'; '.join(scheme_names)}.")


def not_found(scheme_names: list) -> str:
    return (f"I couldn't find that in my sources. I can answer questions about {SUPPORTED_TOPICS} "
            f"for these schemes: {'; '.join(scheme_names)}.")
