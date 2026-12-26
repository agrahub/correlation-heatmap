"""Unit tests for correlation_heatmap.explanations."""

from __future__ import annotations

import math

import pytest

from correlation_heatmap.explanations import (
    METHOD_EXPLANATIONS,
    PANEL_EXPLANATIONS,
    SIDEBAR_TOOLTIPS,
    ExplanationSection,
    interpret_correlation,
)


def test_sidebar_tooltips_cover_all_core_controls() -> None:
    expected_keys = {
        "tickers",
        "date_range",
        "price_basis",
        "frequency",
        "missing_data",
        "return_type",
        "correlation_method",
        "rolling_window",
        "rolling_pairs",
    }
    assert expected_keys.issubset(SIDEBAR_TOOLTIPS.keys())
    for key, text in SIDEBAR_TOOLTIPS.items():
        assert text.strip(), f"Empty tooltip for {key}"


def test_method_and_panel_explanations_are_populated() -> None:
    assert set(METHOD_EXPLANATIONS.keys()) == {"pearson", "spearman", "kendall"}
    expected_panels = {
        "static_heatmap",
        "clustered_heatmap",
        "strongest_pairs",
        "rolling_correlation",
        "data_assumptions",
        "limitations",
    }
    assert expected_panels.issubset(PANEL_EXPLANATIONS.keys())

    for section in (*METHOD_EXPLANATIONS.values(), *PANEL_EXPLANATIONS.values()):
        assert isinstance(section, ExplanationSection)
        assert section.title.strip()
        assert section.summary.strip()
        assert len(section.bullets) >= 2
        assert section.watch_out.strip()


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (0.92, "Strong positive"),
        (0.55, "Moderate positive"),
        (0.25, "Weak positive"),
        (0.05, "Weak / near zero"),
        (-0.08, "Weak / near zero"),
        (-0.30, "Weak negative"),
        (-0.50, "Moderate negative"),
        (-0.85, "Strong negative"),
    ],
)
def test_interpret_correlation_labels(value: float, expected: str) -> None:
    assert interpret_correlation(value) == expected


@pytest.mark.parametrize("bad_value", [math.nan, math.inf, -math.inf])
def test_interpret_correlation_rejects_non_finite(bad_value: float) -> None:
    with pytest.raises(ValueError, match="must be finite"):
        interpret_correlation(bad_value)
