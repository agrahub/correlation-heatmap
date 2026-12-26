# Correlation Heatmap

> A modular, tested Python library and interactive Streamlit + Plotly web dashboard for exploring stock return correlations—with built-in educational explanations of every method, chart, and assumption.

---

## Table of Contents

- [Overview](#1-overview)
- [Features](#2-features)
- [Demo / Screenshots](#3-demo--screenshots)
- [Architecture & Methodology](#4-architecture--methodology)
- [Technology Stack](#5-technology-stack)
- [Prerequisites](#6-prerequisites)
- [Installation](#7-installation)
- [Usage](#8-usage)
- [Configuration](#9-configuration)
- [Project Structure](#10-project-structure)
- [Documentation](#11-documentation)
- [Testing & Validation](#12-testing--validation)
- [Deployment](#13-deployment)
- [Limitations](#14-limitations)
- [Roadmap](#15-roadmap)
- [Contributing](#16-contributing)
- [License](#17-license)
- [Contact](#18-contact)

---

# 1. Overview

## 1.1. Introduction

Correlation Heatmap retrieves historical stock prices via `yfinance`, cleans and aligns return series into a consistent `(Date index, ticker columns)` matrix, computes static, rolling, and clustered return correlations, and highlights the strongest positive and negative pairs. The calculation library is strictly decoupled from the Streamlit UI so it can be reused and tested independently.

## 1.2. Motivation

Built as a standalone quantitative finance project (following _Returns Volatility Dashboard_) to understand correlation mechanics individually before potentially combining components into an aggregate portfolio/risk dashboard.

## 1.3. Objectives

- Expose correlation assumptions transparently (price basis, frequency, missing-data alignment, return type, correlation method, rolling window).
- Include clear **in-app educational explanations** right beside every major control and chart.
- Maintain `>85%` `pytest` code coverage on the calculation library with zero live network calls in unit tests.

## 1.4. Intended Audience

Technical recruiters, hiring managers, quantitative finance beginners, and retail investors exploring stock diversification and co-movement.

---

# 2. Features

- **Static Correlation Matrix Heatmap:** Interactive heatmap (`-1` to `+1`, diverging color scale centered at `0`) with numeric annotations and hover details.
- **Configurable Methodology:** Toggle price basis (`Adj Close` / `Close`), frequency (`Daily` / `Weekly` / `Monthly`), missing-data alignment (`drop` / `ffill`), return type (`simple` / `log`), and correlation method (`Pearson` / `Spearman` / `Kendall`).
- **Clustered Heatmap:** Hierarchical clustering reordering via correlation distance $d = \sqrt{2(1 - \rho)}$ and `average` linkage (active when `>= 3` tickers are selected).
- **Strongest Pairs Highlight:** Top 3 most positive and top 3 most negative unique off-diagonal pairs (auto-capped for small baskets).
- **Rolling Correlation Over Time:** Multi-pair interactive line chart with an adjustable rolling window slider (in observations).
- **In-App Educational Explanations:** Contextual tooltips and expandable "How to read this" panels explaining what each method measures and its limitations.

---

# 3. Demo / Screenshots

- **Live Demo:** [https://corrheat.yudaworks.com](https://corrheat.yudaworks.com)
- **Screenshots:** ![Dashboard Overview](docs/assets/overview.png)

---

# 4. Architecture & Methodology

The repository separates pure data loading (`data.py`), correlation math (`correlation.py`), and educational copy (`explanations.py`) from Plotly chart builders (`charts.py`) and the Streamlit UI (`app.py`).

```mermaid
flowchart LR
    U["User / Browser"] --> UI["app.py (Streamlit UI)"]
    UI --> DATA["data.py (yfinance & Returns)"]
    DATA --> CORR["correlation.py (Correlation & Clustering)"]
    CORR --> CHARTS["charts.py (Plotly Figures)"]
    EXP["explanations.py (In-App Education)"] --> UI
    CHARTS --> UI
```

Detailed mathematical formulas and assumptions will be documented in `docs/methodology.md` during implementation.

---

# 5. Technology Stack

| Technology / Tool                 | Version                | Purpose                                                          |
| --------------------------------- | ---------------------- | ---------------------------------------------------------------- |
| Python                            | `>=3.12` (local: 3.14) | Core language                                                    |
| `uv`                              | Latest compatible      | Environment and lockfile management                              |
| `pandas` / `numpy`                | Latest compatible      | Time-series alignment, returns, numerical computation            |
| `scipy`                           | Latest compatible      | Hierarchical clustering (`linkage`, `squareform`, `leaves_list`) |
| `yfinance`                        | Latest compatible      | Historical stock price retrieval                                 |
| `plotly`                          | Latest compatible      | Interactive visualizations                                       |
| `streamlit`                       | Latest compatible      | Web dashboard UI                                                 |
| `pytest` / `pytest-cov`           | Latest compatible      | Automated testing and coverage                                   |
| `ruff` / `pyright` / `pre-commit` | Latest compatible      | Linting, formatting, type checking, commit hooks                 |

---

# 6. Prerequisites

- `uv`
- Python `>=3.12`
- Git
- Internet access (for fetching live stock data via `yfinance`)

---

# 7. Installation

```bash
git clone https://github.com/agrahub/correlation-heatmap.git
cd correlation-heatmap
uv sync
uv run pre-commit install  # mandatory: runs ruff + pyright checks on git commit
```

_(Note: `pyproject.toml`, `uv.lock`, and package files will be created during repository initialization.)_

---

# 8. Usage

```bash
# [Placeholder — confirm exact entry command after repository initialization]
uv run streamlit run src/correlation_heatmap/app.py
```

---

# 9. Configuration

| Parameter          | Description                         | Default Value                         |
| ------------------ | ----------------------------------- | ------------------------------------- |
| Tickers            | Stocks to compare (2–20 tickers)    | `AAPL`, `MSFT`, `GOOGL`, `JPM`, `XOM` |
| Lookback           | Historical date range               | 3 years ending today                  |
| Price Basis        | `Adj Close` or raw `Close`          | `Adj Close`                           |
| Frequency          | Resampling frequency                | Daily (`D`)                           |
| Missing Data       | Alignment policy (`drop` / `ffill`) | `drop`                                |
| Return Type        | `simple` or `log`                   | `simple`                              |
| Correlation Method | `pearson`, `spearman`, or `kendall` | `pearson`                             |
| Rolling Window     | Observations per window             | `63` (D) / `12` (W) / `12` (M)        |
| Cache TTL          | Streamlit `yfinance` cache lifetime | `3600` seconds (1 hour)               |

---

# 10. Project Structure

```text
correlation-heatmap/
├── src/
│   └── correlation_heatmap/
│       ├── __init__.py
│       ├── data.py
│       ├── correlation.py
│       ├── charts.py
│       ├── explanations.py
│       └── app.py
├── tests/
├── docs/
│   ├── PROJECT_SPECIFICATION.md
│   ├── PROJECT_CODING_STANDARDS.md
│   ├── methodology.md          # Planned during implementation
│   └── adr/
│       └── 0001-deployment-and-clustering.md
├── AGENTS.md
├── SOFTWARE_DEVELOPMENT_GUIDELINES.md
├── README.md
├── LICENSE
├── .pre-commit-config.yaml
├── uv.lock
└── pyproject.toml
```

---

# 11. Documentation

| Document                                                              | Description                                                         |
| --------------------------------------------------------------------- | ------------------------------------------------------------------- |
| [AI Agent Instructions](AGENTS.md)                                    | Instructions and workflows for AI coding agents.                    |
| [Software Development Guidelines](SOFTWARE_DEVELOPMENT_GUIDELINES.md) | General software engineering principles and practices.              |
| [Project Specification](docs/PROJECT_SPECIFICATION.md)                | Project requirements, scope, architecture, and implementation plan. |
| [Project Coding Standards](docs/PROJECT_CODING_STANDARDS.md)          | Project-specific coding conventions and implementation standards.   |
| [Architecture Decision Records](docs/adr/)                            | Records of significant architectural and technical decisions.       |

---

# 12. Testing & Validation

```bash
uv run pytest --cov=correlation_heatmap --cov-report=term-missing
uv run ruff check .
uv run pyright
```

Target: `>85%` coverage on `src/correlation_heatmap/` calculation modules with zero live network calls in unit tests.

---

# 13. Deployment

Target platform: **Streamlit Community Cloud** connected to this GitHub repository, routed through **Cloudflare** custom domain / single redirect at `https://corrheat.yudaworks.com`. Final deployment steps will be updated once live.

---

# 14. Limitations

- Not investment advice; strictly educational and analytical.
- Depends on Yahoo Finance data availability via `yfinance`.
- Daily correlations across assets in different time zones can appear understated due to non-overlapping trading hours (try weekly/monthly frequency).

---

# 15. Roadmap

- [ ] v1: Core library, `explanations.py`, `pytest` suite (`>85%` coverage), Streamlit + Plotly dashboard, public deployment at `corrheat.yudaworks.com`.
- [ ] v2: Inline dendrogram option, calendar/missing-date diagnostics UI, market regime comparisons, CSV/image export, eventual integration into an aggregate quant dashboard.

---

# 16. Contributing

1. Fork the repository.
2. Create a new branch for your changes.
3. Implement changes following `docs/PROJECT_CODING_STANDARDS.md`.
4. Ensure `uv run pre-commit run --all-files` and `uv run pytest` pass.
5. Submit a pull request.

---

# 17. License

This project is distributed under the [MIT](LICENSE) License.

---

# 18. Contact

**Author:** Agra Yuda

- GitHub: https://github.com/agrahub
- Email: hub.agrayuda@gmail.com
- Live App: https://corrheat.yudaworks.com
