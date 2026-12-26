# PROJECT SPECIFICATION DOCUMENT (PSD)

> **Document purpose:** Define the project's purpose, requirements, scope, design, implementation approach, and verification criteria in a centralized document.
>
> **Standard reference:** ISO/IEC/IEEE 29148:2018 — Requirements Engineering.
>
> **Document status:** Approved

---

## Document Control

| Attribute        | Details                                             |
| ---------------- | --------------------------------------------------- |
| Project Name     | Correlation Heatmap                                 |
| Project ID       | PRJ-002                                             |
| Document Version | 1.0.0                                               |
| Document Status  | Approved                                            |
| Author           | Agra Yuda                                           |
| Created Date     | 2026-12-26                                          |
| Last Updated     | 2026-12-26                                          |
| Project Type     | Software (Python Library + Web Application)         |
| Repository       | https://github.com/agrahub/correlation-heatmap      |
| License          | MIT                                                 |

---

# 1. Project Overview

## 1.1. Project Description

Correlation Heatmap is a standalone, modular Python calculation library decoupled from an interactive Streamlit + Plotly web dashboard. It retrieves historical stock prices via `yfinance`, cleans and aligns return series into a consistent `(Date index, ticker columns)` matrix, computes static, rolling, and clustered return correlations across multiple stocks, highlights the strongest positive and negative pairs, and embeds clear in-app educational explanations so users understand *what* each visual means and *when* its assumptions break down.

## 1.2. Background & Motivation

Built as the next standalone quantitative finance project following *Returns Volatility Dashboard* (`returns-volatility-dashboard`), with the goal of mastering correlation analysis independently—covering both Quant Developer engineering discipline and Quant Research intuition—before potentially combining components into a larger aggregate portfolio dashboard later.

## 1.3. Problem Statement

Volatility metrics show how risky individual stocks are on their own, but not whether multiple stocks move together or offset each other. Without visibility into pairwise correlations and how they evolve over time, a portfolio can look diversified while actually concentrating risk in similar bets—especially during market stress when correlations shift. In addition, many beginner tools present raw heatmaps without explaining the math, limitations, or interpretation behind correlation methods and clustering.

## 1.4. Objectives

- Deeply understand correlation analysis mechanics (static vs. rolling windows, Pearson vs. Spearman vs. Kendall, missing/misaligned dates, hierarchical clustering).
- Retrieve, inspect, and clean historical stock market data via `yfinance` using a standardized returns-table contract (`Date` index, one column per ticker).
- Design and implement a reusable, modular Python correlation library decoupled from the UI layer.
- Provide **in-app educational explanations** alongside every major chart and control so learners can interpret outputs directly in the dashboard.
- Publicly deploy the interactive Streamlit + Plotly dashboard via Streamlit Community Cloud and Cloudflare (`corrheat.yudaworks.com`).
- Achieve `>85%` automated `pytest` code coverage on calculation modules and publish clear formula/methodology documentation (`docs/methodology.md`).

## 1.5. Expected Outcomes

- Standalone GitHub repository (`correlation-heatmap`).
- Modular Python package (`src/correlation_heatmap/`) with `pytest` suite (`>85%` coverage).
- Interactive Streamlit + Plotly web dashboard with embedded educational explanations, live at `https://corrheat.yudaworks.com`.
- `README.md`, `docs/PROJECT_SPECIFICATION.md`, `docs/PROJECT_CODING_STANDARDS.md`, `AGENTS.md`, `docs/adr/0001-deployment-and-clustering.md`, and `docs/methodology.md` (to be authored during implementation).

---

# 2. Scope & Boundaries

## 2.1. Project Scope

### In Scope (v1)

