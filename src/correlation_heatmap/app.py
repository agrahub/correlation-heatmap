"""Streamlit dashboard entry point for Correlation Heatmap."""

from __future__ import annotations

from datetime import date, timedelta

import pandas as pd
import streamlit as st

from correlation_heatmap.charts import (
    build_heatmap_figure,
    build_rolling_correlation_figure,
)
from correlation_heatmap.correlation import (
    DEFAULT_ROLLING_WINDOWS,
    MIN_CLUSTER_TICKERS,
    CorrelationMethod,
    CorrelationPair,
    cluster_correlation_matrix,
    compute_correlation_matrix,
    compute_rolling_correlation,
    get_strongest_pairs,
)
from correlation_heatmap.data import (
    DEFAULT_TICKERS,
    Frequency,
    MissingDataPolicy,
    PriceBasis,
    ReturnType,
    compute_returns,
    fetch_price_history,
    normalize_tickers,
)
from correlation_heatmap.explanations import (
    METHOD_EXPLANATIONS,
    PANEL_EXPLANATIONS,
    SIDEBAR_TOOLTIPS,
    ExplanationSection,
    interpret_correlation,
)

_FREQUENCY_LABELS: dict[str, Frequency] = {
    "Daily": "D",
    "Weekly": "W",
    "Monthly": "M",
}


def _render_explanation(section: ExplanationSection, expanded: bool = False) -> None:
    """Render an educational ``ExplanationSection`` inside an expander."""
    with st.expander(f"ℹ️ {section.title}", expanded=expanded):
        st.write(section.summary)
        for bullet in section.bullets:
            st.markdown(f"- {bullet}")
        st.caption(f"**Watch out:** {section.watch_out}")


def _pairs_to_dataframe(pairs: list[CorrelationPair]) -> pd.DataFrame:
    """Format ranked ``CorrelationPair`` items for clean table display."""
    return pd.DataFrame(
        [
            {
                "Pair": f"{p.asset_a} vs {p.asset_b}",
                "Correlation": round(p.correlation, 3),
                "Interpretation": interpret_correlation(p.correlation),
            }
            for p in pairs
        ]
    )


@st.cache_data(ttl=3600, show_spinner=False)
def _load_cached_prices(
    tickers: tuple[str, ...],
    start_date: date,
    end_date: date,
    price_basis: PriceBasis,
) -> pd.DataFrame:
    """Fetch and cache historical stock prices for 1 hour."""
    return fetch_price_history(
        tickers=tickers,
        start_date=start_date,
        end_date=end_date,
        price_basis=price_basis,
    )


