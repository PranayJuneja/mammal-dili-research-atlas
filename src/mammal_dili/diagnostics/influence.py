from __future__ import annotations

import hashlib
import json
import warnings
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.exceptions import ConvergenceWarning
from sklearn.metrics import roc_auc_score

from mammal_dili.config import validate_config
from mammal_dili.gates import (
    FEATURE_PATHS,
    G3_PATH,
    G4_PATH,
    PREDICTION_PATHS,
    require_posthoc_analysis_locks,
)
from mammal_dili.io import sha256_file, write_json
from mammal_dili.modelling.nested_cv import (
    _inner_tune,
    _pipeline,
    _thresholds,
    load_feature_set,
)
from mammal_dili.statistics.estimate import _metrics

POSTHOC_PREDICTIONS = Path("artifacts/posthoc/largest_group_refit_predictions.csv")
POSTHOC_RESULT = Path("audit/posthoc/largest_group_influence.json")
POSTHOC_PUBLIC_CSV = Path("public/results/largest_group_influence_summary.csv")
POSTHOC_PUBLIC_MD = Path("public/results/largest_group_influence.md")
PRIMARY_RESULT = Path("artifacts/results/results.json")
ANALYSIS_CONFIG = Path("configs/analysis.yaml")


def _paired_group_bootstrap(
    predictions: pd.DataFrame,
    resamples: int,
    seed: int,
) -> tuple[float, list[float], list[float]]:
    repeat_metrics = []
    for (model, repeat), frame in predictions.groupby(["model", "repeat"]):
        repeat_metrics.append(
            {
                "model": model,
                "repeat": int(repeat),
                "auroc": float(roc_auc_score(frame["outcome"], frame["predicted_probability"])),
            }
        )
    paired = pd.DataFrame(repeat_metrics).pivot(index="repeat", columns="model", values="auroc")
    repeat_deltas = (paired["D"] - paired["B"]).to_numpy(float)
    point = float(repeat_deltas.mean())

    bd = predictions[predictions["model"].isin(["B", "D"])]
    group_ids = np.sort(bd["scaffold_id"].astype(str).unique())
    group_index = {group: index for index, group in enumerate(group_ids)}
    rng = np.random.default_rng(seed)
    bootstrap: list[float] = []
    for _ in range(resamples):
        sampled_indices = rng.integers(0, len(group_ids), size=len(group_ids))
        group_multiplicity = np.bincount(sampled_indices, minlength=len(group_ids))
        deltas = []
        for repeat in sorted(bd["repeat"].astype(int).unique()):
            repeat_data = bd[bd["repeat"].astype(int).eq(repeat)]
            values = {}
            for model in ("B", "D"):
                model_sample = repeat_data[repeat_data["model"].eq(model)]
                weights = np.array(
                    [group_multiplicity[group_index[group]] for group in model_sample["scaffold_id"]],
                    dtype=float,
                )
                y = model_sample["outcome"].to_numpy(int)
                if weights[y == 0].sum() > 0 and weights[y == 1].sum() > 0:
                    values[model] = roc_auc_score(
                        y,
                        model_sample["predicted_probability"].to_numpy(float),
                        sample_weight=weights,
                    )
            if set(values) == {"B", "D"}:
                deltas.append(float(values["D"] - values["B"]))
        if deltas:
            bootstrap.append(float(np.mean(deltas)))
    if len(bootstrap) != resamples:
        raise AssertionError("Largest-group post-hoc bootstrap did not complete every resample")
    return point, repeat_deltas.tolist(), bootstrap


def _estimate_posthoc(
    predictions: pd.DataFrame,
    config: dict,
    seed: int,
) -> dict:
    if set(predictions["model"]) != {"B", "D"}:
        raise AssertionError("Largest-group influence requires exactly Models B and D")
    paired = predictions.groupby(["drug_id", "repeat"])["model"].nunique()
    if not (paired == 2).all():
        raise AssertionError("Largest-group influence predictions are not paired")
    point, repeat_deltas, bootstrap = _paired_group_bootstrap(
        predictions, int(config["bootstrap_resamples"]), seed
    )
    lower, upper = np.percentile(bootstrap, [2.5, 97.5])
    model_metrics = {
        model: {
            metric: float(value)
            for metric, value in pd.DataFrame(
                [_metrics(frame) for _, frame in model_frame.groupby("repeat")]
            ).mean().items()
        }
        for model, model_frame in predictions.groupby("model")
    }
    return {
        "estimand": "mean repeat AUROC(D) - AUROC(B)",
        "delta_auroc": point,
        "ci95": [float(lower), float(upper)],
        "repeat_deltas": repeat_deltas,
        "bootstrap_successful_resamples": len(bootstrap),
        "bootstrap_seed": seed,
        "models": model_metrics,
        "convergence_warning_rows": int((predictions["convergence_warnings"] > 0).sum()),
        "bootstrap_values": bootstrap,
    }


