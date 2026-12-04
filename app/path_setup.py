"""Put the repository root on ``sys.path`` for Streamlit Cloud.

Community Cloud runs ``app/main.py`` with ``app/`` on ``sys.path``, so
top-level packages (``etl``, ``db``, ``rag``, ``ml``) are invisible unless
the repo root is added explicitly.
"""

from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
_ROOT_STR = str(_REPO_ROOT)

if _ROOT_STR not in sys.path:
    sys.path.insert(0, _ROOT_STR)