- Multi-ticker historical stock data retrieval via `yfinance` (min **2**, max **20** tickers; defaults: `AAPL`, `MSFT`, `GOOGL`, `JPM`, `XOM`; default 3-year lookback).
- Configurable methodology parameters:
  - **Price basis:** `Adj Close` (default) vs. raw `Close`.
  - **Data frequency:** `Daily` (default), `Weekly`, `Monthly`.
  - **Missing-data alignment:** `drop` (default, inner intersection) vs. `ffill` (union with forward-fill).
  - **Return type:** `simple` (default) vs. `log` returns.
  - **Correlation method:** `Pearson` (default), `Spearman`, `Kendall`.
  - **Rolling correlation window:** measured in observations/periods (defaults: `63` daily, `12` weekly, `12` monthly).
- **Static Correlation Matrix Heatmap:** Interactive heatmap with values, color scale centered at `0` (`-1` to `+1`), and hover details.
- **Clustered Heatmap:** Hierarchical clustering reordering using correlation distance $d = \sqrt{2(1 - \rho)}$ and `average` linkage (active when `>= 3` tickers; graceful notice when `< 3`).
- **Strongest Pairs Highlight:** Compact summary of the top **3** most positive and top **3** most negative unique off-diagonal pairs (auto-capped when fewer unique pairs exist).
- **Rolling Correlation Over Time:** Interactive line chart supporting **1 or multiple** user-selected pairs (defaulting to 1 pair).
- **In-App Educational Explanations:** Contextual tooltips, short "How to read this" callouts/expanders explaining Pearson vs. Spearman vs. Kendall, simple vs. log returns, `drop` vs. `ffill` trade-offs, rolling regime shifts, and clustering distance intuition.
- **Caching:** `@st.cache_data(ttl=3600)` (1 hour) for `yfinance` fetches plus lightweight spinner/note for slow rolling Kendall calculations.

### Out of Scope

- Merging or bundling into *Returns Volatility Dashboard* (kept intentionally separate for v1).
- Extracting a shared cross-project core data package/library (deferred until more projects warrant it).
- Dendrogram rendering alongside the clustered heatmap (optional/deferred beyond v1).
- Dedicated missing-date / trading-calendar diagnostics UI (v2 backlog).
- Market regime comparison view and CSV/image exports (v2 backlog).
- Investment advice, trade signals, buy/sell recommendations, or live trading.
- Non-equity asset classes (v1 focuses on stocks).
- Machine learning models or predictive forecasting.

## 2.2. Intended Users / Stakeholders

| Stakeholder | Role | Expectations / Interests |
| --- | --- | --- |
| Agra Yuda | Project Owner / Developer | Learn correlation mechanics, ship a clean, educational, well-tested portfolio app within 1–2 days. |
| Technical Recruiters / Hiring Managers | Primary Evaluator | Clean modular architecture, >85% test coverage, live demo URL, thoughtful engineering docs. |
| Quant Beginners / Retail Investors | Secondary User | Intuitive heatmaps, clear in-app explanations of math/assumptions, no black-box behavior. |

## 2.3. Use Cases / Applications

- **Portfolio Diversification Check:** Inspect whether a basket of stocks truly diversifies risk or secretly moves in lockstep.
- **Interactive Method & Regime Exploration:** Toggle Pearson/Spearman/Kendall, rolling windows, and `drop`/`ffill` alignment while reading concise in-app explanations of why numbers shift.
- **Portfolio Demo & Review:** Recruiters visit `https://corrheat.yudaworks.com` to evaluate both technical implementation and educational clarity.
- **Programmatic Reuse:** Import pure data and correlation functions from `correlation_heatmap` directly in Python scripts/notebooks without invoking Streamlit.

---

# 3. Requirements Specification

## 3.1. Functional Requirements

