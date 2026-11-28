"""Read-only access to the Phase 1 output (facts, NAV, how-tos)."""
import json
import time
from datetime import datetime, timezone

from phase1_ingestion import config as p1

from . import config


class DataStore:
    def __init__(self, allow_nav_refresh: bool = True):
        self.facts = json.loads(p1.FACTS_PATH.read_text(encoding="utf-8"))
        self.by_id = {f["scheme_id"]: f for f in self.facts}
        self.howto = json.loads(p1.HOWTO_PATH.read_text(encoding="utf-8"))["entries"]
        self.allow_nav_refresh = allow_nav_refresh
        self._nav = self._load_nav()
        self._last_refresh_try = 0.0

    # ------------------------------------------------------------- NAV
    @staticmethod
    def _load_nav() -> dict:
        if not p1.NAV_PATH.exists():
            return {"navs": {}, "fetched_at": None, "source_url": p1.AMFI_NAV_URL}
        return json.loads(p1.NAV_PATH.read_text(encoding="utf-8"))

    def _nav_is_stale(self) -> bool:
        fetched = self._nav.get("fetched_at")
        if not fetched:
            return True
        return datetime.fromisoformat(fetched).date() < datetime.now(timezone.utc).date()

    def _maybe_refresh_nav(self):
        """Re-download the AMFI file at most once per cooldown, and only if stale."""
        if not (self.allow_nav_refresh and self._nav_is_stale()):
            return
        if time.time() - self._last_refresh_try < config.NAV_REFRESH_COOLDOWN:
            return
        self._last_refresh_try = time.time()
        try:
            from phase1_ingestion.nav import update_nav
            codes = {f["amfi_code"] for f in self.facts if f.get("amfi_code")}
            self._nav = update_nav(codes)
        except Exception:
            pass  # keep the last good NAV file

    def get_nav(self, scheme: dict) -> dict | None:
        """Returns {'value', 'date', 'source_url'} - AMFI first, page snapshot as fallback."""
        self._maybe_refresh_nav()
        row = self._nav.get("navs", {}).get(scheme.get("amfi_code") or "")
        if row:
            return {"value": row["nav"], "date": row["date"], "source_url": scheme["source_url"]}
        snap = scheme.get("nav_snapshot")
        if snap:
            return {"value": snap["value"], "date": snap["date"], "source_url": scheme["source_url"]}
        return None
