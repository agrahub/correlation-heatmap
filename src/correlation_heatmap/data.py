"""Historical stock data retrieval, alignment, and returns calculation.

This module isolates all ``yfinance`` interactions and produces the
standardized returns-table contract used across ``correlation_heatmap``:
a sorted ``DatetimeIndex`` named ``Date`` with one numeric column per ticker.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date
from typing import Literal, cast

import numpy as np
import pandas as pd
import yfinance as yf

PriceBasis = Literal["Adj Close", "Close"]
Frequency = Literal["D", "W", "M"]
MissingDataPolicy = Literal["drop", "ffill"]
ReturnType = Literal["simple", "log"]

MIN_TICKERS = 2
MAX_TICKERS = 20
DEFAULT_TICKERS: tuple[str, ...] = ("AAPL", "MSFT", "GOOGL", "JPM", "XOM")

_VALID_PRICE_BASES: tuple[str, ...] = ("Adj Close", "Close")
_VALID_FREQUENCIES: tuple[str, ...] = ("D", "W", "M")
_VALID_POLICIES: tuple[str, ...] = ("drop", "ffill")
_VALID_RETURN_TYPES: tuple[str, ...] = ("simple", "log")


def normalize_tickers(tickers: Sequence[str]) -> list[str]:
    """Normalize, deduplicate, and validate a sequence of ticker symbols.

    Args:
        tickers: Raw ticker strings provided by a user or caller.

    Returns:
        Ordered list of unique, stripped, uppercased ticker symbols.

    Raises:
        ValueError: If fewer than ``MIN_TICKERS`` or more than ``MAX_TICKERS``
            non-empty unique tickers are supplied.
    """
    seen: set[str] = set()
    cleaned: list[str] = []
    for raw in tickers:
        symbol = raw.strip().upper()
        if symbol and symbol not in seen:
            seen.add(symbol)
            cleaned.append(symbol)

    if len(cleaned) < MIN_TICKERS:
        raise ValueError(
            f"Please provide at least {MIN_TICKERS} unique ticker symbols "
            f"(got {len(cleaned)})."
        )
    if len(cleaned) > MAX_TICKERS:
        raise ValueError(
            f"Please provide at most {MAX_TICKERS} unique ticker symbols "
            f"(got {len(cleaned)})."
        )
    return cleaned


def _validate_date_range(start_date: date | str, end_date: date | str) -> None:
    """Validate that ``start_date`` strictly precedes ``end_date``."""
    start_ts = pd.Timestamp(start_date)
    end_ts = pd.Timestamp(end_date)
    if start_ts >= end_ts:
        raise ValueError(
            f"start_date ({start_ts.date()}) must be earlier than "
            f"end_date ({end_ts.date()})."
        )


def _format_price_index(prices: pd.DataFrame) -> pd.DataFrame:
    """Ensure a sorted, timezone-naive DatetimeIndex named ``Date``."""
    result = prices.copy()
    index = pd.to_datetime(result.index)
    if getattr(index, "tz", None) is not None:
        index = index.tz_localize(None)
    result.index = index
    result.index.name = "Date"
    result = result.sort_index()
    result = result.loc[~result.index.duplicated(keep="last")]
    return cast(pd.DataFrame, result)


def extract_price_matrix(
    raw_data: pd.DataFrame,
    tickers: Sequence[str],
    price_basis: PriceBasis = "Adj Close",
) -> pd.DataFrame:
    """Extract a clean ``Date x ticker`` price matrix from ``yfinance`` output.

    Supports both ``MultiIndex`` column layouts emitted by ``yfinance``
    (``(field, ticker)`` and ``(ticker, field)``) as well as single-level
    columns when only one ticker is present in ``raw_data``.

    Args:
        raw_data: Raw OHLCV DataFrame returned by ``yfinance.download``.
        tickers: Expected ticker symbols to extract.
        price_basis: Price column to extract (``"Adj Close"`` or ``"Close"``).

    Returns:
        DataFrame indexed by ``Date`` with numeric price columns ordered to
        match ``tickers``.

    Raises:
        ValueError: If ``price_basis`` is invalid, ``raw_data`` is empty, or
            any requested ticker is missing / contains only ``NaN`` values.
    """
    if price_basis not in _VALID_PRICE_BASES:
        raise ValueError(
            f"Invalid price_basis {price_basis!r}. Choose from {_VALID_PRICE_BASES}."
        )
    if raw_data.empty:
        raise ValueError("No price data returned for the selected tickers and dates.")

    target_tickers = [t.strip().upper() for t in tickers]
    extracted: pd.DataFrame

    if isinstance(raw_data.columns, pd.MultiIndex):
        level_0 = set(raw_data.columns.get_level_values(0))
        level_1 = set(raw_data.columns.get_level_values(1))
        if price_basis in level_0:
            sub = raw_data[price_basis]
        elif price_basis in level_1:
            sub = raw_data.xs(price_basis, axis=1, level=1)
        else:
            raise ValueError(
                f"Price column {price_basis!r} not found in downloaded data."
            )
        if not isinstance(sub, pd.DataFrame):
            sub = sub.to_frame(name=target_tickers[0])
        extracted = sub.copy()
        extracted.columns = [str(c).strip().upper() for c in extracted.columns]
    else:
        if price_basis not in raw_data.columns:
            raise ValueError(
                f"Price column {price_basis!r} not found in downloaded data."
            )
        if len(target_tickers) != 1:
            raise ValueError(
                "Single-level price columns can only be mapped to one ticker."
            )
        extracted = pd.DataFrame(
            {target_tickers[0]: raw_data[price_basis]},
            index=raw_data.index,
        )

    missing = [t for t in target_tickers if t not in extracted.columns]
    if missing:
        raise ValueError(f"Missing price data for ticker(s): {', '.join(missing)}.")

    selected = cast(pd.DataFrame, extracted.loc[:, target_tickers])
    result = _format_price_index(selected)
    numeric = cast(pd.DataFrame, result.apply(pd.to_numeric, errors="coerce"))

    all_nan = [
        str(col) for col, is_empty in numeric.isna().all().items() if bool(is_empty)
    ]
    if all_nan:
        raise ValueError(
            f"No valid observations found for ticker(s): {', '.join(all_nan)}."
        )

    return numeric


def fetch_price_history(
    tickers: Sequence[str],
    start_date: date | str,
    end_date: date | str,
    price_basis: PriceBasis = "Adj Close",
) -> pd.DataFrame:
    """Download historical stock prices via ``yfinance``.

    Args:
        tickers: 2 to 20 equity ticker symbols.
        start_date: Inclusive start date for price history.
        end_date: End date for price history (passed to ``yfinance.download``).
        price_basis: Price column to extract (``"Adj Close"`` or ``"Close"``).

    Returns:
        Clean price DataFrame indexed by ``Date`` with one column per ticker.

    Raises:
        ValueError: If inputs are invalid or no usable data is returned.
        RuntimeError: If the ``yfinance`` request fails unexpectedly.
    """
    cleaned_tickers = normalize_tickers(tickers)
    _validate_date_range(start_date, end_date)
    if price_basis not in _VALID_PRICE_BASES:
        raise ValueError(
            f"Invalid price_basis {price_basis!r}. Choose from {_VALID_PRICE_BASES}."
        )

    try:
        raw_data = yf.download(
            tickers=cleaned_tickers,
            start=pd.Timestamp(start_date).strftime("%Y-%m-%d"),
            end=pd.Timestamp(end_date).strftime("%Y-%m-%d"),
            auto_adjust=False,
            progress=False,
            group_by="column",
        )
    except Exception as exc:
        raise RuntimeError(
            f"Failed to download market data from yfinance: {exc}"
        ) from exc

    if raw_data is None or raw_data.empty:
        raise ValueError(
            "No historical data returned from yfinance for the selected "
            "tickers and date range."
        )

    return extract_price_matrix(
        raw_data=raw_data,
        tickers=cleaned_tickers,
        price_basis=price_basis,
    )


def resample_prices(
    prices: pd.DataFrame,
    frequency: Frequency = "D",
) -> pd.DataFrame:
    """Resample a price matrix to daily, weekly, or monthly observations.

    Args:
        prices: Price DataFrame indexed by ``Date``.
        frequency: ``"D"`` (no resampling), ``"W"`` (week-ending Friday last),
            or ``"M"`` (month-end last).

    Returns:
        New resampled price DataFrame with ``Date`` index.

    Raises:
        ValueError: If ``frequency`` is invalid or ``prices`` is empty.
    """
    if frequency not in _VALID_FREQUENCIES:
        raise ValueError(
            f"Invalid frequency {frequency!r}. Choose from {_VALID_FREQUENCIES}."
        )
    if prices.empty:
        raise ValueError("Cannot resample an empty price DataFrame.")

    formatted = _format_price_index(prices)
    if frequency == "D":
        return formatted
    if frequency == "W":
        resampled = formatted.resample("W-FRI").last().dropna(how="all")
    else:
        resampled = formatted.resample("ME").last().dropna(how="all")

    resampled.index.name = "Date"
    return resampled


def align_prices(
    prices: pd.DataFrame,
    policy: MissingDataPolicy = "drop",
) -> pd.DataFrame:
    """Align dates across ticker columns according to ``policy``.

    Args:
        prices: Price DataFrame indexed by ``Date``.
        policy: ``"drop"`` drops any row containing a missing value (strict
            date intersection); ``"ffill"`` forward-fills missing observations
            and drops only remaining leading ``NaN`` rows.

    Returns:
        Aligned price DataFrame with no missing values.

    Raises:
        ValueError: If ``policy`` is invalid or no overlapping rows remain.
    """
    if policy not in _VALID_POLICIES:
        raise ValueError(
            f"Invalid missing-data policy {policy!r}. Choose from {_VALID_POLICIES}."
        )
    if prices.empty:
        raise ValueError("Cannot align an empty price DataFrame.")

    result = _format_price_index(prices)
    if policy == "ffill":
        result = result.ffill()
    result = result.dropna(how="any")

    if result.empty:
        raise ValueError(
            "No overlapping price observations remain after date alignment."
        )
    return result


def compute_returns(
    prices: pd.DataFrame,
    return_type: ReturnType = "simple",
    frequency: Frequency = "D",
    missing_data_policy: MissingDataPolicy = "drop",
) -> pd.DataFrame:
    """Compute aligned period returns in the standardized ``Date x ticker`` format.

    Args:
        prices: Price DataFrame indexed by ``Date``, one column per ticker.
        return_type: ``"simple"`` for $(P_t / P_{t-1}) - 1$ or ``"log"`` for
            $\\ln(P_t / P_{t-1})$.
        frequency: Observation frequency (``"D"``, ``"W"``, or ``"M"``).
        missing_data_policy: Alignment policy (``"drop"`` or ``"ffill"``).

    Returns:
        Clean returns DataFrame indexed by ``Date`` with one column per ticker.

    Raises:
        ValueError: If parameters are invalid, non-positive prices appear for
            log returns, or insufficient rows remain to compute returns.
    """
    if return_type not in _VALID_RETURN_TYPES:
        raise ValueError(
            f"Invalid return_type {return_type!r}. Choose from {_VALID_RETURN_TYPES}."
        )

    resampled = resample_prices(prices, frequency=frequency)
    aligned = align_prices(resampled, policy=missing_data_policy)

    if len(aligned) < 2:
        raise ValueError(
            "At least 2 aligned price observations are required to compute returns."
        )

    if return_type == "simple":
        returns = aligned.pct_change()
    else:
        if (aligned <= 0).any().any():
            raise ValueError(
                "Log returns require strictly positive prices for all observations."
            )
        ratio = aligned / aligned.shift(1)
        returns = pd.DataFrame(
            np.log(ratio),
            index=aligned.index,
            columns=aligned.columns,
        )

    returns = returns.dropna(how="any")
    returns.index.name = "Date"

    if returns.empty:
        raise ValueError("No valid return observations remain after calculation.")

    return returns