| ID | Requirement | Priority | Verification Method |
| --- | --- | --- | --- |
| FR-001 | The system shall fetch historical OHLCV stock prices for 2 to 20 user-selected tickers via `yfinance` for a configurable date range (defaults: `AAPL, MSFT, GOOGL, JPM, XOM`, 3-year lookback ending today). | High | Test |
| FR-002 | The system shall allow selecting price basis between `Adj Close` (default) and raw `Close`. | High | Test |
| FR-003 | The system shall allow resampling price series to `Daily` (default), `Weekly`, or `Monthly` frequency. | High | Test |
| FR-004 | The system shall align dates across tickers using either `drop` (default, removes dates with any missing value) or `ffill` (keeps union of dates and forward-fills missing prices). | High | Test |
| FR-005 | The system shall compute period returns using either `simple` (default) or `log` returns, returning a standardized `DataFrame` indexed by `Date` with one column per ticker. | High | Test |
| FR-006 | The system shall compute static pairwise correlation matrices using `Pearson` (default), `Spearman`, or `Kendall`. | High | Test |
| FR-007 | The system shall compute rolling pairwise correlations for 1 or more user-selected stock pairs over a user-selected window in observations (defaults: `63` daily, `12` weekly, `12` monthly). | High | Test |
| FR-008 | The system shall compute hierarchical clustering ticker ordering using correlation distance $d = \sqrt{2(1 - \rho)}$ and `average` linkage when `>= 3` valid tickers exist, and skip clustering gracefully with an informative message when `< 3` tickers are provided. | High | Test |
| FR-009 | The system shall identify and display the top 3 most positive and top 3 most negative unique off-diagonal pairs (auto-capped when fewer unique pairs exist). | Medium | Test |
| FR-010 | The dashboard shall render interactive Plotly visualizations for the static heatmap, clustered heatmap, and rolling correlation line chart. | High | Inspection |
| FR-011 | The dashboard shall provide concise **in-app educational explanations** (contextual help tooltips and expandable explanation panels) covering return types, alignment trade-offs, correlation methods, rolling regimes, clustering intuition, and limitations. | High | Inspection |
| FR-012 | The system shall gracefully handle invalid tickers, empty date ranges, `< 2` or `> 20` tickers, insufficient rolling-window observations, constant-variance/`NaN` correlation pairs, and `yfinance` errors with clear user-facing messages instead of raw tracebacks. | High | Test |
| FR-013 | The dashboard shall cache `yfinance` fetches with `@st.cache_data(ttl=3600)` and display a spinner/informational note when running potentially slow rolling Kendall computations. | Medium | Inspection |

## 3.2. Non-Functional Requirements

| ID | Category | Requirement | Verification Method |
| --- | --- | --- | --- |
| NFR-001 | Maintainability | Core modules (`data.py`, `correlation.py`, `explanations.py`) shall contain **zero** imports from `streamlit` or `plotly`. | Inspection |
| NFR-002 | Accuracy | Static correlation, rolling correlation, return series, and distance-matrix outputs shall match independent reference calculations (`pandas`/`scipy`/`numpy`) within tolerance `1e-9`. | Test |
| NFR-003 | Quality / Coverage | Automated `pytest` suite shall achieve `>85%` line coverage on `src/correlation_heatmap/` calculation modules using deterministic synthetic/mocked data (zero live network calls). | Test |
| NFR-004 | Code Quality | Codebase shall comply with PEP 8, pass `ruff check`, `ruff format --check`, and `pyright`, enforced via mandatory `pre-commit` hooks. | Inspection |
| NFR-005 | Performance | Parameter toggles (return type, method, window) shall recalculate from cached price data without redundant network requests. | Inspection |
| NFR-006 | Cost | Total infrastructure, API, library, and hosting cost shall be \$0 using open-source and free-tier services. | Review |
| NFR-007 | Availability | Public dashboard shall be accessible over HTTPS at `https://corrheat.yudaworks.com` (Streamlit Community Cloud + Cloudflare redirect/custom domain). | Inspection |
| NFR-008 | Usability / Accessibility | Heatmaps shall use a diverging color scale centered at `0` with explicit numeric annotations (not color alone) so values remain readable for color-vision-deficient users. | Inspection |

