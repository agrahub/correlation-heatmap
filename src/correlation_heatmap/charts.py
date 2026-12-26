"""Interactive Plotly figure builders for heatmaps and rolling correlations.

All Streamlit layout and caching remain strictly inside ``app.py``; functions
here return pure ``plotly.graph_objects.Figure`` instances for reuse and testing.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go


def build_heatmap_figure(
    corr_matrix: pd.DataFrame,
    title: str = "Correlation Heatmap",
) -> go.Figure:
    """Build an interactive diverging correlation heatmap centered at zero.

    Args:
        corr_matrix: Square correlation matrix DataFrame.
        title: Chart title displayed above the figure.

    Returns:
        Configured ``plotly.graph_objects.Figure`` heatmap.

    Raises:
        ValueError: If ``corr_matrix`` is empty or not square.
    """
    if corr_matrix.empty:
        raise ValueError("Cannot plot an empty correlation matrix.")
    if corr_matrix.shape[0] != corr_matrix.shape[1]:
        raise ValueError("Correlation matrix must be square to plot a heatmap.")

    tickers = [str(col) for col in corr_matrix.columns]
    z_values = corr_matrix.to_numpy(dtype=float)
    n_tickers = len(tickers)

    show_text = n_tickers <= 15
    font_size = 11 if n_tickers <= 8 else 9
    text_matrix = np.vectorize(lambda v: f"{v:.2f}" if np.isfinite(v) else "N/A")(
        z_values
    )

    heatmap = go.Heatmap(
        z=z_values,
        x=tickers,
        y=tickers,
        zmin=-1.0,
        zmax=1.0,
        zmid=0.0,
        colorscale="RdBu",
        colorbar={"title": "Correlation"},
        text=text_matrix if show_text else None,
        texttemplate="%{text}" if show_text else None,
        textfont={"size": font_size} if show_text else None,
        hovertemplate="%{x} vs %{y}: <b>%{z:.3f}</b><extra></extra>",
    )

    fig = go.Figure(data=[heatmap])
    height = max(420, min(800, 120 + n_tickers * 42))
    fig.update_layout(
        title=title,
        height=height,
        margin={"l": 60, "r": 40, "t": 60, "b": 60},
        xaxis={"side": "bottom", "tickangle": -35 if n_tickers > 8 else 0},
        yaxis={"autorange": "reversed", "scaleanchor": "x", "scaleratio": 1},
    )
    return fig


def build_rolling_correlation_figure(
    rolling_corr: pd.DataFrame,
    method: str,
    window: int,
) -> go.Figure:
    """Build an interactive rolling pairwise correlation line chart.

    Args:
        rolling_corr: DataFrame indexed by ``Date`` with one column per pair.
        method: Correlation method name shown in the chart title.
        window: Rolling window size (in observations) shown in the title.

    Returns:
        Configured ``plotly.graph_objects.Figure`` line chart.

    Raises:
        ValueError: If ``rolling_corr`` is empty.
    """
    if rolling_corr.empty:
        raise ValueError("Cannot plot an empty rolling correlation DataFrame.")

    fig = go.Figure()
    for pair_label in rolling_corr.columns:
        fig.add_trace(
            go.Scatter(
                x=rolling_corr.index,
                y=rolling_corr[pair_label],
                mode="lines",
                name=str(pair_label),
                hovertemplate="%{y:.3f}<extra>%{fullData.name}</extra>",
            )
        )

    fig.add_hline(
        y=0.0,
        line_dash="dash",
        line_color="gray",
        opacity=0.7,
    )
    fig.update_layout(
        title=f"Rolling {method.capitalize()} Correlation (Window: {window} obs.)",
        xaxis_title="Date",
        yaxis_title="Correlation",
        yaxis={"range": [-1.05, 1.05]},
        hovermode="x unified",
        height=440,
        margin={"l": 60, "r": 40, "t": 60, "b": 60},
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "x": 0.0},
    )
    return fig
