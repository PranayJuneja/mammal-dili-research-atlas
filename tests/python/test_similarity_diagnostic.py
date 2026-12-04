import numpy as np
import pytest

from mammal_dili.diagnostics.similarity import (
    _nearest_tanimoto,
    run_tanimoto_separation_diagnostic,
)


def test_nearest_tanimoto_is_binary_and_deterministic() -> None:
    query = np.array([[1, 1, 0, 0], [0, 0, 1, 1]], dtype=np.uint8)
    reference = np.array(
        [
            [1, 0, 0, 0],
            [1, 1, 0, 0],
            [0, 1, 1, 0],
        ],
        dtype=np.uint8,
    )
    maxima, indices = _nearest_tanimoto(query, reference)
    assert np.allclose(maxima, [1.0, 1.0 / 3.0])
    assert indices.tolist() == [1, 2]


def test_nearest_tanimoto_breaks_equal_maximum_ties_by_reference_order() -> None:
    query = np.array([[1, 1, 1, 0]], dtype=np.uint8)
    reference = np.array([[1, 1, 0, 0], [0, 1, 1, 0]], dtype=np.uint8)
    maxima, indices = _nearest_tanimoto(query, reference)
    assert np.allclose(maxima, [2.0 / 3.0])
    assert indices.tolist() == [0]


def test_diagnostic_rejects_noncanonical_g3_inputs_before_reading() -> None:
    with pytest.raises(AssertionError, match="canonical G3 input"):
        run_tanimoto_separation_diagnostic(
            "not-the-locked-folds.csv",
            "artifacts/folds/update_groups.csv",
            "artifacts/features/conventional.npz",
            "unused-rows.csv",
            "unused-summary.json",
            "unused-public.csv",
            "unused-public.md",
        )
