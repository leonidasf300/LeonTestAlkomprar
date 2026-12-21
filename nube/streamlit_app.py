"""Entry point for Streamlit Community Cloud: runs aicomprar/ui.py with the repository root on sys.path.

Lives in its own folder so that nube/requirements.txt (light, no torch) takes precedence over the root uv.lock.
Settings come from the app's Secrets, which Streamlit exposes as environment variables.

Streamlit Cloud pulls each push into the running app and reruns this script, but modules already imported
stay in memory. When any file of the package changed, its modules are dropped so the new code is imported.
"""

import runpy
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))


def _huella() -> float:
    return max(p.stat().st_mtime for p in (RAIZ / "aicomprar").rglob("*.py"))


huella = _huella()
if getattr(sys, "_aicomprar_huella", None) != huella:
    for nombre in [m for m in sys.modules if m == "aicomprar" or m.startswith("aicomprar.")]:
        del sys.modules[nombre]
    sys._aicomprar_huella = huella

runpy.run_path(str(RAIZ / "aicomprar" / "ui.py"), run_name="__main__")