def _markdown(result: dict) -> str:
    primary = result["locked_primary_reference"]
    refit = result["full_nested_cv_refit"]
    deletion = result["frozen_oof_conditional_deletion"]
    return rf"""# Post-hoc largest-group influence analysis

Status: complete. This analysis was specified after the primary result was known. The locked 675-drug analysis and its complete-group bootstrap remain primary and are not replaced or relabelled.

The largest development chemical group was `{result['excluded_group']['chemical_group_id']}` with **{result['excluded_group']['drugs']} drugs** ({result['excluded_group']['positive_outcomes']} concern-positive; {result['excluded_group']['negative_outcomes']} vNo). Excluding the complete group left **{result['remaining_population']['drugs']} drugs in {result['remaining_population']['chemical_groups']} groups**.

| Analysis | Model fitting | Drugs | $\Delta$AUROC D minus B | 95% complete-group bootstrap interval | Shift from locked primary |
|---|---|---:|---:|---:|---:|
| Locked primary reference | Original locked nested CV | {primary['drugs']} | {primary['delta_auroc']:+.3f} | {primary['ci95'][0]:+.3f} to {primary['ci95'][1]:+.3f} | -- |
| Largest-group full refit | Full five-repeat nested CV refit after group exclusion | {refit['drugs']} | {refit['delta_auroc']:+.3f} | {refit['ci95'][0]:+.3f} to {refit['ci95'][1]:+.3f} | {refit['shift_from_locked_primary']:+.3f} |
| Frozen-OOF conditional deletion | No refit; delete group from locked OOF evaluation only | {deletion['drugs']} | {deletion['delta_auroc']:+.3f} | {deletion['ci95'][0]:+.3f} to {deletion['ci95'][1]:+.3f} | {deletion['shift_from_locked_primary']:+.3f} |

The **full nested-CV refit** is the model-building influence analysis: removing the group changes both training data and held-out evaluation. The **frozen-OOF deletion** estimates only conditional evaluation-set contribution under the already fitted locked models; it must not be described as training or model-building influence.

Both sensitivity intervals use 2,000 complete-chemical-group resamples on the 606-drug post-hoc population with a deterministic post-hoc seed. They are sensitivity intervals, not replacements for the locked primary interval and not a comprehensive correction for model-selection or repeated-CV dependence.
"""