## 3.3. Technical / System Requirements

| ID | Requirement | Specification |
| --- | --- | --- |
| SYS-001 | Python Runtime | `requires-python = ">=3.12"` (local development on Python 3.14; cloud runtime aligned with Streamlit Community Cloud support). |
| SYS-002 | Package Layout | `src/` layout managed with `uv` (`pyproject.toml` + `uv.lock`); importable package `correlation_heatmap`. |
| SYS-003 | Local Hardware | Windows PC — 8th Gen Intel Core i7-8750H (12 CPUs, ~2.20 GHz), 24 GB RAM, NVIDIA GeForce GTX 1050 (4 GB VRAM). |

## 3.4. Interface Requirements

- **User Interface:** Streamlit web application with sidebar controls, summary pair highlights, interactive Plotly charts, and expandable in-app educational explanations.
- **Software / Library API:** Pure Python functions accepting `pandas.DataFrame` / `pandas.Series` and typed scalars, returning structured `pandas` objects or dataclasses/dicts.
- **External API:** `yfinance` historical market data endpoints (read-only, no API key required).

## 3.5. Data Requirements

- **Inputs:** Ticker symbols (`list[str]`, 2–20 items), start/end dates (`datetime.date`), frequency (`"D"`, `"W"`, `"M"`), price basis (`"Adj Close"` / `"Close"`), missing-data policy (`"drop"` / `"ffill"`), return type (`"simple"` / `"log"`), correlation method (`"pearson"` / `"spearman"` / `"kendall"`), rolling window (`int >= 2`).
- **Standardized Returns Contract:** `pandas.DataFrame` with sorted `DatetimeIndex` named `Date` and one numeric column per ticker symbol (compatible with future aggregate dashboard composition).
- **Outputs:** Static correlation matrix `DataFrame`, clustered correlation matrix `DataFrame` + ordered ticker list, top positive/negative pair list, rolling correlation `DataFrame` indexed by `Date`, Plotly `go.Figure` objects, and educational copy blocks.
- **Validation:** Reject empty/invalid ticker lists, `< 2` or `> 20` tickers, `start_date >= end_date`, invalid enum values, rolling window `< 2` or exceeding series length, and matrices containing unrecoverable `NaN` values prior to SciPy linkage.

---

# 4. Proposed Solution & Design

## 4.1. Solution Overview

A clean five-module architecture separates market data retrieval & returns shaping (`data.py`), pure correlation/clustering math (`correlation.py`), interactive Plotly figure construction (`charts.py`), first-class educational copy (`explanations.py`), and Streamlit UI orchestration (`app.py`).

## 4.2. System Architecture

```mermaid
flowchart LR
    U["User / Browser"] --> UI["app.py (Streamlit UI)"]
    UI --> CACHE["Streamlit Cache (ttl=3600s)"]
    CACHE --> DATA["data.py (yfinance Loader & Returns)"]
    DATA --> YF[("yfinance API")]
    DATA --> CORR["correlation.py (Static, Rolling, Pairs, Clustering)"]
    CORR --> CHARTS["charts.py (Plotly Figure Builders)"]
    EXP["explanations.py (Educational Copy & Tooltips)"] --> UI
    CHARTS --> UI
    CORR --> UI
```

## 4.3. Component Breakdown

