"""Persistent response cache to prevent redundant LLM calls and save Groq credits."""
import json
import re
from pathlib import Path
from . import config

def _normalize_key(text: str) -> str:
    cleaned = re.sub(r"[^a-z0-9\s]", "", text.lower())
    return " ".join(cleaned.split())

class RAGCache:
    def __init__(self, cache_path: Path = config.RAG_CACHE_PATH):
        self.path = cache_path
        self._data = {}
        self._load()

    def _load(self):
        if self.path.exists():
            try:
                self._data = json.loads(self.path.read_text(encoding="utf-8"))
            except Exception:
                self._data = {}

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self._data, indent=2, ensure_ascii=False), encoding="utf-8")

    def get(self, query: str) -> dict | None:
        key = _normalize_key(query)
        return self._data.get(key)

    def set(self, query: str, answer_text: str, source_url: str):
        key = _normalize_key(query)
        self._data[key] = {
            "answer_text": answer_text,
            "source_url": source_url,
        }
        self._save()
