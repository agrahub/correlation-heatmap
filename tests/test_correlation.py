"""Unit tests for correlation_heatmap.correlation."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from correlation_heatmap.correlation import (
    CorrelationPair,
    cluster_correlation_matrix,
    compute_correlation_matrix,
    compute_distance_matrix,
    compute_rolling_correlation,
    get_strongest_pairs,
)
from correlation_heatmap.data import compute_returns


def test_compute_correlation_matrix_all_methods_match_pandas(
    sample_prices: pd.DataFrame,
) -> None:
    returns = compute_returns(sample_prices, return_type="simple")
    for method in ("pearson", "spearman", "kendall"):
        actual = compute_correlation_matrix(returns, method=method)
        expected = returns.corr(method=method)
        assert list(actual.columns) == list(returns.columns)
        assert list(actual.index) == list(returns.columns)
        np.testing.assert_allclose(actual.to_numpy(), expected.to_numpy(), atol=1e-9)
        np.testing.assert_allclose(np.diag(actual.to_numpy()), 1.0, atol=1e-9)


def test_compute_correlation_matrix_rejects_invalid_inputs(
    sample_prices: pd.DataFrame,
) -> None:
    returns = compute_returns(sample_prices)
    with pytest.raises(ValueError, match="Invalid correlation method"):
        compute_correlation_matrix(returns, method="cosine")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="At least 2 return"):
        compute_correlation_matrix(returns.iloc[:1])
    with pytest.raises(ValueError, match="At least 2 ticker"):
        compute_correlation_matrix(pd.DataFrame(returns[["AAA"]]))


def test_compute_distance_matrix_formula_and_edge_clamping() -> None:
    corr = pd.DataFrame(
        [[1.0000000001, 0.0, -1.0], [0.0, 1.0, 0.5], [-1.0, 0.5, 1.0]],
        index=["A", "B", "C"],
        columns=["A", "B", "C"],
    )
    dist = compute_distance_matrix(corr)
    assert dist.loc["A", "A"] == 0.0
    assert dist.loc["A", "B"] == pytest.approx(np.sqrt(2.0), abs=1e-9)
    assert dist.loc["A", "C"] == pytest.approx(2.0, abs=1e-9)
    assert dist.loc["B", "C"] == pytest.approx(1.0, abs=1e-9)
    np.testing.assert_allclose(dist.to_numpy(), dist.to_numpy().T, atol=1e-9)


def test_compute_distance_matrix_rejects_non_finite() -> None:
    corr = pd.DataFrame(
        [[1.0, np.nan], [np.nan, 1.0]],
        index=["A", "B"],
        columns=["A", "B"],
    )
    with pytest.raises(ValueError, match="NaN or infinite"):
        compute_distance_matrix(corr)


def test_cluster_correlation_matrix_groups_similar_assets(
    sample_prices: pd.DataFrame,
) -> None:
    returns = compute_returns(sample_prices)
    corr = compute_correlation_matrix(returns)
    clustered, order = cluster_correlation_matrix(corr)

    assert len(order) == 4
    assert set(order) == set(corr.columns)
    assert list(clustered.columns) == order
    assert list(clustered.index) == order
    # AAA and BBB move identically in fixture, so they must be adjacent.
    assert abs(order.index("AAA") - order.index("BBB")) == 1


def test_cluster_correlation_matrix_requires_three_tickers() -> None:
    corr_2 = pd.DataFrame(
        [[1.0, 0.5], [0.5, 1.0]],
        index=["A", "B"],
        columns=["A", "B"],
    )
    with pytest.raises(ValueError, match="at least 3"):
        cluster_correlation_matrix(corr_2)


def test_get_strongest_pairs_handles_normal_and_small_matrices(
    sample_prices: pd.DataFrame,
) -> None:
    returns = compute_returns(sample_prices)
    corr = compute_correlation_matrix(returns)
    # 4 tickers -> 6 unique pairs -> exact 3 positive + 3 negative slots
    pos, neg = get_strongest_pairs(corr, top_n=3)
    assert len(pos) == 3
    assert len(neg) == 3
    assert isinstance(pos[0], CorrelationPair)
    assert pos[0].correlation == pytest.approx(1.0, abs=1e-9)
    assert {pos[0].asset_a, pos[0].asset_b} == {"AAA", "BBB"}
    assert neg[0].correlation < 0.0

    # Ensure no overlap on 3 tickers (only 3 unique pairs)
    corr_3 = corr.iloc[:3, :3]
    pos_3, neg_3 = get_strongest_pairs(corr_3, top_n=3)
    assert len(pos_3) == 2
    assert len(neg_3) == 1
    seen = {(p.asset_a, p.asset_b) for p in pos_3}
    assert (neg_3[0].asset_a, neg_3[0].asset_b) not in seen


def test_get_strongest_pairs_validates_top_n() -> None:
    corr = pd.DataFrame([[1.0, 0.2], [0.2, 1.0]], index=["A", "B"], columns=["A", "B"])
    with pytest.raises(ValueError, match="at least 1"):
        get_strongest_pairs(corr, top_n=0)


def test_compute_rolling_correlation_matches_reference(
    sample_prices: pd.DataFrame,
) -> None:
    returns = compute_returns(sample_prices)
    pairs = [("AAA", "BBB"), ("AAA", "CCC")]
    window = 5

    for method in ("pearson", "spearman", "kendall"):
        actual = compute_rolling_correlation(
            returns, pairs=pairs, window=window, method=method
        )
        assert list(actual.columns) == ["AAA vs BBB", "AAA vs CCC"]
        assert actual.index.name == "Date"
        assert len(actual) == len(returns) - window + 1

        # Verify last window matches static DataFrame.corr exactly.
        tail = returns.iloc[-window:]
        expected_last_ab = tail["AAA"].corr(tail["BBB"], method=method)
        expected_last_ac = tail["AAA"].corr(tail["CCC"], method=method)
        assert actual.iloc[-1]["AAA vs BBB"] == pytest.approx(
            expected_last_ab, abs=1e-9
        )
        assert actual.iloc[-1]["AAA vs CCC"] == pytest.approx(
            expected_last_ac, abs=1e-9
        )


def test_compute_rolling_correlation_validates_inputs(
    sample_prices: pd.DataFrame,
) -> None:
    returns = compute_returns(sample_prices)
    with pytest.raises(ValueError, match="at least one stock pair"):
        compute_rolling_correlation(returns, pairs=[], window=5)
    with pytest.raises(ValueError, match="at least 2"):
        compute_rolling_correlation(returns, pairs=[("AAA", "BBB")], window=1)
    with pytest.raises(ValueError, match="exceeds available"):
        compute_rolling_correlation(returns, pairs=[("AAA", "BBB")], window=100)
    with pytest.raises(ValueError, match="unknown ticker"):
        compute_rolling_correlation(returns, pairs=[("AAA", "ZZZ")], window=5)