| Component | Description | Responsibility |
| --- | --- | --- |
| `src/correlation_heatmap/data.py` | Data loader & returns contract | Fetch `yfinance` prices, normalize `MultiIndex` columns, select price basis, resample D/W/M, align dates (`drop`/`ffill`), compute `simple`/`log` returns. |
| `src/correlation_heatmap/correlation.py` | Correlation & clustering engine | Pure functions for static correlation (`pearson`/`spearman`/`kendall`), rolling pairwise correlation, top-N positive/negative unique pairs, and hierarchical clustering reordering (`average`, $d = \sqrt{2(1-\rho)}$). |
| `src/correlation_heatmap/charts.py` | Plotly figure builders | Construct interactive `go.Figure` objects for static heatmap, clustered heatmap, and rolling correlation line chart with readable annotations and centered diverging scales. |
| `src/correlation_heatmap/explanations.py` | Educational content module | Centralize concise, accurate in-app explanations, sidebar tooltips, "How to read this" panels, and method comparison notes so `app.py` stays clean. |
| `src/correlation_heatmap/app.py` | Streamlit UI layer | Render sidebar controls, `@st.cache_data(ttl=3600)` fetch wrapper, pair highlights, charts, educational expanders, and friendly error notices. |

## 4.4. Workflow / Operational Flow

1. User configures tickers (default `AAPL, MSFT, GOOGL, JPM, XOM`), 3-year date range, price basis, frequency, alignment policy, return type, correlation method, and rolling window.
2. `app.py` validates inputs and invokes the cached `data.py` loader to obtain a clean price matrix (fetching from `yfinance` only on cache miss).
3. `data.py` computes returns in the standardized `(Date index, ticker columns)` format.
4. `correlation.py` computes the static correlation matrix, extracts top-3 positive/negative unique pairs, runs hierarchical clustering (when `>= 3` valid tickers exist), and computes rolling correlations for selected pair(s).
5. `charts.py` constructs Plotly figures; `explanations.py` supplies contextual tooltips and expandable learning notes.
6. `app.py` renders charts, summary highlights, warnings (e.g., `< 3` tickers or slow rolling Kendall), and educational explanations.

## 4.5. Design Decisions

| ID | Decision | Rationale | Alternatives Considered |
| --- | --- | --- | --- |
| DD-001 | Deploy on Streamlit Community Cloud + Cloudflare custom domain (`corrheat.yudaworks.com`) | Persistent Python runtime avoids browser CORS/Wasm issues and fits the 1–2 day timeline cleanly. (See ADR-0001.) | `stlite` (Pyodide) on Cloudflare Pages. |
| DD-002 | Use domain-specific modules (`correlation.py`, `explanations.py`) rather than generic `metrics.py` | Better reflects correlation-only scope and makes in-app education a first-class, maintainable component. | Reusing `metrics.py` + embedding prose directly inside `app.py`. |
| DD-003 | Hierarchical clustering with $d = \sqrt{2(1 - \rho)}$ and `average` linkage (reordered heatmap only) | Groups co-moving assets together cleanly, is a standard quantitative distance metric, and keeps v1 focused without dendrogram layout overhead. (See ADR-0001.) | $d = 1 - |\rho|$ (groups opposite hedges together), `ward` linkage, full inline dendrogram. |
| DD-004 | Set `requires-python = ">=3.12"` and manage dependencies via `uv` | Keeps local Python 3.14 dev aligned with cloud binary wheel compatibility while maintaining reproducible locks. | Pinning strictly to Python 3.14 or using unpinned `pip` only. |
| DD-005 | Cache `yfinance` calls with `ttl=3600` | Prevents rate-limiting and ensures instantaneous recalculation when toggling parameters. | Uncached live fetching on every Streamlit rerun. |

---

# 5. Technology Stack & Resources

## 5.1. Software & Development Tools

| Technology / Tool | Version | Purpose |
| --- | --- | --- |
| Python | `>=3.12` (local: 3.14) | Core language |
| `uv` | Latest compatible | Environment, dependency resolution, and lockfile management |
| `pandas` | Latest compatible | Time-series alignment, resampling, returns, static & rolling correlation |
| `numpy` | Latest compatible | Vectorized numerical/log operations and distance-matrix clamping |
| `scipy` | Latest compatible | Hierarchical clustering (`squareform`, `linkage`, `leaves_list`) |
| `plotly` | Latest compatible | Interactive heatmaps and rolling correlation line charts |
| `streamlit` | Latest compatible | Interactive web dashboard UI |
| `yfinance` | Latest compatible | Historical stock price retrieval |
| `pytest` / `pytest-cov` | Latest compatible | Automated unit testing and coverage reporting |
| `ruff` | Latest compatible | Linting, formatting, and import sorting |
| `pyright` | Latest compatible | Static type checking |
| `pre-commit` | Latest compatible | Mandatory local commit checks (`ruff`, `pyright`) |

