"""Shared synthetic fixtures and mocked market data for pytest."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def sample_prices() -> pd.DataFrame:
    """Return deterministic daily price series for 4 tickers (no network calls)."""
    dates = pd.bdate_range("2025-01-02", periods=10)
    data = {
        "AAA": [100.0, 102.0, 101.0, 103.0, 105.0, 104.0, 106.0, 108.0, 107.0, 110.0],
        "BBB": [50.0, 51.0, 50.5, 51.5, 52.5, 52.0, 53.0, 54.0, 53.5, 55.0],
        "CCC": [200.0, 196.0, 198.0, 194.0, 190.0, 192.0, 188.0, 184.0, 186.0, 180.0],
        "DDD": [75.0, 76.0, 74.0, 75.5, 74.5, 77.0, 76.0, 75.0, 78.0, 77.5],
    }
    return pd.DataFrame(data, index=pd.DatetimeIndex(dates, name="Date"))


@pytest.fixture
def sample_staggered_prices() -> pd.DataFrame:
    """Return prices with staggered missing dates simulating cross-market holidays."""
    dates = pd.bdate_range("2025-01-02", periods=6)
    data = {
        "US1": [100.0, 101.0, np.nan, 103.0, 104.0, 105.0],
        "ID1": [50.0, np.nan, 51.0, 52.0, 52.5, 53.0],
    }
    return pd.DataFrame(data, index=pd.DatetimeIndex(dates, name="Date"))


@pytest.fixture
def mock_yfinance_multiindex() -> pd.DataFrame:
    """Return a MultiIndex DataFrame matching ``yfinance.download`` output."""
    dates = pd.bdate_range("2025-01-02", periods=4)
    columns = pd.MultiIndex.from_product(
        [["Adj Close", "Close"], ["AAPL", "MSFT"]],
    )
    values = np.array(
        [
            [150.0, 300.0, 151.0, 302.0],
            [152.0, 303.0, 153.0, 305.0],
            [151.0, 301.0, 152.0, 303.0],
            [154.0, 306.0, 155.0, 308.0],
        ]
    )
    return pd.DataFrame(values, index=dates, columns=columns)
