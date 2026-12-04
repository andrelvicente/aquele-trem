"""Dependency direction: rag does not import the UI package."""

from __future__ import annotations

import ast
from pathlib import Path


def test_rag_package_does_not_import_app() -> None:
    offenders: list[str] = []
    for path in Path("rag").rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.ImportFrom)
                and node.module
                and (node.module == "app" or node.module.startswith("app."))
            ):
                offenders.append(f"{path}:{node.lineno}")
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name == "app" or alias.name.startswith("app."):
                        offenders.append(f"{path}:{node.lineno}")
    assert offenders == []
