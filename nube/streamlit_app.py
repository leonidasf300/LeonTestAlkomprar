"""Entry point for Streamlit Community Cloud: runs aicomprar/ui.py with the repository root on sys.path.

Lives in its own folder so that nube/requirements.txt (light, no torch) takes precedence over the root uv.lock.
Settings come from the app's Secrets, which Streamlit exposes as environment variables.
"""

import runpy
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

runpy.run_path(str(RAIZ / "aicomprar" / "ui.py"), run_name="__main__")
