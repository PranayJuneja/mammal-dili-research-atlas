import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from mammal_dili.diagnostics.influence import _paired_group_bootstrap


def test_paired_group_bootstrap_preserves_models_and_repeats() -> None:
    rows = []
    for repeat in (0, 1):
        for drug_id, group, outcome, b_probability, d_probability in (
            ("D1", "G1", 0, 0.1, 0.9),
            ("D2", "G1", 1, 0.8, 0.8),
            ("D3", "G2", 0, 0.3, 0.4),
            ("D4", "G2", 1, 0.7, 0.6),
        ):
            for model, probability in (("B", b_probability), ("D", d_probability)):
                rows.append(
                    {
                        "drug_id": drug_id,
                        "scaffold_id": group,
                        "outcome": outcome,
                        "model": model,
                        "repeat": repeat,
                        "predicted_probability": probability,
                    }
                )
    point, repeat_deltas, bootstrap = _paired_group_bootstrap(
        pd.DataFrame(rows), resamples=20, seed=123
    )
    frame = pd.DataFrame(rows)
    assert repeat_deltas == [point, point]
    assert len(bootstrap) == 20

    groups = np.sort(frame["scaffold_id"].unique())
    rng = np.random.default_rng(123)
    physical_duplication = []
    for _ in range(20):
        sampled = groups[rng.integers(0, len(groups), size=len(groups))]
        sample = pd.concat(
            [frame[frame["scaffold_id"].eq(group)] for group in sampled],
            ignore_index=True,
        )
        per_repeat = []
        for repeat in (0, 1):
            values = {
                model: roc_auc_score(model_frame["outcome"], model_frame["predicted_probability"])
                for model, model_frame in sample[sample["repeat"].eq(repeat)].groupby("model")
            }
            per_repeat.append(values["D"] - values["B"])
        physical_duplication.append(float(np.mean(per_repeat)))
    assert np.allclose(bootstrap, physical_duplication)