def run_largest_group_influence() -> dict:
    """Fully refit after removing the largest group and contrast with OOF deletion."""
    g3, g4 = require_posthoc_analysis_locks()
    canonical_hashes = {
        "development_folds": FEATURE_PATHS["development_folds"],
        "conventional": FEATURE_PATHS["conventional"],
        "mammal": FEATURE_PATHS["mammal"],
    }
    for name, path in canonical_hashes.items():
        if g3["source_hashes"].get(name) != sha256_file(path):
            raise AssertionError(f"Largest-group analysis G3 hash mismatch: {name}")
    primary_prediction = PREDICTION_PATHS["primary"]
    if g4["source_hashes"].get(str(primary_prediction)) != sha256_file(primary_prediction):
        raise AssertionError("Largest-group analysis primary prediction hash is not G4-locked")

    primary_manifest = json.loads(PRIMARY_RESULT.with_suffix(".manifest.json").read_text("utf-8"))
    if (
        primary_manifest.get("output_sha256") != sha256_file(PRIMARY_RESULT)
        or primary_manifest.get("g4_prediction_lock_sha256") != sha256_file(G4_PATH)
    ):
        raise AssertionError("Largest-group analysis primary-result lineage is stale")
    primary_result = json.loads(PRIMARY_RESULT.read_text(encoding="utf-8"))

    frame = pd.read_csv(FEATURE_PATHS["development_folds"])
    counts = frame["scaffold_id"].astype(str).value_counts()
    largest_size = int(counts.max())
    largest_groups = sorted(counts[counts.eq(largest_size)].index.astype(str))
    if largest_size != 69 or len(largest_groups) != 1:
        raise AssertionError("Expected one unique 69-drug largest development group")
    largest_group = largest_groups[0]
    excluded = frame[frame["scaffold_id"].astype(str).eq(largest_group)].copy()
    reduced = frame[~frame["scaffold_id"].astype(str).eq(largest_group)].copy().reset_index(drop=True)
    if len(reduced) != 606 or reduced["scaffold_id"].nunique() != 459:
        raise AssertionError("Largest-group exclusion must leave 606 drugs in 459 groups")

    config = validate_config(ANALYSIS_CONFIG)
    folds_config = validate_config("configs/folds.yaml")
    seeds = validate_config("configs/seeds.yaml")
    config = {
        **config,
        "inner_folds": int(folds_config["inner_folds"]),
        "classifier_seed": int(seeds["classifier"]),
    }
    fold_columns = [f"outer_fold_repeat_{repeat}" for repeat in range(5)]
    for column in fold_columns:
        by_fold = reduced.groupby(column)["outcome"].nunique()
        if len(by_fold) != 5 or not (by_fold == 2).all():
            raise AssertionError(f"Reduced post-hoc outer folds lose class support: {column}")

    drug_ids = reduced["drug_id"].astype(str).tolist()
    y = reduced["outcome"].astype(int).to_numpy()
    groups = reduced["scaffold_id"].astype(str).to_numpy()
    outputs: list[dict] = []
    tuning_log: list[dict] = []
    for model_name in ("B", "D"):
        feature_set = load_feature_set(
            model_name,
            drug_ids,
            FEATURE_PATHS["conventional"],
            FEATURE_PATHS["mammal"],
        )
        for repeat, fold_column in enumerate(fold_columns):
            for outer_fold in range(5):
                test_indices = np.flatnonzero(reduced[fold_column].to_numpy(int) == outer_fold)
                train_indices = np.flatnonzero(reduced[fold_column].to_numpy(int) != outer_fold)
                best_c, inner_oof, candidates = _inner_tune(
                    feature_set,
                    train_indices,
                    y,
                    groups,
                    config,
                    seed=int(seeds["inner_cv_base"]) + repeat * 10 + outer_fold,
                )
                youden, sensitivity = _thresholds(
                    y[train_indices], inner_oof, float(config["sensitivity_target"])
                )
                pipeline = _pipeline(feature_set, best_c, config)
                with warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter("always", ConvergenceWarning)
                    pipeline.fit(feature_set.values[train_indices], y[train_indices])
                    convergence = sum(
                        issubclass(item.category, ConvergenceWarning) for item in caught
                    )
                probabilities = pipeline.predict_proba(feature_set.values[test_indices])[:, 1]
                for index, probability in zip(test_indices, probabilities, strict=True):
                    outputs.append(
                        {
                            "drug_id": drug_ids[index],
                            "outcome": int(y[index]),
                            "scaffold_id": groups[index],
                            "model": model_name,
                            "repeat": repeat,
                            "outer_fold": outer_fold,
                            "predicted_probability": float(probability),
                            "selected_c": best_c,
                            "youden_threshold": youden,
                            "sensitivity_threshold": sensitivity,
                            "convergence_warnings": convergence,
                        }
                    )
                tuning_log.append(
                    {
                        "model": model_name,
                        "repeat": repeat,
                        "outer_fold": outer_fold,
                        "selected_c": best_c,
                        "candidates": candidates,
                    }
                )

    refit_predictions = pd.DataFrame(outputs)
    if len(refit_predictions) != 606 * 5 * 2 or len(tuning_log) != 2 * 5 * 5:
        raise AssertionError("Largest-group full-refit coverage is incomplete")
    POSTHOC_PREDICTIONS.parent.mkdir(parents=True, exist_ok=True)
    refit_predictions.to_csv(POSTHOC_PREDICTIONS, index=False)
    tuning_path = POSTHOC_PREDICTIONS.with_suffix(".tuning.json")
    write_json(tuning_path, tuning_log)

    original_predictions = pd.read_csv(primary_prediction)
    conditional_predictions = original_predictions[
        original_predictions["model"].isin(["B", "D"])
        & ~original_predictions["drug_id"].astype(str).isin(set(excluded["drug_id"].astype(str)))
    ].copy()
    if len(conditional_predictions) != 606 * 5 * 2:
        raise AssertionError("Frozen-OOF conditional deletion coverage is incomplete")

    posthoc_seed = int(config["bootstrap_seed"]) + largest_size
    full_refit = _estimate_posthoc(refit_predictions, config, posthoc_seed)
    conditional = _estimate_posthoc(conditional_predictions, config, posthoc_seed)
    primary = primary_result["primary"]
    primary_delta = float(primary["delta_auroc"])
    for estimate in (full_refit, conditional):
        estimate["drugs"] = 606
        estimate["chemical_groups"] = 459
        estimate["shift_from_locked_primary"] = float(estimate["delta_auroc"] - primary_delta)

    refit_bootstrap = np.asarray(full_refit.pop("bootstrap_values"), dtype=np.float64)
    conditional_bootstrap = np.asarray(conditional.pop("bootstrap_values"), dtype=np.float64)
    refit_bootstrap_path = POSTHOC_PREDICTIONS.with_name("largest_group_refit_bootstrap.npy")
    deletion_bootstrap_path = POSTHOC_PREDICTIONS.with_name(
        "largest_group_conditional_deletion_bootstrap.npy"
    )
    np.save(refit_bootstrap_path, refit_bootstrap)
    np.save(deletion_bootstrap_path, conditional_bootstrap)

    result = {
        "status": "COMPLETE_POST_HOC_LARGEST_GROUP_INFLUENCE",
        "specified_after_primary_results": True,
        "locked_primary_preserved": True,
        "excluded_group": {
            "chemical_group_id": largest_group,
            "drugs": largest_size,
            "positive_outcomes": int(excluded["outcome"].sum()),
            "negative_outcomes": int((1 - excluded["outcome"].astype(int)).sum()),
            "drug_ids_sha256": hashlib.sha256(
                "\n".join(sorted(excluded["drug_id"].astype(str))).encode("utf-8")
            ).hexdigest(),
        },
        "remaining_population": {"drugs": 606, "chemical_groups": 459},
        "locked_primary_reference": {
            "drugs": 675,
            "delta_auroc": primary_delta,
            "ci95": [float(value) for value in primary["ci95"]],
        },
        "full_nested_cv_refit": full_refit,
        "frozen_oof_conditional_deletion": conditional,
        "scope_note": (
            "Full refit measures model-building plus evaluation influence after excluding the complete "
            "69-drug group. Frozen-OOF deletion measures conditional evaluation contribution only."
        ),
        "created_at_utc": datetime.now(UTC).isoformat(),
        "source_hashes": {
            str(path): sha256_file(path)
            for path in [
                FEATURE_PATHS["development_folds"],
                FEATURE_PATHS["conventional"],
                FEATURE_PATHS["mammal"],
                primary_prediction,
                PRIMARY_RESULT,
                ANALYSIS_CONFIG,
                G3_PATH,
                G4_PATH,
            ]
        },
        "artifact_hashes": {
            str(POSTHOC_PREDICTIONS): sha256_file(POSTHOC_PREDICTIONS),
            str(tuning_path): sha256_file(tuning_path),
            str(refit_bootstrap_path): sha256_file(refit_bootstrap_path),
            str(deletion_bootstrap_path): sha256_file(deletion_bootstrap_path),
        },
    }
    write_json(POSTHOC_RESULT, result)

    public_rows = []
    for label, estimate in (
        ("locked_primary_reference", result["locked_primary_reference"]),
        ("full_nested_cv_refit", full_refit),
        ("frozen_oof_conditional_deletion", conditional),
    ):
        public_rows.append(
            {
                "analysis": label,
                "drugs": estimate["drugs"],
                "delta_auroc": estimate["delta_auroc"],
                "ci95_lower": estimate["ci95"][0],
                "ci95_upper": estimate["ci95"][1],
                "shift_from_locked_primary": estimate.get("shift_from_locked_primary", 0.0),
            }
        )
    pd.DataFrame(public_rows).to_csv(POSTHOC_PUBLIC_CSV, index=False)
    POSTHOC_PUBLIC_MD.write_text(_markdown(result), encoding="utf-8")
    result["public_hashes"] = {
        str(POSTHOC_PUBLIC_CSV): sha256_file(POSTHOC_PUBLIC_CSV),
        str(POSTHOC_PUBLIC_MD): sha256_file(POSTHOC_PUBLIC_MD),
    }
    write_json(POSTHOC_RESULT, result)
    return result
