"""Phase 1 pipeline: fetch -> extract facts -> NAV -> chunks -> embeddings -> validate.

Usage (from the project root):
    python -m phase1_ingestion.run_ingest               # full run (needs internet)
    python -m phase1_ingestion.run_ingest --offline     # reuse cached pages + NAV file
    python -m phase1_ingestion.run_ingest --skip-embed  # skip the embedding step
"""
import argparse
import json
import sys

from . import config
from .build_chunks import build_chunks
from .embed_index import build_index
from .extract_facts import extract_scheme
from .fetch import fetch_all, load_manifest
from .nav import update_nav
from .validate import validate


def _write(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Phase 1 ingestion")
    parser.add_argument("--offline", action="store_true", help="use cached raw files, no network")
    parser.add_argument("--skip-embed", action="store_true", help="skip local embedding step")
    args = parser.parse_args()
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)

    print("1/6 Fetching pages" + (" (offline: using cache)" if args.offline else ""))
    manifest = load_manifest() if args.offline else fetch_all()

    print("2/6 Extracting scheme facts")
    facts = []
    for scheme in config.SCHEMES:
        rec = manifest.get(scheme["id"], {})
        if not rec.get("file"):
            print(f"  ! {scheme['id']}: page not available ({rec.get('error')})")
            continue
        html = (config.RAW_DIR / rec["file"]).read_text(encoding="utf-8")
        try:
            facts.append(extract_scheme(scheme, html, rec["fetched_at"]))
        except (ValueError, KeyError) as exc:
            print(f"  ! {scheme['id']}: extraction failed - {exc}")
    _write(config.FACTS_PATH, facts)

    print("3/6 Updating NAV from AMFI")
    codes = {f["amfi_code"] for f in facts if f.get("amfi_code")}
    try:
        navs = update_nav(codes, offline=args.offline)["navs"]
    except Exception as exc:  # network issues must not kill the pipeline
        print(f"  ! NAV update failed - {exc}")
        navs = {}

    print("4/6 Loading curated how-to entries")
    howto = json.loads(config.HOWTO_SRC_PATH.read_text(encoding="utf-8"))
    _write(config.HOWTO_PATH, howto)

    print("5/6 Building chunks + embeddings")
    chunks = build_chunks(facts, howto)
    vectors = None if args.skip_embed else build_index(chunks)
    print(f"  {len(chunks)} chunks" + (f", embeddings {vectors.shape}" if vectors is not None else ", no embeddings"))

    print("6/6 Validating")
    errors, warnings = validate(facts, navs, howto, chunks)
    for f in facts:
        nav = navs.get(f["amfi_code"], {})
        print(f"  {f['display_name']:<44} ER {f['expense_ratio']:<6} SIP {f['min_sip']:<5} "
              f"lock-in {f['lock_in'] or '-':<8} NAV {nav.get('nav', '-')} ({nav.get('date', '-')})")
    for w in warnings:
        print(f"  WARN  {w}")
    for e in errors:
        print(f"  ERROR {e}")
    print("Done." if not errors else "Finished with errors.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
