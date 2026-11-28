"""Download allow-listed pages and cache the raw HTML locally."""
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

from . import config


def fetch_url(url: str, dest: Path) -> dict:
    """Fetch one URL with retries; save body to `dest`. Returns a manifest record."""
    last_error = None
    for attempt in range(config.REQUEST_RETRIES + 1):
        try:
            resp = requests.get(url, headers={"User-Agent": config.USER_AGENT}, timeout=config.REQUEST_TIMEOUT)
            resp.raise_for_status()
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(resp.text, encoding="utf-8")
            return {
                "url": url,
                "file": dest.name,
                "status": resp.status_code,
                "bytes": len(resp.content),
                "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            }
        except requests.RequestException as exc:
            last_error = str(exc)
            if attempt < config.REQUEST_RETRIES:
                time.sleep(2 * (attempt + 1))
    return {"url": url, "file": None, "status": "error", "error": last_error}


def fetch_all() -> dict:
    """Fetch the AMC page and every scheme page. Writes and returns the manifest."""
    targets = [(config.AMC_PAGE["id"], config.AMC_PAGE["url"])] + [(s["id"], s["url"]) for s in config.SCHEMES]
    manifest = {}
    for i, (source_id, url) in enumerate(targets):
        if i:
            time.sleep(config.REQUEST_DELAY)
        record = fetch_url(url, config.RAW_DIR / f"{source_id}.html")
        manifest[source_id] = record
        print(f"  [{record['status']}] {source_id:<22} {url}")
    config.MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    config.MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def load_manifest() -> dict:
    if not config.MANIFEST_PATH.exists():
        raise FileNotFoundError("No cached pages found - run without --skip-fetch first.")
    return json.loads(config.MANIFEST_PATH.read_text(encoding="utf-8"))
