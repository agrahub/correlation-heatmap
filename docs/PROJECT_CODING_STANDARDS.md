# PROJECT CODING STANDARDS

## 1. Document Control

| Field            | Description              |
| ---------------- | ------------------------ |
| Document Name    | Project Coding Standards |
| Project Name     | Correlation Heatmap      |
| Document Version | 1.0.0                    |
| Status           | Active                   |
| Last Updated     | 2026-12-26               |
| Maintained By    | Agra Yuda                |

## 2. Purpose and Scope

### 2.1 Purpose

This document defines Python, framework, formatting, dependency, and testing conventions specific to `correlation-heatmap` to maintain consistency, readability, and maintainability.

### 2.2 Applicability

Applies to all source code in `src/correlation_heatmap/`, automated tests in `tests/`, and project configuration files.

### 2.3 Relationship with Other Documents

| Document                             | Responsibility                                  |
| ------------------------------------ | ----------------------------------------------- |
| `AGENTS.md`                          | Instructions and workflow for AI coding agents. |
| `SOFTWARE_DEVELOPMENT_GUIDELINES.md` | General software engineering principles.        |
| `docs/PROJECT_SPECIFICATION.md`      | Project requirements and specifications.        |
| `README.md`                          | Project overview, setup, and usage.             |
| `docs/adr/`                          | Architectural and technical decision records.   |

## 3. General Coding Conventions

### 3.1 Naming Conventions

| Element         | Convention         | Example                      |
| --------------- | ------------------ | ---------------------------- |
| Variables       | `snake_case`       | `rolling_window`             |
| Constants       | `UPPER_SNAKE_CASE` | `DEFAULT_TICKERS`            |
| Functions       | `snake_case`       | `compute_correlation_matrix` |
| Classes         | `PascalCase`       | `CorrelationPair`            |
| Modules / Files | `snake_case.py`    | `correlation.py`             |
| Packages        | `snake_case`       | `correlation_heatmap`        |

### 3.2 Formatting and Style

Formatting and import sorting are enforced by **`ruff`** configured in `pyproject.toml`:

- Indentation: 4 spaces (PEP 8).
- Maximum line length: 88 characters (Ruff default).
- Quote style: Double quotes (`"`).
- Import organization: Standard library, third-party, local package (`ruff` rule set `I`).

### 3.3 Comments and Documentation

- Document all public functions in `data.py`, `correlation.py`, and `charts.py` using Google- or NumPy-style docstrings (parameters, return types, exceptions, and units).
- Explain non-obvious quantitative or numerical guards (e.g., clamping `2 * (1 - rho)` at `>= 0.0` before `np.sqrt`, handling diagonal exclusion for pair ranking).
- Keep user-facing educational explanations inside `explanations.py` rather than burying long prose strings in `app.py`.
- Avoid redundant comments that merely restate obvious code.

## 4. Language-Specific Standards

### 4.1 Python

**Version and Compatibility**

- Required language version: `>=3.12` (local dev: Python 3.14).

**Coding Conventions**

- Use explicit type annotations on all public function signatures (`from __future__ import annotations` where helpful).
- Prefer vectorized `pandas` / `numpy` operations over explicit Python loops for time-series calculations.
- Raise explicit exceptions (`ValueError`, `RuntimeError`) with actionable messages rather than returning silent `None` on invalid inputs.
- Use `Literal` or `Enum` types for constrained parameters (`"simple" | "log"`, `"pearson" | "spearman" | "kendall"`, `"drop" | "ffill"`, `"D" | "W" | "M"`).

**Code Quality Tools**

- Linter & Formatter: `ruff check` and `ruff format` (configured in `pyproject.toml`).
- Type Checker: `pyright` (run via `uv run pyright`).
- Pre-commit Hooks: **Mandatory** `pre-commit` configured in `.pre-commit-config.yaml` to run `ruff-check`, `ruff-format`, and `pyright` before commits (install with `uv run pre-commit install`).

## 5. Framework and Library Conventions

### 5.1 `pandas`, `numpy` & `scipy`