## 5.2. Hardware / Physical Components

N/A (software-only project; developed on Windows PC — 8th Gen Intel Core i7-8750H, 24 GB RAM, NVIDIA GeForce GTX 1050 4 GB VRAM).

## 5.3. Datasets / External Resources

| Resource | Source | Purpose | License / Access |
| --- | --- | --- | --- |
| Historical Equity Prices | Yahoo Finance via `yfinance` | Stock price time series for user-selected tickers | Free public API access (no key) |

## 5.4. Development Environment

Windows PC, VS Code, Antigravity, `uv`, Git/GitHub (`https://github.com/agrahub/correlation-heatmap`), Cloudflare account (`corrheat.yudaworks.com`).

---

# 6. Implementation Plan

## 6.1. Development Methodology

Iterative, test-driven development targeting a 1–2 day turnaround: core data and correlation engine first, followed by educational copy, Plotly figures, Streamlit wiring, verification, and deployment.

## 6.2. Development Phases

| Phase | Description | Deliverable | Status |
| --- | --- | --- | --- |
| 1. Planning | Brief analysis, discovery interview, specification docs | Approved PSD, PCS, README, AGENTS.md, ADR-0001 | In Progress |
| 2. Repository Init | Scaffold `src/` layout, `uv`, `ruff`, `pyright`, `pre-commit` | Ready-to-code repo skeleton | Not Started |
| 3. Core Engine | Implement `data.py` and `correlation.py` | Pure tested data & math library | Not Started |
| 4. UI & Education | Implement `explanations.py`, `charts.py`, `app.py` | Working interactive Streamlit dashboard | Not Started |
| 5. Testing & Docs | Achieve `>85%` `pytest` coverage, pass `ruff`/`pyright`, write `docs/methodology.md` | Verified codebase & methodology guide | Not Started |
| 6. Deployment | Deploy to Streamlit Community Cloud + configure `corrheat.yudaworks.com` | Live HTTPS URL + updated README | Not Started |

## 6.3. Implementation Details

Core mathematical formulas (to be expanded in `docs/methodology.md`):

- **Simple return:** $r_t = \frac{P_t}{P_{t-1}} - 1$
- **Log return:** $r_t = \ln\left(\frac{P_t}{P_{t-1}}\right)$
- **Pearson correlation:** linear co-movement between return series $X, Y$.
- **Spearman correlation:** Pearson correlation on ranked returns (captures monotonic relationships; less sensitive to outliers).
- **Kendall's $\tau$:** concordance/discordance measure on pairs of observations ($O(n^2)$ per window).
- **Correlation distance for clustering:** $d_{ij} = \sqrt{\max(0,\ 2(1 - \rho_{ij}))}$ (clamping guards against floating-point values slightly below `0` when $\rho_{ij} \approx 1.0$).

