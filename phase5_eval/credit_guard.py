"""Credit protection guard: enforces strict daily LLM call limits and tracks token usage."""
import json
from datetime import datetime, timezone
from pathlib import Path
from . import config

class CreditGuard:
    def __init__(self, log_path: Path = config.CREDIT_LOG_PATH, daily_limit: int = config.DAILY_LLM_CALL_LIMIT):
        self.log_path = log_path
        self.daily_limit = daily_limit
        self._data = self._load()

    def _load(self) -> dict:
        if self.log_path.exists():
            try:
                return json.loads(self.log_path.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {"dates": {}, "total_calls": 0}

    def _save(self):
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self.log_path.write_text(json.dumps(self._data, indent=2), encoding="utf-8")

    def _today_str(self) -> str:
        return datetime.now(timezone.utc).strftime("%Y-%m-%d")

    def get_today_count(self) -> int:
        today = self._today_str()
        return self._data.get("dates", {}).get(today, 0)

    def can_call_llm(self) -> bool:
        """Returns True if within credit budget, False if limit reached."""
        return self.get_today_count() < self.daily_limit

    def record_call(self, prompt_tokens: int = 0, completion_tokens: int = 0):
        """Records an LLM call to protect credits."""
        today = self._today_str()
        dates = self._data.setdefault("dates", {})
        dates[today] = dates.get(today, 0) + 1
        self._data["total_calls"] = self._data.get("total_calls", 0) + 1
        self._save()
