"""Latest NAV from the official AMFI daily file (NAVAll.txt).

Line format: SchemeCode;ISIN...;...;Scheme Name...;NAV;Date
Only the first field (code) and the last two (NAV, date) are position-stable,
so we parse from both ends.
"""
import json
from datetime import datetime, timezone

import requests

from . import config

RAW_NAV_FILE = config.RAW_DIR / "NAVAll.txt"


def download_nav_file() -> str:
    resp = requests.get(config.AMFI_NAV_URL, headers={"User-Agent": config.USER_AGENT}, timeout=config.REQUEST_TIMEOUT)
    resp.raise_for_status()
    RAW_NAV_FILE.parent.mkdir(parents=True, exist_ok=True)
    RAW_NAV_FILE.write_text(resp.text, encoding="utf-8")
    return resp.text


def parse_nav(text: str, codes: set) -> dict:
    navs = {}
    for line in text.splitlines():
        parts = [p.strip() for p in line.split(";")]
        if len(parts) < 6 or parts[0] not in codes:
            continue
        try:
            value = float(parts[-2])
        except ValueError:
            continue
        navs[parts[0]] = {
            "scheme_name": " ".join(p for p in parts[3:-2] if p and p != "-"),
            "nav": value,
            "date": parts[-1],
        }
    return navs


def update_nav(codes: set, offline: bool = False) -> dict:
    """Refresh nav.json for the given AMFI codes. offline=True re-parses the cached file."""
    if offline and RAW_NAV_FILE.exists():
        text = RAW_NAV_FILE.read_text(encoding="utf-8")
    else:
        text = download_nav_file()
    payload = {
        "source_url": config.AMFI_NAV_URL,
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "navs": parse_nav(text, codes),
    }
    config.NAV_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return payload
