# AGENTS.md

## 1. Project Context

- **Project Name:** Correlation Heatmap (`correlation-heatmap`)
- **Project Description:** Reusable Python correlation analysis library decoupled from a Streamlit + Plotly web dashboard with built-in educational explanations, using `yfinance` equity data.
- **Project Specification:** `docs/PROJECT_SPECIFICATION.md`

Before performing significant work, understand the relevant project context and existing implementation.

## 2. Documentation References

| Document                             | When to Consult                                                                                 |
| ------------------------------------ | ----------------------------------------------------------------------------------------------- |
| `README.md`                          | Understanding the project, installation, configuration, and usage.                              |
| `docs/PROJECT_SPECIFICATION.md`      | Understanding requirements (`FR-*`, `NFR-*`), scope, constraints, and expected behavior.        |
| `docs/PROJECT_CODING_STANDARDS.md`   | Understanding project-specific Python, Ruff, Pyright, Streamlit, SciPy, and pytest conventions. |
| `docs/adr/`                          | Understanding architectural decisions (deployment, clustering distance/linkage).                |
| `SOFTWARE_DEVELOPMENT_GUIDELINES.md` | Understanding general software engineering principles.                                          |

Consult only the information necessary for the task.

## 3. Task Execution Workflow

1. **Understand:** Identify requested outcome, inspect relevant modules (`src/correlation_heatmap/`), and consult applicable docs.
2. **Plan:** Determine affected files and avoid changes outside the requested scope.
3. **Implement:** Follow `docs/PROJECT_CODING_STANDARDS.md`; keep `data.py`, `correlation.py`, and `explanations.py` free of `streamlit`/`plotly` imports. Install explicitly approved dependencies with `uv add <package>` (or `uv add --dev <package>`) so `pyproject.toml` and `uv.lock` stay synchronized.
4. **Verify:** Run `uv run pytest --cov=correlation_heatmap --cov-report=term-missing`, `uv run ruff check .`, and `uv run pyright` (and ensure mandatory `pre-commit` hooks pass).
5. **Report:** Summarize changes, files touched, test/verification results, and any remaining limitations.

## 4. Documentation and Decision Management

- Consult the PSD before changing requirements or scope (do not pull v2 backlog items into v1 unrequested).
- Keep in-app educational copy synchronized in `explanations.py` when adding or changing controls, metrics, or charts.
- Update `docs/adr/` for significant new architectural decisions.
- Update `README.md` if setup, entry commands, or deployment URLs change.

## 5. Change and Operation Boundaries

- Limit changes to the requested scope.
- Use `uv` for all environment, dependency, and execution commands (`uv run`, `uv add`, `uv sync`); do not use raw `pip`, `venv`, or unprefixed `pytest`/`ruff` commands.
- Do not introduce unnecessary dependencies beyond `pyproject.toml` and never edit `uv.lock` manually.
- Do not make live `yfinance` calls in unit tests.
- Do not commit, push, publish, deploy, or perform destructive operations without explicit authorization.
- Never claim tests or checks passed unless they were actually executed.

## 6. Completion Criteria

A task is complete when the requested change is implemented, relevant `pytest`, `ruff`, `pyright`, and `pre-commit` checks have been run and reported, necessary doc updates are complete, and remaining limitations are noted.
