# Correlation Heatmap — Methodology & Mathematical Reference

> **Purpose:** Document the exact data preprocessing pipeline, formulas, clustering metric, numerical safeguards, and interpretive limitations implemented in `correlation-heatmap`.

---

## 1. Data Preprocessing & Standardized Returns Contract

All historical price data is retrieved from Yahoo Finance via `yfinance` (`auto_adjust=False`) inside `src/correlation_heatmap/data.py`.

1. **Price Basis:**
   - **`Adj Close` (default):** Adjusts historical prices for splits and dividends so return series reflect total price appreciation rather than artificial ex-dividend or split drops.
   - **`Close`:** Uses raw closing prices (unadjusted).
2. **Resampling Frequency:**
   - **`D` (Daily, default):** Original trading-day observations.
   - **`W` (Weekly):** Last observation of each week ending Friday (`W-FRI`).
   - **`M` (Monthly):** Last observation of each calendar month (`ME`).
3. **Missing Data & Date Alignment:**
   - **`drop` (default):** Keeps only dates where every selected ticker has a valid price (strict intersection). Produces the cleanest co-movement sample without synthetic zeros.
   - **`ffill`:** Carries each ticker's previous valid price forward before dropping remaining leading `NaN` rows. Preserves more dates across staggered market holidays, at the cost of introducing flat `0%` returns on closed days.
4. **Standardized Output Format:**
   Every downstream module consumes a `pandas.DataFrame` with a sorted, timezone-naive `DatetimeIndex` named `Date` and one numeric column per ticker symbol.

---

## 2. Period Returns

Given aligned prices $P_t$ for each asset:

- **Simple Returns (default):**
  $$r_t = \frac{P_t}{P_{t-1}} - 1$$
  Intuitive percentage change between consecutive periods.

- **Log Returns:**
  $$r_t = \ln\left(\frac{P_t}{P_{t-1}}\right)$$
  Requires strictly positive prices ($P_t > 0$). Time-additive across periods and very close to simple returns for small daily moves.

The initial observation (which has no $P_{t-1}$) is dropped after calculation.

---

## 3. Static Correlation Coefficients

All three coefficients lie in $[-1, +1]$:
- **$+1$:** Moves strictly together.
- **$0$:** No relationship captured by the metric.
- **$-1$:** Moves strictly in opposite directions.

### 3.1 Pearson Correlation ($r$) — Default
Measures **linear** co-movement between return series $X$ and $Y$:

$$r_{XY} = \frac{\sum_{t=1}^{n} (x_t - \bar{x})(y_t - \bar{y})}{\sqrt{\sum_{t=1}^{n} (x_t - \bar{x})^2} \sqrt{\sum_{t=1}^{n} (y_t - \bar{y})^2}}$$

- **Strength:** Standard benchmark in finance; fast and vectorized.
- **Watch out:** Sensitive to extreme outlier days (e.g., earnings gaps or flash crashes).

### 3.2 Spearman Rank Correlation ($\rho$)
Computes Pearson correlation on the **ranks** of $X$ and $Y$ rather than raw return magnitudes.

- **Strength:** Captures consistent monotonic relationships even when non-linear; robust to extreme spikes.
- **Watch out:** Discards return magnitude, treating a small drop and a severe crash purely by rank order.

### 3.3 Kendall's Tau ($\tau$)
Measures the balance of **concordant** vs. **discordant** pairs of trading days $(t_1, t_2)$:

$$\tau = \frac{C - D}{C + D}$$

(Adjusted for ties by `pandas.DataFrame.corr(method="kendall")` / `scipy.stats.kendalltau`.)

- **Strength:** Robust to outliers and stable on smaller samples.
- **Watch out:** Computational complexity is $O(n^2)$ per window, making rolling Kendall noticeably slower than Pearson on long histories.

---

## 4. Rolling Pairwise Correlation

To inspect whether relationships remain stable over time, correlations are computed over a sliding window of $W$ observations (defaults: **`63` daily**, **`12` weekly**, **`12` monthly**):

- **Pearson:** Uses vectorized `pandas.Series.rolling(window=W).corr(other)`.
- **Spearman & Kendall:** Evaluated directly on each trailing slice of length $W$ using `slice_a.corr(slice_b, method=method)` so rolling values match static `DataFrame.corr(method=method)` exactly (within floating-point tolerance `1e-9`).

Correlations often spike toward $+1$ during broad market sell-offs—precisely when portfolio diversification is tested most.

---

## 5. Hierarchical Clustering

When **`>= 3` tickers** are present, the correlation matrix is reordered so strongly co-moving assets sit adjacent along the diagonal (`src/correlation_heatmap/correlation.py`).

1. **Correlation-to-Distance Transform:**
   $$d_{ij} = \sqrt{\max\!\left(0,\ 2(1 - \rho_{ij})\right)}$$
   - $\rho_{ij} = +1 \implies d_{ij} = 0$ (identical movement, placed side by side).
   - $\rho_{ij} = 0 \implies d_{ij} = \sqrt{2} \approx 1.414$.
   - $\rho_{ij} = -1 \implies d_{ij} = 2.0$ (exact opposites, placed furthest apart).
2. **Numerical Safeguards:**
   - Rejects matrices with `NaN` or infinite entries (e.g., constant-price series).
   - Clamps $2(1 - \rho_{ij})$ to $[0, 4]$ before taking `sqrt` to prevent floating-point `NaN`s when $\rho_{ij} > 1.0$.
   - Enforces exact symmetry $D = \frac{1}{2}(D + D^T)$ and zero diagonal prior to `scipy.spatial.distance.squareform(..., checks=True)`.
3. **Linkage & Ordering:**
   - Applies **`average` linkage** via `scipy.cluster.hierarchy.linkage(condensed, method="average")`.
   - Extracts leaf ordering via `scipy.cluster.hierarchy.leaves_list(link)` and permutes both rows and columns of the correlation matrix.

---

## 6. Strongest Unique Pairs Ranking

Self-correlations (diagonal `1.0`) and mirror duplicates `(B, A)` are excluded by iterating strictly over the upper triangle ($i < j$).

- Pairs are sorted descending by correlation value.
- Up to **`top_n = 3`** most positive and **`top_n = 3`** most negative pairs are returned.
- When fewer than $2 \times \text{top\_n}$ unique pairs exist (e.g., 3 tickers produce only 3 unique pairs), counts are capped so no pair appears in both lists.

Plain-English interpretation thresholds used in `src/correlation_heatmap/explanations.py`:

| $|\rho|$ Range | Label |
| --- | --- |
| `< 0.15` | Weak / near zero |
| `0.15 – 0.39` | Weak positive / negative |
| `0.40 – 0.69` | Moderate positive / negative |
| `>= 0.70` | Strong positive / negative |

---

## 7. Known Limitations

- **Cross-Market Time Zones:** Daily correlations across exchanges with non-overlapping trading hours (e.g., US equities vs. IDX `.JK` tickers) can look artificially muted. Switching to **Weekly** or **Monthly** frequency helps mitigate this effect.
- **Historical & Non-Causal:** Correlations summarize past co-movement only, can shift abruptly during market shocks, and do not imply causation.
- **Data Source:** Accuracy and availability depend on Yahoo Finance via `yfinance`.
- **Not Financial Advice:** Strictly for quantitative learning, exploration, and portfolio visualization.

---

## 8. References

- `pandas` DataFrame correlation: https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.corr.html
- `scipy.cluster.hierarchy`: https://docs.scipy.org/doc/scipy/reference/cluster.hierarchy.html
- `yfinance`: https://ranaroussi.github.io/yfinance/
