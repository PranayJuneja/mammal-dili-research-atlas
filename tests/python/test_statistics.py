import pandas as pd
import pytest

from mammal_dili.statistics.estimate import _fit_convergence, _interpret


def test_locked_interpretation_regions_cover_gain_and_inconclusive_cases() -> None:
    assert _interpret(0.031, 0.08, 0.03)[0] == "meaningful_gain"
    assert _interpret(-0.01, 0.05, 0.03)[0] == "inconclusive"
    assert _interpret(-0.08, -0.01, 0.03)[0] == "worse"
    assert _interpret(0.001, 0.02, 0.03)[0] == "small_gain"
    assert _interpret(-0.01, 0.02, 0.03)[0] == "important_gain_excluded_without_superiority"
    assert _interpret(0, 0.02, 0.03)[0] == "important_gain_excluded_without_superiority"


def test_convergence_warning_totals_count_fits_not_prediction_rows() -> None:
    predictions = pd.DataFrame(
        {
            "model": ["B", "B", "D", "D"],
            "repeat": [0, 0, 0, 0],
            "outer_fold": [0, 0, 0, 0],
            "convergence_warnings": [0, 0, 2, 2],
        }
    )
    fit_columns = ["model", "repeat", "outer_fold"]
    assert _fit_convergence(predictions, fit_columns) == {
        "warning_count": 2,
        "fits_with_warnings": 1,
    }

    predictions.loc[3, "convergence_warnings"] = 3
    with pytest.raises(AssertionError, match="disagree"):
        _fit_convergence(predictions, fit_columns)
