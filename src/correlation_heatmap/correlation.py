"""Static/rolling correlation, pair highlights, and hierarchical clustering.

This module contains pure quantitative calculations with zero UI, plotting,
or network dependencies. It consumes the standardized ``Date x ticker``
returns DataFrame produced by ``correlation_heatmap.data``.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal, cast

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import leaves_list, linkage
from scipy.spatial.distance import squareform

CorrelationMethod = Literal["pearson", "spearman", "kendall"]

_VALID_METHODS: tuple[str, ...] = ("pearson", "spearman", "kendall")
DEFAULT_ROLLING_WINDOWS: dict[str, int] = {"D": 63, "W": 12, "M": 12}
MIN_CLUSTER_TICKERS = 3


@dataclass(frozen=True)
class CorrelationPair:
    """Represents a unique off-diagonal correlation between two assets."""

    asset_a: str
    asset_b: str
    correlation: float


def _validate_method(method: str) -> None:
    if method not in _VALID_METHODS:
        raise ValueError(
            f"Invalid correlation method {method!r}. Choose from {_VALID_METHODS}."
        )


def _validate_square_matrix(corr_matrix: pd.DataFrame) -> None:
    if corr_matrix.empty:
        raise ValueError("Correlation matrix cannot be empty.")
    n_rows, n_cols = corr_matrix.shape
    if n_rows != n_cols:
        raise ValueError(
            f"Correlation matrix must be square (got shape {n_rows}x{n_cols})."
        )
    if list(corr_matrix.index) != list(corr_matrix.columns):
        raise ValueError("Correlation matrix index and columns must match in order.")


def compute_correlation_matrix(
    returns: pd.DataFrame,
    method: CorrelationMethod = "pearson",
) -> pd.DataFrame:
    """Compute a static pairwise correlation matrix from asset returns.

    Args:
        returns: Returns DataFrame indexed by ``Date``, one column per ticker.
        method: Correlation coefficient (``"pearson"``, ``"spearman"``, or
            ``"kendall"``).

    Returns:
        Square symmetric correlation matrix DataFrame.

    Raises:
        ValueError: If ``method`` is invalid or ``returns`` has fewer than 2
            rows or 2 ticker columns.
    """
    _validate_method(method)
    if returns.empty or len(returns) < 2:
        raise ValueError("At least 2 return observations are required.")
    if returns.shape[1] < 2:
        raise ValueError("At least 2 ticker columns are required for correlation.")

    corr = returns.corr(method=method)
    corr.index.name = None
    corr.columns.name = None
    return corr.copy()


def compute_distance_matrix(corr_matrix: pd.DataFrame) -> pd.DataFrame:
    """Convert a correlation matrix into a correlation distance matrix.

    Uses the standard metric ``d_ij = sqrt(max(0, 2 * (1 - rho_ij)))`` so
    positively co-moving assets sit close together while opposite movers sit
    far apart. Clamping guards against floating-point overshoot beyond ``1.0``.

    Args:
        corr_matrix: Square finite correlation matrix.

    Returns:
        Symmetric non-negative distance matrix with an exact ``0.0`` diagonal.

    Raises:
        ValueError: If ``corr_matrix`` is invalid or contains ``NaN``/``inf``
            values (for example, from constant-price series).
    """
    _validate_square_matrix(corr_matrix)
    values = corr_matrix.to_numpy(dtype=float)
    if not np.isfinite(values).all():
        raise ValueError(
            "Correlation matrix contains NaN or infinite values (check for "
            "constant-price series or insufficient overlapping observations)."
        )

    squared_dist = np.clip(2.0 * (1.0 - values), 0.0, 4.0)
    dist = np.sqrt(squared_dist)
    # Enforce exact symmetry and zero diagonal for scipy.squareform checks.
    dist = 0.5 * (dist + dist.T)
    np.fill_diagonal(dist, 0.0)

    return pd.DataFrame(dist, index=corr_matrix.index, columns=corr_matrix.columns)


def cluster_correlation_matrix(
    corr_matrix: pd.DataFrame,
) -> tuple[pd.DataFrame, list[str]]:
    """Reorder a correlation matrix via hierarchical clustering (average linkage).

    Args:
        corr_matrix: Square correlation matrix with at least 3 tickers.

    Returns:
        Tuple of ``(reordered_corr_matrix, ordered_tickers)``.

    Raises:
        ValueError: If fewer than 3 tickers exist or the matrix contains
            non-finite values.
    """
    _validate_square_matrix(corr_matrix)
    if corr_matrix.shape[0] < MIN_CLUSTER_TICKERS:
        raise ValueError(
            f"Hierarchical clustering requires at least {MIN_CLUSTER_TICKERS} "
            f"tickers (got {corr_matrix.shape[0]})."
        )

    dist_df = compute_distance_matrix(corr_matrix)
    condensed = squareform(dist_df.to_numpy(dtype=float), checks=True)
    link = linkage(condensed, method="average")
    order = leaves_list(link).tolist()

    ordered_tickers = [str(corr_matrix.columns[i]) for i in order]
    reordered = corr_matrix.iloc[order, order].copy()
    return reordered, ordered_tickers


def get_strongest_pairs(
    corr_matrix: pd.DataFrame,
    top_n: int = 3,
) -> tuple[list[CorrelationPair], list[CorrelationPair]]:
    """Extract the strongest positive and negative unique off-diagonal pairs.

    When fewer than ``2 * top_n`` unique pairs exist, results are capped so
    the same pair does not appear in both lists.

    Args:
        corr_matrix: Square correlation matrix with at least 2 tickers.
        top_n: Maximum number of pairs to return in each list.

    Returns:
        Tuple ``(most_positive, most_negative)`` of ``CorrelationPair`` lists.

    Raises:
        ValueError: If ``top_n < 1`` or ``corr_matrix`` is invalid.
    """
    if top_n < 1:
        raise ValueError(f"top_n must be at least 1 (got {top_n}).")
    _validate_square_matrix(corr_matrix)
    if corr_matrix.shape[0] < 2:
        raise ValueError("At least 2 tickers are required to rank pairs.")

    tickers = [str(col) for col in corr_matrix.columns]
    values = corr_matrix.to_numpy(dtype=float)

    pairs: list[CorrelationPair] = []
    n = len(tickers)
    for i in range(n):
        for j in range(i + 1, n):
            val = float(values[i, j])
            if np.isfinite(val):
                pairs.append(
                    CorrelationPair(
                        asset_a=tickers[i],
                        asset_b=tickers[j],
                        correlation=val,
                    )
                )

    sorted_desc = sorted(pairs, key=lambda p: p.correlation, reverse=True)
    total = len(sorted_desc)
    pos_count = min(top_n, (total + 1) // 2)
    neg_count = min(top_n, total - pos_count)

    most_positive = sorted_desc[:pos_count]
    most_negative = (
        list(reversed(sorted_desc[total - neg_count :])) if neg_count else []
    )
    return most_positive, most_negative


def compute_rolling_correlation(
    returns: pd.DataFrame,
    pairs: Sequence[tuple[str, str]],
    window: int = 63,
    method: CorrelationMethod = "pearson",
) -> pd.DataFrame:
    """Compute rolling pairwise correlations for one or more ticker pairs.

    Uses vectorized ``pandas.Series.rolling().corr()`` for Pearson and exact
    per-window rank correlation for Spearman and Kendall so rolling values
    match ``DataFrame.corr(method=method)`` directly.

    Args:
        returns: Returns DataFrame indexed by ``Date``, one column per ticker.
        pairs: Sequence of ``(ticker_a, ticker_b)`` tuples to evaluate.
        window: Number of observations per rolling window (``>= 2``).
        method: Correlation coefficient (``"pearson"``, ``"spearman"``, or
            ``"kendall"``).

    Returns:
        DataFrame indexed by ``Date`` with one column per pair formatted as
        ``"TICKER_A vs TICKER_B"``.

    Raises:
        ValueError: If inputs are invalid, tickers are missing, or ``window``
            is out of bounds.
    """
    _validate_method(method)
    if returns.empty:
        raise ValueError("Cannot compute rolling correlation on empty returns.")
    if not pairs:
        raise ValueError("Please select at least one stock pair.")
    if window < 2:
        raise ValueError(f"Rolling window must be at least 2 (got {window}).")
    if window > len(returns):
        raise ValueError(
            f"Rolling window ({window}) exceeds available observations "
            f"({len(returns)})."
        )

    result_cols: dict[str, pd.Series] = {}
    for asset_a, asset_b in pairs:
        if asset_a not in returns.columns or asset_b not in returns.columns:
            raise ValueError(f"Pair ({asset_a}, {asset_b}) contains an unknown ticker.")
        label = f"{asset_a} vs {asset_b}"
        if label in result_cols:
            continue

        series_a = returns[asset_a]
        series_b = returns[asset_b]
        if method == "pearson":
            rolling = series_a.rolling(window=window).corr(series_b)
        else:
            values: list[float] = [float("nan")] * len(returns)
            for end_idx in range(window, len(returns) + 1):
                slice_a = series_a.iloc[end_idx - window : end_idx]
                slice_b = series_b.iloc[end_idx - window : end_idx]
                values[end_idx - 1] = float(slice_a.corr(slice_b, method=method))
            rolling = pd.Series(values, index=returns.index, name=label)

        result_cols[label] = cast(pd.Series, rolling)

    rolling_df = pd.DataFrame(result_cols, index=returns.index)
    rolling_df.index.name = "Date"
    return rolling_df.dropna(how="all")
