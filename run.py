"""Smart Library — one-command launcher.

Works from ANY working directory, so you never hit "No module named 'app'":
    python run.py

It switches into the project folder (the one containing `app/`), puts that
folder on sys.path, and starts the API with auto-reload.

Environment overrides (optional):
    HOST=0.0.0.0   PORT=8000   RELOAD=1
"""
import os
import sys

# --- Python version guard ------------------------------------------------
# The pinned dependencies ship wheels for Python 3.11-3.13 only. On 3.14+
# packages such as pandas / pyyaml / scikit-learn have no wheel yet, so
# `pip install` would try to compile them from source and fail. Fail fast with
# a clear message instead of a confusing ModuleNotFoundError later.
_PY = sys.version_info[:2]
if _PY < (3, 10) or _PY > (3, 13):
    sys.stderr.write(
        "\n" + "=" * 70 + "\n"
        "Smart Library needs Python 3.10 - 3.13.\n"
        f"You are running Python {sys.version.split()[0]}.\n\n"
        "Python 3.14+ has no prebuilt wheels for pandas / pyyaml / scikit-learn\n"
        "yet, so `pip install -r requirements.txt` will fail. Create the venv\n"
        "with a supported version, for example:\n\n"
        "    py -3.13 -m venv venv\n"
        "    .\\venv\\Scripts\\Activate.ps1        (Windows PowerShell)\n"
        "    python -m pip install -r requirements.txt\n"
        "    python run.py\n"
        + "=" * 70 + "\n"
    )
    raise SystemExit(1)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)              # so `app` and ./library.db resolve
sys.path.insert(0, BASE_DIR)    # so `import app` works

import uvicorn  # noqa: E402

if __name__ == "__main__":
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8000"))
    reload = os.environ.get("RELOAD", "1") == "1"
    print(f"Smart Library API -> http://localhost:{port}  (docs at /docs)")
    uvicorn.run("app.main:app", host=host, port=port, reload=reload)
