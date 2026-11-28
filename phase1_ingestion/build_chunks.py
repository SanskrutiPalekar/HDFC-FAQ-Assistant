"""Turn facts, how-tos and AMC text into small, citable text chunks for retrieval."""
import json

from . import config

FIELD_LABELS = [
    ("category", "Category"),
    ("sub_category", "Sub-category"),
    ("expense_ratio", "Expense ratio"),
    ("exit_load", "Exit load"),
    ("min_sip", "Minimum SIP amount"),
    ("min_lumpsum", "Minimum lump-sum investment"),
    ("lock_in", "Lock-in period"),
    ("riskometer", "Riskometer"),
    ("benchmark", "Benchmark"),
    ("fund_manager", "Fund manager"),
    ("launch_date", "Launch date"),
    ("stamp_duty", "Stamp duty"),
]


def scheme_chunks(f: dict) -> list:
    lines = [f"{label}: {f[key]}" for key, label in FIELD_LABELS if f.get(key)]
    if not f.get("lock_in"):
        lines.append("Lock-in period: None")
    facts_text = f"{f['display_name']} - key facts (as of {f['as_of']}).\n" + "\n".join(lines)
    chunks = [{"id": f"{f['scheme_id']}#facts", "kind": "scheme_facts", "scheme_id": f["scheme_id"],
               "text": facts_text, "source_url": f["source_url"]}]
    if f.get("objective"):
        chunks.append({"id": f"{f['scheme_id']}#objective", "kind": "scheme_objective", "scheme_id": f["scheme_id"],
                       "text": f"{f['display_name']} - investment objective: {f['objective']}",
                       "source_url": f["source_url"]})
    return chunks


def howto_chunks(howto: dict) -> list:
    return [{"id": f"howto#{e['id']}", "kind": "howto", "scheme_id": None,
             "text": f"{e['topic']}: {e['answer']}", "source_url": e["source_url"]}
            for e in howto["entries"]]


def amc_chunks(facts: list) -> list:
    """One fund-house chunk, taken from the AMC block embedded in a scheme page.

    (The Groww AMC listing page itself is mostly navigation/marketing text and a
    list of all AMCs, so it is not indexed - it stays in the allow-list only.)
    """
    for f in facts:
        if f.get("amc_description"):
            return [{"id": "amc#overview", "kind": "amc", "scheme_id": None,
                     "text": f"HDFC Mutual Fund (fund house) overview: {f['amc_description']}",
                     "source_url": f["source_url"]}]
    return []


def build_chunks(facts: list, howto: dict) -> list:
    chunks = [c for f in facts for c in scheme_chunks(f)] + howto_chunks(howto) + amc_chunks(facts)
    config.CHUNKS_PATH.write_text(json.dumps(chunks, indent=2, ensure_ascii=False), encoding="utf-8")
    return chunks
