"""Repo root must be importable when Streamlit starts under app/."""

from __future__ import annotations

import sys
from pathlib import Path


def test_path_setup_adds_repo_root_and_etl_imports() -> None:
    """Simulate Cloud: only app/ on path, then path_setup restores packages."""
    repo_root = Path(__file__).resolve().parents[2]
    app_dir = repo_root / "app"
    root_s = str(repo_root)
    app_s = str(app_dir)

    saved = list(sys.path)
    try:
        sys.path[:] = [p for p in sys.path if Path(p).resolve() != repo_root]
        if app_s not in sys.path:
            sys.path.insert(0, app_s)
        sys.modules.pop("path_setup", None)
        sys.modules.pop("etl", None)
        sys.modules.pop("etl.constants", None)

        import path_setup

        assert path_setup._ROOT_STR == root_s
        assert root_s in sys.path
        from etl.constants import YEAR_MIN

        assert YEAR_MIN >= 2000
    finally:
        sys.path[:] = saved
