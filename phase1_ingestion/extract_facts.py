"""Rule-based extraction of scheme facts from Groww pages (no LLM).

Groww pages are Next.js apps: all scheme data is embedded as JSON inside
<script id="__NEXT_DATA__">, under props.pageProps.mfServerSideData.
"""
import json
import re

NEXT_DATA_RE = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S)


def load_next_data(html: str) -> dict:
    match = NEXT_DATA_RE.search(html)
    if not match:
        raise ValueError("__NEXT_DATA__ block not found - page layout may have changed.")
    return json.loads(match.group(1))


def _clean(value):
    if isinstance(value, str):
        value = " ".join(value.split())
        return value or None
    return value


def _inr(amount):
    if amount in (None, ""):
        return None
    return f"₹{int(float(amount)):,}"


def _percent(value):
    if value in (None, ""):
        return None
    return f"{float(value):.2f}%"


def _lock_in(lock):
    if not isinstance(lock, dict):
        return None
    parts = []
    for unit in ("years", "months", "days"):
        n = lock.get(unit)
        if n:
            parts.append(f"{n} {unit[:-1] if n == 1 else unit}")
    return " ".join(parts) or None


def _riskometer(md: dict):
    for stat in md.get("return_stats") or []:
        if stat.get("risk"):
            return stat["risk"]
    return md.get("risk")


def extract_scheme(scheme_cfg: dict, html: str, fetched_at: str) -> dict:
    """Map the page JSON to our fixed fact schema."""
    md = load_next_data(html)["props"]["pageProps"]["mfServerSideData"]
    nav_value = md.get("nav")
    return {
        "scheme_id": scheme_cfg["id"],
        "display_name": scheme_cfg["display_name"],
        "page_scheme_name": _clean(md.get("scheme_name")),
        "aliases": scheme_cfg["aliases"],
        "fund_house": _clean(md.get("fund_house")),
        "category": _clean(md.get("category")),
        "sub_category": _clean(md.get("sub_category")),
        "plan": "Direct",
        "option": "Growth",
        "amfi_code": str(md["scheme_code"]) if md.get("scheme_code") else None,
        "isin": _clean(md.get("isin")),
        "expense_ratio": _percent(md.get("expense_ratio")),
        "exit_load": _clean(md.get("exit_load")),
        "min_sip": _inr(md.get("min_sip_investment")),
        "min_lumpsum": _inr(md.get("min_investment_amount")),
        "lock_in": _lock_in(md.get("lock_in")),
        "riskometer": _clean(_riskometer(md)),
        "benchmark": _clean(md.get("benchmark_name")),
        "fund_manager": _clean(md.get("fund_manager")),
        "launch_date": _clean(md.get("launch_date")),
        "aum_cr": md.get("aum"),
        "stamp_duty": _clean(md.get("stamp_duty")),
        "objective": _clean(md.get("description")),
        "amc_description": _clean((md.get("amc_info") or {}).get("description")),
        # Snapshot NAV - only a fallback; live NAV comes from AMFI (nav.py).
        "nav_snapshot": {"value": nav_value, "date": md.get("nav_date")} if nav_value else None,
        "source_url": scheme_cfg["url"],
        "as_of": fetched_at[:10],
    }
