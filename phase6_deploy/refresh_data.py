"""Scheduled or manual periodic refresh script.

Usage:
    python -m phase6_deploy.refresh_data          # Downloads latest NAV + facts
    python -m phase6_deploy.refresh_data --nav-only # Fast daily refresh of NAV only
"""
import argparse
import sys
from phase1_ingestion import config as p1
from phase1_ingestion.nav import update_nav
from phase1_ingestion.run_ingest import main as run_full_ingest

def refresh_nav_only():
    print("Refreshing daily AMFI NAV...")
    from phase2_router.data_store import DataStore
    store = DataStore(allow_nav_refresh=False)
    codes = {f["amfi_code"] for f in store.facts if f.get("amfi_code")}
    payload = update_nav(codes, offline=False)
    print(f"✅ NAV updated successfully for {len(payload['navs'])} schemes.")

def main():
    parser = argparse.ArgumentParser(description="Data refresh script")
    parser.add_argument("--nav-only", action="store_true", help="Only refresh daily AMFI NAV")
    args = parser.parse_args()

    if args.nav_only:
        refresh_nav_only()
    else:
        print("Running full scheme + NAV refresh pipeline...")
        code = run_full_ingest()
        if code == 0:
            print("✅ All facts, NAVs, and search index refreshed successfully.")
        return code

if __name__ == "__main__":
    sys.exit(main())
