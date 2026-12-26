"""In-app educational copy, tooltips, and interpretation notes.

Keeping educational content in a dedicated pure-Python module ensures the
Streamlit UI (``app.py``) stays concise and every control/chart carries clear,
consistent explanations without UI or plotting dependencies.
"""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class ExplanationSection:
    """Structured educational block displayed inside an expandable UI panel."""

    title: str
    summary: str
    bullets: tuple[str, ...]
    watch_out: str


SIDEBAR_TOOLTIPS: dict[str, str] = {
    "tickers": (
        "Enter 2 to 20 stock ticker symbols separated by commas "
        "(e.g., AAPL, MSFT, GOOGL, JPM, XOM). Non-US tickers use Yahoo "
        "Finance suffixes such as .JK for IDX."
    ),
    "date_range": (
        "Historical period used for all calculations. Longer ranges smooth "
        "out short-term noise but can blend different market regimes."
    ),
    "price_basis": (
        "'Adj Close' adjusts historical prices for dividends and stock splits, "
        "making return comparisons cleaner. 'Close' uses raw unadjusted prices."
    ),
    "frequency": (
        "Daily captures fine-grained co-movement but can be distorted across "
        "markets in different time zones. Weekly or monthly helps reduce that "
        "non-overlapping trading-hours effect."
    ),
    "missing_data": (
        "'drop' keeps only dates where every selected stock traded (cleanest "
        "co-movement). 'ffill' keeps all dates and carries the last price "
        "forward, which introduces 0% returns on market holidays."
    ),
    "return_type": (
        "'simple' returns are standard percentage changes (P_t / P_{t-1} - 1). "
        "'log' returns ln(P_t / P_{t-1}) are time-additive and closely match "
        "simple returns for small daily moves."
    ),
    "correlation_method": (
        "Pearson measures linear co-movement. Spearman and Kendall measure "
        "rank-based monotonic relationships and are less sensitive to extreme "
        "outlier days."
    ),
    "rolling_window": (
        "Number of observations in each moving window (e.g., 63 daily rows "
        "≈ 1 trading quarter). Shorter windows react faster to regime shifts "
        "but are noisier."
    ),
    "rolling_pairs": (
        "Choose one or more ticker pairs to plot how their correlation evolves "
        "over time rather than assuming a single static number."
    ),
}

METHOD_EXPLANATIONS: dict[str, ExplanationSection] = {
    "pearson": ExplanationSection(
        title="Pearson Correlation (Linear)",
        summary=(
            "Measures the strength and direction of a straight-line "
            "relationship between two stocks' returns."
        ),
        bullets=(
            "+1.0: moves together in exact linear proportion.",
            "0.0: no linear relationship.",
            "-1.0: moves in exact opposite linear direction.",
        ),
        watch_out=(
            "Single extreme crash or earnings-gap days can pull Pearson "
            "sharply higher or lower even if typical days behave differently."
        ),
    ),
    "spearman": ExplanationSection(
        title="Spearman Rank Correlation (Monotonic)",
        summary=(
            "Ranks each stock's returns from lowest to highest first, then "
            "runs Pearson correlation on the ranks."
        ),
        bullets=(
            "Captures consistent 'when A goes up, B tends to go up' behavior "
            "even when the relationship is curved rather than linear.",
            "Much less distorted by one-off outlier spikes than Pearson.",
        ),
        watch_out=(
            "Because it ignores return magnitude, a massive crash and a mild "
            "drop simply differ by rank order."
        ),
    ),
    "kendall": ExplanationSection(
        title="Kendall's Tau (Concordance)",
        summary=(
            "Compares every pair of trading days to check how often both "
            "stocks move in the same relative order (concordant) vs. opposite "
            "(discordant)."
        ),
        bullets=(
            "Robust against outliers and behaves well on smaller sample sizes.",
            "Often produces slightly smaller magnitudes than Pearson or Spearman "
            "for the same relationship.",
        ),
        watch_out=(
            "Computation grows quadratically with window length (O(n²)), so "
            "rolling Kendall charts take noticeably longer than Pearson."
        ),
    ),
}

