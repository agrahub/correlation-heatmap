"""Architecture tests enforcing module layer isolation (NFR-001)."""

from __future__ import annotations

import ast
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent.parent / "src" / "correlation_heatmap"


def _imported_top_level_modules(file_path: Path) -> set[str]:
    tree = ast.parse(file_path.read_text(encoding="utf-8"), filename=str(file_path))
    imports: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.add(node.module.split(".")[0])
    return imports


def test_core_modules_do_not_import_ui_or_plotting() -> None:
    forbidden = {"streamlit", "plotly"}
    for module_name in ("data.py", "correlation.py", "explanations.py"):
        imports = _imported_top_level_modules(SRC_DIR / module_name)
        assert not (imports & forbidden), (
            f"{module_name} must not import UI/plotting packages: {imports & forbidden}"
        )


def test_non_data_modules_do_not_import_yfinance() -> None:
    for module_name in ("correlation.py", "explanations.py", "charts.py", "app.py"):
        imports = _imported_top_level_modules(SRC_DIR / module_name)
        assert "yfinance" not in imports, (
            f"{module_name} must isolate yfinance calls inside data.py"
        )