- Never mutate caller `DataFrame` / `Series` inputs in place; return new objects.
- Keep the standardized returns-table shape: sorted `DatetimeIndex` named `Date`, one numeric column per ticker symbol.
- Before calling `scipy.cluster.hierarchy.linkage`:
  - Verify there are `>= 3` tickers and no `NaN` / infinite entries.
  - Symmetrize the distance matrix and enforce an exact `0.0` diagonal before `squareform(..., checks=True)`.
  - Clamp `2.0 * (1.0 - corr)` with `np.clip(..., 0.0, 4.0)` before taking `np.sqrt` to avoid floating-point `NaN`s.

### 5.2 `yfinance`

- Isolate all `yfinance` API calls strictly inside `data.py`; never import `yfinance` in `correlation.py`, `charts.py`, or `explanations.py`.
- Normalize both single-ticker and multi-ticker `MultiIndex` column layouts returned by `yfinance`.

### 5.3 `streamlit` & `plotly`

- Keep `streamlit` code strictly inside `app.py`.
- Wrap `yfinance` fetches with `@st.cache_data(ttl=3600)`.
- Build Plotly `go.Figure` objects inside `charts.py` and pass them to `st.plotly_chart(...)` in `app.py`.
- Render correlation heatmaps with a diverging color scale centered at `zmid=0`, fixed bounds `zmin=-1, zmax=1`, and visible numeric cell labels so values do not rely on color alone.

## 6. Code Organization and Dependency Conventions

### 6.1 Module and Component Conventions

- `data.py`, `correlation.py`, and `explanations.py` MUST NOT import `streamlit` or `plotly`.
- Keep each module focused on one layer:
  - `data.py` — data loading, cleaning, alignment, returns calculation.
  - `correlation.py` — static/rolling correlation, pair highlights, hierarchical clustering.
  - `charts.py` — Plotly figures.
  - `explanations.py` — concise in-app educational text and tooltip constants.
  - `app.py` — Streamlit UI wiring and caching.

### 6.2 Dependency Conventions

- Manage dependencies exclusively with `uv` and commit `uv.lock` for reproducibility.
- Declare runtime and dev dependencies in `pyproject.toml`. (Export `requirements.txt` only if required by Streamlit Community Cloud.)
- Do not introduce new third-party packages without justification.

## 7. Error Handling and Logging Conventions

- Validate inputs at module boundaries: ticker count (`2 <= len <= 20`), date range (`start < end`), valid enum values, rolling window (`>= 2` and `<= len(returns)`).
- Surface user-facing errors cleanly in Streamlit via `st.error()` / `st.warning()` / `st.info()` instead of raw tracebacks.
- Do not silently suppress exceptions.

## 8. Testing Code Conventions

### 8.1 Test Organization

- Test directory: `tests/` mirroring `src/correlation_heatmap/` (`test_data.py`, `test_correlation.py`).
- Test functions named `test_<unit>_<scenario>_<expected>()`.
- Shared synthetic DataFrames and mocked `yfinance` responses placed in `tests/conftest.py`.

### 8.2 Test Implementation

- Unit tests MUST be deterministic and MUST NOT make live network calls to `yfinance`.
- Verify numerical results using `pytest.approx` or `np.testing.assert_allclose` with tolerance `1e-9`.
- Run coverage via `uv run pytest --cov=correlation_heatmap --cov-report=term-missing`.

## 9. Project-Specific Implementation Restrictions

- Do not hardcode ticker symbols or rolling defaults inside `correlation.py`; pass them as parameters with documented defaults.
- Do not mix UI widgets or Streamlit caching decorators into `data.py` or `correlation.py`.
- Do not bypass `ruff`, `pyright`, or `pre-commit` checks without documented justification.

## 10. Exceptions and Deviations

Deviations require clear justification. Significant architectural or technical deviations should be recorded as an ADR in `docs/adr/`.

## 11. References and Supporting Materials

| Reference                 | Description                                                           |
| ------------------------- | --------------------------------------------------------------------- |
| PEP 8                     | Python style guide.                                                   |
| Ruff Documentation        | Linting and formatting reference.                                     |
| SciPy `cluster.hierarchy` | Linkage and leaf ordering documentation.                              |
| `pyproject.toml`          | Authoritative dependency and tool configuration (created in Phase 7). |

## 12. Document Revision History

| Version | Date       | Changes       | Author    |
| ------- | ---------- | ------------- | --------- |
| 1.0.0   | 2026-12-26 | Initial draft | Agra Yuda |
