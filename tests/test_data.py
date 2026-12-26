"""Unit tests for correlation_heatmap.data."""

from __future__ import annotations

from datetime import date
from unittest.mock import patch

import numpy as np
import pandas as pd
import pytest

from correlation_heatmap.data import (
    align_prices,
    compute_returns,
    extract_price_matrix,
    fetch_price_history,
    normalize_tickers,
    resample_prices,
)


def test_normalize_tickers_trims_uppercases_and_deduplicates() -> None:
    result = normalize_tickers([" aapl ", "MSFT", "aapl", "", "googl"])
    assert result == ["AAPL", "MSFT", "GOOGL"]


def test_normalize_tickers_rejects_fewer_than_two() -> None:
    with pytest.raises(ValueError, match="at least 2"):
        normalize_tickers(["AAPL", " aapl "])


def test_normalize_tickers_rejects_more_than_twenty() -> None:
    tickers = [f"T{i}" for i in range(21)]
    with pytest.raises(ValueError, match="at most 20"):
        normalize_tickers(tickers)


def test_extract_price_matrix_handles_field_first_multiindex(
    mock_yfinance_multiindex: pd.DataFrame,
) -> None:
    result = extract_price_matrix(
        mock_yfinance_multiindex,
        tickers=["MSFT", "AAPL"],
        price_basis="Adj Close",
    )
    assert list(result.columns) == ["MSFT", "AAPL"]
    assert result.index.name == "Date"
    assert result.iloc[0]["AAPL"] == pytest.approx(150.0)
    assert result.iloc[0]["MSFT"] == pytest.approx(300.0)


def test_extract_price_matrix_handles_ticker_first_multiindex(
    mock_yfinance_multiindex: pd.DataFrame,
) -> None:
    swapped = mock_yfinance_multiindex.swaplevel(axis=1)
    result = extract_price_matrix(
        swapped,
        tickers=["AAPL", "MSFT"],
        price_basis="Close",
    )
    assert list(result.columns) == ["AAPL", "MSFT"]
    assert result.iloc[0]["AAPL"] == pytest.approx(151.0)
    assert result.iloc[0]["MSFT"] == pytest.approx(302.0)


def test_extract_price_matrix_handles_single_level_columns() -> None:
    dates = pd.bdate_range("2025-01-02", periods=3)
    raw = pd.DataFrame({"Adj Close": [10.0, 11.0, 12.0]}, index=dates)
    result = extract_price_matrix(raw, tickers=["AAPL"], price_basis="Adj Close")
    assert list(result.columns) == ["AAPL"]
    assert len(result) == 3


def test_extract_price_matrix_raises_on_invalid_basis_or_empty(
    mock_yfinance_multiindex: pd.DataFrame,
) -> None:
    with pytest.raises(ValueError, match="Invalid price_basis"):
        extract_price_matrix(
            mock_yfinance_multiindex,
            tickers=["AAPL", "MSFT"],
            price_basis="Open",  # type: ignore[arg-type]
        )
    with pytest.raises(ValueError, match="No price data"):
        extract_price_matrix(pd.DataFrame(), tickers=["AAPL", "MSFT"])


def test_extract_price_matrix_raises_on_missing_or_all_nan_ticker(
    mock_yfinance_multiindex: pd.DataFrame,
) -> None:
    with pytest.raises(ValueError, match="Missing price data"):
        extract_price_matrix(
            mock_yfinance_multiindex,
            tickers=["AAPL", "INVALID"],
        )

    broken = mock_yfinance_multiindex.copy()
    broken[("Adj Close", "MSFT")] = np.nan
    with pytest.raises(ValueError, match="No valid observations"):
        extract_price_matrix(broken, tickers=["AAPL", "MSFT"])


def test_fetch_price_history_uses_yfinance_and_validates_dates(
    mock_yfinance_multiindex: pd.DataFrame,
) -> None:
    with patch(
        "correlation_heatmap.data.yf.download",
        return_value=mock_yfinance_multiindex,
    ) as mock_dl:
        prices = fetch_price_history(
            tickers=["aapl", "msft"],
            start_date=date(2025, 1, 1),
            end_date=date(2025, 1, 10),
            price_basis="Adj Close",
        )
    mock_dl.assert_called_once()
    assert list(prices.columns) == ["AAPL", "MSFT"]
    assert prices.index.name == "Date"

    with pytest.raises(ValueError, match="earlier than"):
        fetch_price_history(
            tickers=["AAPL", "MSFT"],
            start_date="2025-02-01",
            end_date="2025-01-01",
        )


