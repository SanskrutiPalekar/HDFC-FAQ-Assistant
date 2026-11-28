"""Guarantee: every reply carries exactly ONE allow-listed source link."""
import re

from . import config

URL_RE = re.compile(r"https?://\S+")


def enforce_single_citation(text: str, source_url: str | None, fallback_url: str) -> tuple[str, str]:
    """Strip any URLs from the body text and return (clean_text, one_allowed_url)."""
    clean = " ".join(URL_RE.sub("", text).split())
    url = source_url if source_url in config.ALLOWED_CITATIONS else fallback_url
    if url not in config.ALLOWED_CITATIONS:
        url = config.GENERAL_URL
    return clean, url