def main() -> None:
    """Run the Correlation Heatmap Streamlit application."""
    st.set_page_config(
        page_title="Correlation Heatmap",
        page_icon="📊",
        layout="wide",
    )
    st.title("📊 Correlation Heatmap")
    st.caption(
        "Explore how stocks move together—static matrices, hierarchical "
        "clustering, strongest pairs, and rolling correlations with built-in "
        "explanations."
    )

    with st.sidebar:
        st.header("Configuration")
        raw_tickers = st.text_input(
            "Stock tickers (comma-separated)",
            value=", ".join(DEFAULT_TICKERS),
            help=SIDEBAR_TOOLTIPS["tickers"],
        )

        today = date.today()
        default_start = today - timedelta(days=365 * 3)
        start_date = st.date_input("Start Date", value=default_start)
        end_date = st.date_input("End Date", value=today)

        frequency_label = st.selectbox(
            "Frequency",
            options=tuple(_FREQUENCY_LABELS.keys()),
            index=0,
            help=SIDEBAR_TOOLTIPS["frequency"],
        )
        frequency: Frequency = _FREQUENCY_LABELS[frequency_label]

        price_basis: PriceBasis = st.radio(
            "Price basis",
            options=("Adj Close", "Close"),
            index=0,
            horizontal=True,
            help=SIDEBAR_TOOLTIPS["price_basis"],
        )

        missing_policy: MissingDataPolicy = st.radio(
            "Missing data alignment",
            options=("drop", "ffill"),
            index=0,
            horizontal=True,
            help=SIDEBAR_TOOLTIPS["missing_data"],
        )
        return_type: ReturnType = st.radio(
            "Return type",
            options=("simple", "log"),
            index=0,
            horizontal=True,
            help=SIDEBAR_TOOLTIPS["return_type"],
        )
        method: CorrelationMethod = st.selectbox(
            "Correlation method",
            options=("pearson", "spearman", "kendall"),
            index=0,
            format_func=lambda m: m.capitalize(),
            help=SIDEBAR_TOOLTIPS["correlation_method"],
        )

        _render_explanation(METHOD_EXPLANATIONS[method], expanded=False)

    try:
        tickers = normalize_tickers(raw_tickers.split(","))
    except ValueError as exc:
        st.error(str(exc))
        st.stop()

    try:
        with st.spinner("Loading historical stock prices..."):
            prices = _load_cached_prices(
                tickers=tuple(tickers),
                start_date=start_date,
                end_date=end_date,
                price_basis=price_basis,
            )
        returns = compute_returns(
            prices=prices,
            return_type=return_type,
            frequency=frequency,
            missing_data_policy=missing_policy,
        )
        corr_matrix = compute_correlation_matrix(returns, method=method)
        pos_pairs, neg_pairs = get_strongest_pairs(corr_matrix, top_n=3)
    except (ValueError, RuntimeError) as exc:
        st.error(str(exc))
        st.stop()

    st.caption(
        f"Loaded **{len(tickers)}** tickers | "
        f"**{len(returns)}** {frequency_label.lower()} "
        f"return observations ({pd.Timestamp(str(returns.index.min())).date()} "
        f"to {pd.Timestamp(str(returns.index.max())).date()}) | "
        f"**{return_type.capitalize()}** returns | "
        f"**{method.capitalize()}** correlation"
    )

    # 1. Static Correlation Matrix Heatmap
    st.subheader("Static Correlation Matrix")
    static_fig = build_heatmap_figure(
        corr_matrix,
        title=f"{method.capitalize()} Return Correlation ({frequency_label})",
    )
    st.plotly_chart(static_fig, width="stretch")
    _render_explanation(PANEL_EXPLANATIONS["static_heatmap"])

    # 2. Strongest Pairs Highlight
    st.subheader("Strongest Unique Pairs")
    col_pos, col_neg = st.columns(2)
    with col_pos:
        st.markdown("**Most Positive Pairs**")
        if pos_pairs:
            st.dataframe(
                _pairs_to_dataframe(pos_pairs),
                hide_index=True,
                width="stretch",
            )
        else:
            st.info("No valid pairs available.")
    with col_neg:
        st.markdown("**Most Negative / Lowest Pairs**")
        if neg_pairs:
            st.dataframe(
                _pairs_to_dataframe(neg_pairs),
                hide_index=True,
                width="stretch",
            )
        else:
            st.info("No additional pairs available.")
    _render_explanation(PANEL_EXPLANATIONS["strongest_pairs"])

    # 3. Clustered Correlation Heatmap
    st.subheader("Clustered Correlation Matrix")
    if len(tickers) < MIN_CLUSTER_TICKERS:
        st.info(
            f"Add at least {MIN_CLUSTER_TICKERS} tickers to enable hierarchical "
            "clustering."
        )
    else:
        try:
            clustered_matrix, ordered_tickers = cluster_correlation_matrix(corr_matrix)
            clustered_fig = build_heatmap_figure(
                clustered_matrix,
                title=f"Clustered {method.capitalize()} Correlation (Average Linkage)",
            )
            st.plotly_chart(clustered_fig, width="stretch")
            st.caption(f"Clustered ticker order: `{', '.join(ordered_tickers)}`")
        except ValueError as exc:
            st.warning(f"Clustering skipped: {exc}")
    _render_explanation(PANEL_EXPLANATIONS["clustered_heatmap"])

    # 4. Rolling Correlation Over Time
    st.subheader("Rolling Correlation Over Time")
    all_pairs: list[tuple[str, str]] = [
        (tickers[i], tickers[j])
        for i in range(len(tickers))
        for j in range(i + 1, len(tickers))
    ]
    pair_map = {f"{a} vs {b}": (a, b) for a, b in all_pairs}
    default_pair_label = (
        f"{pos_pairs[0].asset_a} vs {pos_pairs[0].asset_b}"
        if pos_pairs
        else next(iter(pair_map.keys()))
    )
    if default_pair_label not in pair_map:
        default_pair_label = next(iter(pair_map.keys()))

    max_window = len(returns)
    if max_window < 2:
        st.warning("Not enough return observations to compute rolling correlations.")
    else:
        default_window = min(DEFAULT_ROLLING_WINDOWS[frequency], max_window)
        ctrl_col1, ctrl_col2 = st.columns([2, 1])
        with ctrl_col1:
            selected_labels = st.multiselect(
                "Select pair(s) to plot",
                options=list(pair_map.keys()),
                default=[default_pair_label],
                help=SIDEBAR_TOOLTIPS["rolling_pairs"],
            )
        with ctrl_col2:
            rolling_window = st.slider(
                "Rolling window (observations)",
                min_value=2,
                max_value=max_window,
                value=max(2, default_window),
                help=SIDEBAR_TOOLTIPS["rolling_window"],
            )

        if not selected_labels:
            st.info("Select at least one stock pair above to plot rolling correlation.")
        else:
            if method == "kendall":
                st.info(
                    "Kendall's tau compares all pairs of days inside each rolling "
                    "window (O(n²)), so long ranges may take a few seconds."
                )
            selected_pairs = [pair_map[label] for label in selected_labels]
            try:
                with st.spinner("Computing rolling correlation..."):
                    rolling_df = compute_rolling_correlation(
                        returns=returns,
                        pairs=selected_pairs,
                        window=rolling_window,
                        method=method,
                    )
                rolling_fig = build_rolling_correlation_figure(
                    rolling_corr=rolling_df,
                    method=method,
                    window=rolling_window,
                )
                st.plotly_chart(rolling_fig, width="stretch")
            except ValueError as exc:
                st.warning(str(exc))
    _render_explanation(PANEL_EXPLANATIONS["rolling_correlation"])

    # 5. Assumptions & Limitations
    st.subheader("Methodology Notes")
    info_col1, info_col2 = st.columns(2)
    with info_col1:
        _render_explanation(PANEL_EXPLANATIONS["data_assumptions"])
    with info_col2:
        _render_explanation(PANEL_EXPLANATIONS["limitations"])


if __name__ == "__main__":
    main()