PANEL_EXPLANATIONS: dict[str, ExplanationSection] = {
    "static_heatmap": ExplanationSection(
        title="How to Read the Static Correlation Heatmap",
        summary=(
            "Every cell compares two stocks over the full selected date range "
            "on a scale from -1 to +1. The diagonal is always +1.00 because "
            "every stock moves identically with itself."
        ),
        bullets=(
            "Blue / positive values: stocks tend to rise and fall together—"
            "holding many highly positive pairs adds less diversification.",
            "Near 0 / neutral values: returns move mostly independently.",
            "Red / negative values: stocks tend to offset each other over the "
            "selected period.",
        ),
        watch_out=(
            "A single full-period average can hide sharp shifts during market "
            "sell-offs. Check the Rolling Correlation chart below for stability."
        ),
    ),
    "clustered_heatmap": ExplanationSection(
        title="How Hierarchical Clustering Reorders the Matrix",
        summary=(
            "Converts correlations into a distance metric "
            "d = √(max(0, 2·(1 − ρ))) and groups the most closely co-moving "
            "stocks next to each other using average linkage."
        ),
        bullets=(
            "Assets with ρ = +1 have distance 0 (placed right beside each "
            "other); ρ = 0 has distance √2 ≈ 1.41; ρ = −1 has distance 2.0.",
            "Look for bright square blocks along the diagonal—those are "
            "sectors or themes effectively acting like one combined bet.",
        ),
        watch_out=(
            "Requires at least 3 tickers. Clustering reflects only historical "
            "co-movement over your chosen window and parameters."
        ),
    ),
    "strongest_pairs": ExplanationSection(
        title="Why Highlight the Strongest Pairs?",
        summary=(
            "Scanning large matrices visually makes it easy to miss key "
            "relationships. This table pulls out the highest and lowest unique "
            "off-diagonal pairs (ignoring self-correlations and mirrors)."
        ),
        bullets=(
            "Most positive pairs flag potential overlap or redundant exposure.",
            "Most negative (or lowest) pairs flag potential diversifiers during "
            "normal conditions.",
        ),
        watch_out=(
            "On small baskets (fewer than 6 unique pairs), counts are capped "
            "so no pair appears in both lists."
        ),
    ),
    "rolling_correlation": ExplanationSection(
        title="How to Read Rolling Correlation Over Time",
        summary=(
            "Correlations are rarely constant. This chart slides a fixed-size "
            "window across history to reveal whether two stocks stay linked or "
            "drift apart."
        ),
        bullets=(
            "Spikes toward +1 often happen during broad market panics—"
            "exactly when diversification is tested most.",
            "Lines hovering near 0 with wide swings suggest an unstable "
            "relationship that should not be relied on as a permanent hedge.",
        ),
        watch_out=(
            "Rolling values inherit whatever return type, frequency, and "
            "correlation method you selected in the sidebar."
        ),
    ),
    "data_assumptions": ExplanationSection(
        title="Data & Return Assumptions",
        summary=(
            "Small preprocessing choices can noticeably shift correlations, "
            "especially when comparing stocks across different exchanges."
        ),
        bullets=(
            "Adj Close accounts for splits and dividends; Close does not.",
            "drop aligns strictly on common trading days; ffill preserves more "
            "rows but introduces flat 0% holiday returns that can dampen "
            "short-term correlation.",
            "Standardized output shape: Date index with one column per ticker.",
        ),
        watch_out=(
            "Daily US vs. Asian/European stock correlations can look "
            "artificially muted because their trading hours barely overlap. "
            "Switch Frequency to Weekly or Monthly to compare more cleanly."
        ),
    ),
    "limitations": ExplanationSection(
        title="Limitations & Important Notes",
        summary=(
            "This dashboard is strictly an educational and exploratory tool, "
            "not investment advice or a trade signal generator."
        ),
        bullets=(
            "Correlation does not imply causation—two stocks can move together "
            "solely because of a shared macro driver.",
            "Historical correlations can break down rapidly during new shocks.",
            "Standard correlations do not fully isolate tail risk during "
            "extreme crashes.",
        ),
        watch_out=(
            "Data accuracy and availability depend on Yahoo Finance via yfinance."
        ),
    ),
}


def interpret_correlation(value: float) -> str:
    """Return a concise plain-English strength label for a correlation value.

    Args:
        value: Correlation coefficient expected in ``[-1.0, 1.0]``.

    Returns:
        Human-readable label describing magnitude and direction.

    Raises:
        ValueError: If ``value`` is ``NaN`` or infinite.
    """
    if not math.isfinite(value):
        raise ValueError(f"Correlation value must be finite (got {value!r}).")

    magnitude = abs(value)
    if magnitude < 0.15:
        return "Weak / near zero"

    if magnitude >= 0.70:
        strength = "Strong"
    elif magnitude >= 0.40:
        strength = "Moderate"
    else:
        strength = "Weak"

    direction = "positive" if value > 0 else "negative"
    return f"{strength} {direction}"
