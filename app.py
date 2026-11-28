"""Root entrypoint for Streamlit Community Cloud deployment.

Runs the Phase 4 UI application.
"""
from pathlib import Path
import runpy

app_path = Path(__file__).resolve().parent / "phase4_ui" / "app.py"
runpy.run_path(str(app_path), run_name="__main__")