def test_fetch_price_history_handles_empty_and_runtime_error() -> None:
    with (
        patch("correlation_heatmap.data.yf.download", return_value=pd.DataFrame()),
        pytest.raises(ValueError, match="No historical data"),
    ):
        fetch_price_history(["AAPL", "MSFT"], "2025-01-01", "2025-01-10")

    with (
        patch(
            "correlation_heatmap.data.yf.download",
            side_effect=ConnectionError("timeout"),
        ),
        pytest.raises(RuntimeError, match="Failed to download"),
    ):
        fetch_price_history(["AAPL", "MSFT"], "2025-01-01", "2025-01-10")


def test_resample_prices_daily_weekly_monthly() -> None:
    dates = pd.bdate_range("2025-01-02", periods=30)
    prices = pd.DataFrame(
        {
            "AAA": np.arange(100, 130, dtype=float),
            "BBB": np.arange(50, 80, dtype=float),
        },
        index=dates,
    )
    daily = resample_prices(prices, frequency="D")
    weekly = resample_prices(prices, frequency="W")
    monthly = resample_prices(prices, frequency="M")

    assert len(daily) == 30
    assert len(weekly) < len(daily)
    assert len(monthly) == 2
    assert monthly.index.name == "Date"


def test_resample_prices_rejects_invalid_and_empty(sample_prices: pd.DataFrame) -> None:
    with pytest.raises(ValueError, match="Invalid frequency"):
        resample_prices(sample_prices, frequency="Y")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="empty price DataFrame"):
        resample_prices(pd.DataFrame())


def test_align_prices_drop_vs_ffill(sample_staggered_prices: pd.DataFrame) -> None:
    dropped = align_prices(sample_staggered_prices, policy="drop")
    filled = align_prices(sample_staggered_prices, policy="ffill")

    assert len(dropped) == 4
    assert int(dropped.isna().sum().sum()) == 0
    assert len(filled) == 6
    assert filled.iloc[1]["ID1"] == pytest.approx(50.0)
    assert filled.iloc[2]["US1"] == pytest.approx(101.0)
    # Verify caller input is not mutated
    assert (
        int(np.isnan(sample_staggered_prices["US1"].to_numpy(dtype=float)).sum()) == 1
    )


def test_align_prices_raises_on_invalid_policy_or_no_overlap() -> None:
    dates = pd.bdate_range("2025-01-02", periods=2)
    disjoint = pd.DataFrame({"A": [1.0, np.nan], "B": [np.nan, 2.0]}, index=dates)

    with pytest.raises(ValueError, match="Invalid missing-data policy"):
        align_prices(disjoint, policy="bfill")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="No overlapping"):
        align_prices(disjoint, policy="drop")


def test_compute_returns_simple_and_log_match_reference(
    sample_prices: pd.DataFrame,
) -> None:
    simple = compute_returns(sample_prices, return_type="simple")
    log = compute_returns(sample_prices, return_type="log")

    expected_simple = sample_prices.pct_change().dropna()
    expected_log = pd.DataFrame(
        np.log(sample_prices / sample_prices.shift(1)),
        index=sample_prices.index,
        columns=sample_prices.columns,
    ).dropna()

    assert simple.index.name == "Date"
    assert list(simple.columns) == list(sample_prices.columns)
    np.testing.assert_allclose(simple.to_numpy(), expected_simple.to_numpy(), atol=1e-9)
    np.testing.assert_allclose(log.to_numpy(), expected_log.to_numpy(), atol=1e-9)


def test_compute_returns_rejects_invalid_type_and_non_positive_log_prices() -> None:
    dates = pd.bdate_range("2025-01-02", periods=3)
    non_positive = pd.DataFrame(
        {"A": [10.0, 0.0, 12.0], "B": [5.0, 6.0, 7.0]}, index=dates
    )

    with pytest.raises(ValueError, match="Invalid return_type"):
        compute_returns(non_positive, return_type="arith")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="strictly positive"):
        compute_returns(non_positive, return_type="log")
    with pytest.raises(ValueError, match="At least 2"):
        compute_returns(non_positive.iloc[:1])
