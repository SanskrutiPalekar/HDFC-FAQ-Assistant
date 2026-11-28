"""Pre-flight deployment readiness checker for Streamlit Community Cloud."""
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

def check_file(path: Path, desc: str) -> bool:
    if path.exists():
        print(f"  ✅ {desc:<30} found ({path.name})")
        return True
    print(f"  ❌ {desc:<30} MISSING at {path}")
    return False

def check_gitignore():
    gi = PROJECT_ROOT / ".gitignore"
    if not gi.exists():
        print("  ❌ .gitignore missing!")
        return False
    text = gi.read_text(encoding="utf-8")
    if ".env" not in text:
        print("  ❌ .gitignore does NOT ignore .env! Security risk.")
        return False
    print("  ✅ .gitignore properly protects .env and secrets")
    return True

def run_checks() -> int:
    print("=" * 65)
    print("  Streamlit Cloud Pre-Flight Deployment Check")
    print("=" * 65 + "\n")

    passed = True
    passed &= check_file(PROJECT_ROOT / "app.py", "Root entrypoint")
    passed &= check_file(PROJECT_ROOT / "requirements.txt", "Cloud dependencies")
    passed &= check_file(PROJECT_ROOT / "data" / "facts.json", "Extracted facts")
    passed &= check_file(PROJECT_ROOT / "data" / "nav.json", "Daily NAV data")
    passed &= check_file(PROJECT_ROOT / "data" / "chunks.json", "Search chunks")
    passed &= check_file(PROJECT_ROOT / "data" / "embeddings.npy", "Search vectors")
    passed &= check_file(PROJECT_ROOT / "phase4_ui" / "app.py", "Streamlit UI")
    passed &= check_gitignore()

    print("\n" + "=" * 65)
    if passed:
        print("  🎉 PRE-FLIGHT CHECKS PASSED: Ready for Streamlit Cloud!")
        print("=" * 65)
        return 0
    else:
        print("  ⚠️ Some checks failed. Please fix issues before deploying.")
        print("=" * 65)
        return 1

if __name__ == "__main__":
    sys.exit(run_checks())