## 6.4. Project Structure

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
│   ├── conftest.py
│   ├── test_data.py
│   └── test_correlation.py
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
├── pyproject.toml
├── uv.lock
└── .gitignore
```

---

# 7. Verification & Validation

## 7.1. Verification Strategy

Deterministic `pytest` unit tests with synthetic DataFrames and mocked `yfinance` calls (zero live network requests), static checks (`ruff`, `pyright`) via mandatory `pre-commit`, and manual end-to-end inspection of the live Streamlit dashboard and educational content.

## 7.2. Test Plan

| Test ID | Requirement ID | Test Description | Expected Result | Status |
| --- | --- | --- | --- | --- |
| TST-001 | FR-001, FR-012 | Mock `yfinance` for valid (2–20), invalid, empty, `<2`, and `>20` ticker inputs | Valid returns normalized prices; invalid/out-of-bounds raises clear error | Pending |
| TST-002 | FR-002, FR-003 | Select `Adj Close` vs. `Close` and resample `D`/`W`/`M` | Exact column selected and expected period-end rows returned | Pending |
| TST-003 | FR-004, FR-005 | Align staggered holiday dates (`drop` vs. `ffill`) and compute `simple`/`log` returns | Matches `(Date, ticker)` contract and reference returns within `1e-9` | Pending |
| TST-004 | FR-006, NFR-002 | Compute Pearson, Spearman, and Kendall matrices on known synthetic returns | Symmetric matrix with `1.0` diagonal; matches reference within `1e-9` | Pending |
| TST-005 | FR-007, NFR-002 | Compute rolling pairwise correlations (1 and multiple pairs, window edge cases) | Matches `pandas` reference within `1e-9`; validates window bounds | Pending |
| TST-006 | FR-008, FR-012 | Cluster matrices with `>=3` tickers, `<3` tickers, and constant-variance/`NaN` series | Valid permutation order for `>=3`; graceful handling/error otherwise | Pending |
| TST-007 | FR-009 | Extract top-3 positive and top-3 negative unique off-diagonal pairs | No self-pairs or mirror duplicates; auto-capped when `<6` pairs exist | Pending |
| TST-008 | NFR-003 | Run `uv run pytest --cov=correlation_heatmap` | Coverage `>85%` on calculation modules | Pending |
| TST-009 | NFR-001 | Inspect imports in `data.py`, `correlation.py`, `explanations.py` | Zero `streamlit` or `plotly` imports | Pending |

## 7.3. Validation Criteria

All core math matches independent reference calculations, the public app loads cleanly at `https://corrheat.yudaworks.com` with default tickers, and every major control/chart includes concise in-app educational explanations.

## 7.4. Performance Evaluation

- Unit tests execute in seconds locally without network calls.
- Dashboard toggles recalculate immediately from cached price data (`ttl=3600`).

## 7.5. Requirements Traceability

| Requirement ID | Design / Component | Implementation Reference | Test ID |
| --- | --- | --- | --- |
| FR-001, FR-012 | Data Loader | `data.py` | TST-001 |
| FR-002, FR-003 | Price Basis & Resampler | `data.py` | TST-002 |
| FR-004, FR-005 | Alignment & Returns | `data.py` | TST-003 |
| FR-006 | Static Correlation | `correlation.py` | TST-004 |
| FR-007 | Rolling Correlation | `correlation.py` | TST-005 |
| FR-008 | Hierarchical Clustering | `correlation.py` | TST-006 |
| FR-009 | Pair Highlights | `correlation.py` | TST-007 |
| FR-010, FR-011, FR-013 | Charts, Education & UI | `charts.py`, `explanations.py`, `app.py` | Inspection |
| NFR-001 | Layer Isolation | `data.py`, `correlation.py`, `explanations.py` | TST-009 |
| NFR-003 | Test Coverage | `tests/` | TST-008 |

---

# 8. Risks, Assumptions & Constraints

## 8.1. Assumptions

- `yfinance` remains publicly accessible without API keys for free-tier usage.
- Streamlit Community Cloud supports Python `>=3.12` and deploys cleanly via `pyproject.toml` (or exported `requirements.txt` if needed).
- Cloudflare custom domain/redirect routes `corrheat.yudaworks.com` cleanly to the deployed Streamlit app.

## 8.2. Constraints

- Strictly \$0 budget (free and open-source stack only).
- 1–2 day target turnaround.
- Individual developer (Agra Yuda).

## 8.3. Dependencies

