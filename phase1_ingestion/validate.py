"""Sanity checks so bad or missing data never reaches the chatbot."""
from . import config

REQUIRED = ["amfi_code", "expense_ratio", "exit_load", "min_sip", "riskometer", "benchmark", "source_url"]


def validate(facts: list, navs: dict, howto: dict, chunks: list) -> tuple[list, list]:
    errors, warnings = [], []
    if len(facts) != len(config.SCHEMES):
        errors.append(f"Expected {len(config.SCHEMES)} schemes, got {len(facts)}.")
    for f in facts:
        for field in REQUIRED:
            if not f.get(field):
                errors.append(f"{f['scheme_id']}: missing '{field}'.")
        if f.get("sub_category") == "ELSS" and not f.get("lock_in"):
            errors.append(f"{f['scheme_id']}: ELSS scheme without lock-in.")
        if f.get("amfi_code") and f["amfi_code"] not in navs:
            warnings.append(f"{f['scheme_id']}: no AMFI NAV for code {f['amfi_code']} (snapshot NAV will be used).")
    for e in howto["entries"]:
        if not e.get("verified_on"):
            warnings.append(f"howto '{e['id']}': not yet manually verified against {e['source_url']}.")
    for c in chunks:
        if c["source_url"] not in config.ALLOWED_CITATIONS:
            errors.append(f"chunk {c['id']}: source not in allow-list.")
    return errors, warnings
