"""Unit tests for correlation_heatmap.charts."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import pytest

from correlation_heatmap.charts import (
    build_heatmap_figure,
    build_rolling_correlation_figure,
)
from correlation_heatmap.correlation import (
    compute_correlation_matrix,
    compute_rolling_correlation,
)
from correlation_heatmap.data import compute_returns


def test_build_heatmap_figure_configures_scale_and_annotations(
    sample_prices: pd.DataFrame,
) -> None:
    corr = compute_correlation_matrix(compute_returns(sample_prices))
    fig = build_heatmap_figure(corr, title="Static Matrix")

    assert isinstance(fig, go.Figure)
    traces = list(fig.data)
    assert len(traces) == 1
    trace = traces[0]
    assert isinstance(trace, go.Heatmap)
    assert trace.zmin == -1.0
    assert trace.zmax == 1.0
    assert trace.zmid == 0.0
    assert trace.colorscale is not None
    assert trace.text is not None
    assert fig.layout.title.text == "Static Matrix"
    assert fig.layout.yaxis.autorange == "reversed"


def test_build_heatmap_figure_rejects_empty_or_non_square() -> None:
    with pytest.raises(ValueError, match="empty correlation matrix"):
        build_heatmap_figure(pd.DataFrame())
    with pytest.raises(ValueError, match="must be square"):
        build_heatmap_figure(pd.DataFrame([[1.0, 0.5, 0.2], [0.5, 1.0, 0.1]]))


def test_build_rolling_correlation_figure_adds_all_pair_traces(
    sample_prices: pd.DataFrame,
) -> None:
    returns = compute_returns(sample_prices)
    rolling = compute_rolling_correlation(
        returns,
        pairs=[("AAA", "BBB"), ("AAA", "CCC")],
        window=5,
        method="pearson",
    )
    fig = build_rolling_correlation_figure(rolling, method="pearson", window=5)

    assert isinstance(fig, go.Figure)
    traces = list(fig.data)
    assert len(traces) == 2
    assert {str(t.name) for t in traces if isinstance(t, go.Scatter)} == {
        "AAA vs BBB",
        "AAA vs CCC",
    }
    assert "Pearson" in str(fig.layout.title.text)
    assert list(fig.layout.yaxis.range) == [-1.05, 1.05]


def test_build_rolling_correlation_figure_rejects_empty() -> None:
    with pytest.raises(ValueError, match="empty rolling"):
        build_rolling_correlation_figure(pd.DataFrame(), method="pearson", window=5)