- Python packages listed in Section 5.1.
- Yahoo Finance availability via `yfinance`.
- GitHub, Streamlit Community Cloud, and Cloudflare accounts.

## 8.4. Risk Assessment

| ID | Risk | Probability | Impact | Mitigation Strategy |
| --- | --- | --- | --- | --- |
| RSK-001 | `yfinance` rate limits or `MultiIndex` schema shifts | Medium | Medium | Cache with `ttl=3600`, normalize columns in `data.py`, mock in tests. |
| RSK-002 | `NaN` / zero-variance pairs crashing `scipy` linkage | Medium | High | Validate variance/finite values and clamp distance `>= 0` before calling `linkage`. |
| RSK-003 | Python 3.14 cloud runtime or wheel mismatch | Low–Medium | Medium | Set `requires-python = ">=3.12"` and verify cloud deployment early. |
| RSK-004 | Rolling Kendall $O(n^2)$ slowness on long histories | Medium | Low–Medium | Show spinner and brief UI note when Kendall + rolling chart is active. |
| RSK-005 | Scope creep exceeding 1–2 day timeline | Medium | Medium | Keep dendrogram, calendar diagnostics, and exports strictly out of v1. |

---

# 9. Results & Evaluation

_To be completed after implementation, testing, and deployment._

---

# 10. Limitations & Future Improvements

## 10.1. Current Limitations

- Depends on Yahoo Finance data availability and historical accuracy via `yfinance`.
- Daily correlations across assets in different time zones (e.g., US vs. IDX) can appear artificially muted due to non-overlapping trading hours; weekly/monthly resampling helps reduce this effect.
- Linear correlation (Pearson) does not capture tail dependence or non-linear relationships (Spearman/Kendall partially mitigate this).

## 10.2. Future Improvements (v2 Backlog)

- Integration into an aggregate quant/portfolio dashboard alongside *Returns Volatility Dashboard*.
- Inline dendrogram option alongside the clustered heatmap.
- Diagnostics panel for misaligned trading calendars and missing return dates.
- Market regime comparisons (calm vs. high-volatility/drawdown periods).
- CSV correlation table export and downloadable chart images.

## 10.3. Potential Extensions

- Partial correlation matrices or Ledoit-Wolf shrinkage estimators for larger asset universes.

---

# 11. References & Supporting Materials

## 11.1. References

1. ISO/IEC/IEEE 29148:2018 — Systems and software engineering — Life cycle processes — Requirements engineering.
2. `yfinance` documentation — https://ranaroussi.github.io/yfinance/
3. SciPy Hierarchical Clustering (`scipy.cluster.hierarchy`) — https://docs.scipy.org/doc/scipy/reference/cluster.hierarchy.html

## 11.2. Supporting Documents

- `docs/PROJECT_CODING_STANDARDS.md`
- `docs/adr/0001-deployment-and-clustering.md`
- `SOFTWARE_DEVELOPMENT_GUIDELINES.md`
- `AGENTS.md`
- `README.md`

## 11.3. Glossary & Abbreviations

| Term | Definition |
| --- | --- |
| Pearson ($r$) | Linear correlation coefficient between two series (`-1` to `+1`). |
| Spearman ($\rho$) | Rank-based monotonic correlation coefficient. |
| Kendall ($\tau$) | Rank concordance/discordance correlation coefficient. |
| Correlation Distance | Metric $d = \sqrt{2(1 - \rho)}$ used to cluster co-moving stocks. |
| Average Linkage | Hierarchical clustering method measuring distance as the mean distance between cluster pairs. |
| OHLCV | Open, High, Low, Close, Volume market price data. |

---

# 12. Document Revision History

| Version | Date | Author | Description of Changes |
| --- | --- | --- | --- |
| 1.0.0 | 2026-12-26 | Agra Yuda | Initial draft generated from approved Project Definition Summary. |

---

**END OF DOCUMENT**
