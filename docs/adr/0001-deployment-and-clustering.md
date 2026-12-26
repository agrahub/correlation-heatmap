# ADR-0001: Deployment Platform and Hierarchical Clustering Specification

- **Status:** Accepted
- **Date:** 2026-12-26

* **Deciders:** Agra Yuda (`agrahub`)

## Context

Two technical choices materially affect reliability, usability, and turnaround within the 1–2 day, \$0-budget scope:

1. **Public hosting for a Streamlit app with a custom domain (`corrheat.yudaworks.com`).** Cloudflare Pages excels at static assets and does not natively run long-lived Streamlit Python servers, while the app depends on `pandas`, `numpy`, `scipy`, `plotly`, and live `yfinance` HTTP calls.

2. **Distance metric and linkage method for the clustered correlation heatmap.** Hierarchical clustering requires converting a correlation matrix into a non-negative distance matrix and selecting a linkage rule.

## Decisions

1. **Hosting:** Deploy the Streamlit app on **Streamlit Community Cloud** (free tier) and route `https://corrheat.yudaworks.com` through **Cloudflare** custom domain / single redirect. Set `requires-python = ">=3.12"` so cloud binary wheels remain reliable while developing locally on Python 3.14.

2. **Clustering:** Convert Pearson/Spearman/Kendall correlation $\rho_{ij}$ to distance via:

   $$
   d_{ij} = \sqrt{\max(0,\ 2(1 - \rho_{ij}))}
   $$

   Use **`average` linkage** via `scipy.cluster.hierarchy.linkage` and display a **reordered heatmap only** for v1 (no inline dendrogram).

## Rationale

- Streamlit Community Cloud natively supports persistent Python runtimes and live `yfinance` requests without browser CORS or Pyodide/Wasm compatibility hurdles.

- $d = \sqrt{2(1 - \rho)}$ is a standard quantitative finance metric that groups positively co-moving stocks together (whereas $1 - \vert{}\rho\vert{}$ groups opposite-moving hedges as "close"), and `average` linkage provides stable, intuitive clusters without extreme chaining (`single`).

- Clamping `2(1 - rho)` at `>= 0` avoids floating-point `NaN`s when $\rho_{ij}$ slightly exceeds `1.0`.

## Alternatives Considered

- **`stlite` (Pyodide/WebAssembly) on Cloudflare Pages:** Rejected for v1 due to browser CORS constraints with `yfinance` and potential `scipy` wheel size/compatibility risk.

- **Absolute correlation distance (**$1 - \vert{}\rho\vert{}$**) / `ward` linkage / inline dendrogram:** Deferred or rejected for v1 to keep visual interpretation straightforward and stay within the 1–2 day timeline.

## Consequences

- Deployment relies on Streamlit Community Cloud availability and sleep/wake behavior on the free tier.

- `pyproject.toml` may need an exported `requirements.txt` if Streamlit Community Cloud requires it during initial deploy.

- Dendrogram visualization remains a clean candidate for v2 if deeper visual cluster inspection is wanted.
