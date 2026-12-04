from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

from mammal_dili.gates import (
    FEATURE_PATHS,
    G3_PATH,
    G4_PATH,
    require_frozen_reporting_locks,
)
from mammal_dili.io import sha256_file, write_json


def _nearest_tanimoto(
    query_bits: np.ndarray,
    reference_bits: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """Return maximum binary Tanimoto similarity and deterministic nearest indices."""
    query = np.asarray(query_bits, dtype=np.int32)
    reference = np.asarray(reference_bits, dtype=np.int32)
    intersections = query @ reference.T
    unions = query.sum(axis=1, keepdims=True) + reference.sum(axis=1) - intersections
    similarities = np.divide(
        intersections,
        unions,
        out=np.zeros_like(intersections, dtype=float),
        where=unions > 0,
    )
    nearest_indices = similarities.argmax(axis=1)
    return similarities[np.arange(len(query)), nearest_indices], nearest_indices


def _summarise(frame: pd.DataFrame) -> dict[str, float | int]:
    values = frame["max_tanimoto_to_training"].to_numpy(float)
    return {
        "rows": len(frame),
        "unique_query_drugs": int(frame["drug_id"].nunique()),
        "mean": float(values.mean()),
        "standard_deviation": float(values.std(ddof=1)),
        "minimum": float(values.min()),
        "q25": float(np.quantile(values, 0.25)),
        "median": float(np.quantile(values, 0.50)),
        "q75": float(np.quantile(values, 0.75)),
        "q90": float(np.quantile(values, 0.90)),
        "q95": float(np.quantile(values, 0.95)),
        "maximum": float(values.max()),
        "proportion_ge_0_50": float((values >= 0.50).mean()),
        "proportion_ge_0_70": float((values >= 0.70).mean()),
        "proportion_ge_0_85": float((values >= 0.85).mean()),
        "proportion_equal_1": float(np.isclose(values, 1.0).mean()),
        "exact_fingerprint_rows": int(np.isclose(values, 1.0).sum()),
        "unique_exact_fingerprint_query_drugs": int(
            frame.loc[np.isclose(values, 1.0), "drug_id"].nunique()
        ),
        "query_rows_with_comparable_ring_scaffold_present_in_training": int(
            frame["comparable_ring_scaffold_present_in_training"].sum()
        ),
        "same_group_nearest_rows": int(frame["nearest_training_same_group"].sum()),
    }


def _markdown(summary: dict) -> str:
    development = summary["development_outer_test"]
    release = summary["release_era_transport"]
    return rf"""# Post-hoc outcome-free train--test Tanimoto diagnostic

Status: complete. This diagnostic was specified after the primary results were known. It uses only locked Morgan fingerprints, drug identifiers, chemical-group identifiers and outer-fold assignments; it does not read outcome labels, predictions or performance values.

For each query drug, the diagnostic calculates the maximum binary Tanimoto similarity to the corresponding training set. The development calculation is repeated for every drug in each of five outer-fold repeats ({development['rows']} query--repeat rows). The release-era calculation compares each of the {release['rows']} held-out added drugs with all 675 development drugs. This quantifies chemical proximity; it is not an external-validation claim and does not establish absence from MAMMAL pretraining.

| Population | Query rows | Mean | Median | Q90 | Q95 | Maximum | $\geq$0.50 | $\geq$0.70 | $\geq$0.85 | Exact fingerprint |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Development outer test versus its training fold | {development['rows']} | {development['mean']:.3f} | {development['median']:.3f} | {development['q90']:.3f} | {development['q95']:.3f} | {development['maximum']:.3f} | {development['proportion_ge_0_50']:.1%} | {development['proportion_ge_0_70']:.1%} | {development['proportion_ge_0_85']:.1%} | {development['proportion_equal_1']:.1%} |
| Release-era drugs versus all development drugs | {release['rows']} | {release['mean']:.3f} | {release['median']:.3f} | {release['q90']:.3f} | {release['q95']:.3f} | {release['maximum']:.3f} | {release['proportion_ge_0_50']:.1%} | {release['proportion_ge_0_70']:.1%} | {release['proportion_ge_0_85']:.1%} | {release['proportion_equal_1']:.1%} |

Across all 25 development outer splits, the number of chemical-group identifiers present in both training and test was **{summary['development_group_overlap_checks']['total_overlapping_groups']}**. A zero value confirms implementation of the locked group boundary; the Tanimoto distribution still shows how similar different groups can be.

The maximum development value of 1.000 comprises **{development['exact_fingerprint_rows']} query--repeat rows from {development['unique_exact_fingerprint_query_drugs']} unique query drugs**. These are collisions under the locked 2,048-bit Morgan representation across different group identifiers, not proof of identical curated parent structures. In the release-era cohort, **{release['query_rows_with_comparable_ring_scaffold_present_in_training']}/{release['rows']} drugs** had a ring-scaffold identifier also present in development, and the nearest training drug was in that same ring-scaffold for **{release['same_group_nearest_rows']}** rows. Acyclic clusters were built independently within each population and have local ordinal IDs, so their IDs are deliberately not compared across populations; acyclic proximity is represented only by the direct Tanimoto values. This reinforces that release-era transport is not scaffold-novel external validation.

Machine-readable row-level results and exact source hashes are recorded in the accompanying post-hoc artifact and manifest. No outcome column is present in that artifact.
"""


def run_tanimoto_separation_diagnostic(
    folds_path: str | Path,
    update_groups_path: str | Path,
    conventional_features_path: str | Path,
    row_output_path: str | Path,
    summary_output_path: str | Path,
    public_summary_csv_path: str | Path,
    public_markdown_path: str | Path,
) -> dict:
    """Quantify fold-wise chemical separation without reading outcome or prediction data."""
    canonical_paths = {
        "development_folds": FEATURE_PATHS["development_folds"],
        "update_groups": FEATURE_PATHS["update_groups"],
        "conventional": FEATURE_PATHS["conventional"],
    }
    supplied_paths = {
        "development_folds": Path(folds_path),
        "update_groups": Path(update_groups_path),
        "conventional": Path(conventional_features_path),
    }
    for name, expected in canonical_paths.items():
        if supplied_paths[name] != expected:
            raise AssertionError(f"Tanimoto diagnostic requires canonical G3 input: {expected}")
    g3, _ = require_frozen_reporting_locks()
    for name, path in canonical_paths.items():
        if g3["source_hashes"].get(name) != sha256_file(path):
            raise AssertionError(f"Tanimoto diagnostic G3 hash mismatch: {name}")

    fold_columns = [f"outer_fold_repeat_{repeat}" for repeat in range(5)]
    folds = pd.read_csv(folds_path, usecols=["drug_id", "scaffold_id", *fold_columns])
    update = pd.read_csv(update_groups_path, usecols=["drug_id", "scaffold_id"])

    with np.load(conventional_features_path) as arrays:
        feature_ids = arrays["drug_ids"].astype(str)
        morgan = arrays["morgan"].astype(np.uint8)
    if len(feature_ids) != len(set(feature_ids)):
        raise AssertionError("Conventional feature IDs are not unique")
    feature_index = {drug_id: index for index, drug_id in enumerate(feature_ids)}

    required_ids = set(folds["drug_id"].astype(str)) | set(update["drug_id"].astype(str))
    if not required_ids.issubset(feature_index):
        raise AssertionError("Fold or release-era drug is missing from conventional features")

    rows: list[dict] = []
    overlap_checks: list[dict] = []
    fold_base = folds[["drug_id", "scaffold_id"]].copy()
    fold_base["drug_id"] = fold_base["drug_id"].astype(str)
    for repeat, fold_column in enumerate(fold_columns):
        for outer_fold in sorted(folds[fold_column].astype(int).unique()):
            test = fold_base.loc[folds[fold_column].astype(int).eq(outer_fold)].sort_values("drug_id")
            train = fold_base.loc[~folds[fold_column].astype(int).eq(outer_fold)].sort_values("drug_id")
            overlapping_groups = set(test["scaffold_id"]) & set(train["scaffold_id"])
            overlap_checks.append(
                {
                    "repeat": repeat,
                    "outer_fold": int(outer_fold),
                    "overlapping_groups": len(overlapping_groups),
                }
            )
            query_indices = np.array([feature_index[value] for value in test["drug_id"]])
            reference_indices = np.array([feature_index[value] for value in train["drug_id"]])
            maxima, nearest = _nearest_tanimoto(morgan[query_indices], morgan[reference_indices])
            nearest_rows = train.iloc[nearest].reset_index(drop=True)
            for query_row, nearest_row, similarity in zip(
                test.itertuples(index=False),
                nearest_rows.itertuples(index=False),
                maxima,
                strict=True,
            ):
                rows.append(
                    {
                        "population": "development_outer_test",
                        "repeat": repeat,
                        "outer_fold": int(outer_fold),
                        "drug_id": query_row.drug_id,
                        "chemical_group_id": query_row.scaffold_id,
                        "nearest_training_drug_id": nearest_row.drug_id,
                        "nearest_training_group_id": nearest_row.scaffold_id,
                        "max_tanimoto_to_training": float(similarity),
                        "comparable_ring_scaffold_present_in_training": False,
                        "nearest_training_same_group": query_row.scaffold_id
                        == nearest_row.scaffold_id,
                    }
                )

    development_ids = fold_base["drug_id"].sort_values()
    release = update[["drug_id", "scaffold_id"]].copy().sort_values("drug_id")
    release["drug_id"] = release["drug_id"].astype(str)
    reference_indices = np.array([feature_index[value] for value in development_ids])
    query_indices = np.array([feature_index[value] for value in release["drug_id"]])
    maxima, nearest = _nearest_tanimoto(morgan[query_indices], morgan[reference_indices])
    development_reference = fold_base.set_index("drug_id").loc[development_ids].reset_index()
    development_ring_scaffolds = set(
        development_reference.loc[
            development_reference["scaffold_id"].str.startswith("scaffold:"), "scaffold_id"
        ]
    )
    nearest_rows = development_reference.iloc[nearest].reset_index(drop=True)
    for query_row, nearest_row, similarity in zip(
        release.itertuples(index=False), nearest_rows.itertuples(index=False), maxima, strict=True
    ):
        rows.append(
            {
                "population": "release_era_transport",
                "repeat": "",
                "outer_fold": "",
                "drug_id": query_row.drug_id,
                "chemical_group_id": query_row.scaffold_id,
                "nearest_training_drug_id": nearest_row.drug_id,
                "nearest_training_group_id": nearest_row.scaffold_id,
                "max_tanimoto_to_training": float(similarity),
                "comparable_ring_scaffold_present_in_training": (
                    query_row.scaffold_id.startswith("scaffold:")
                    and query_row.scaffold_id in development_ring_scaffolds
                ),
                "nearest_training_same_group": (
                    query_row.scaffold_id.startswith("scaffold:")
                    and query_row.scaffold_id == nearest_row.scaffold_id
                ),
            }
        )

    result = pd.DataFrame(rows)
    forbidden = {"outcome", "dili_category", "severity_class", "label_section"}
    if forbidden.intersection(result.columns):
        raise AssertionError("Outcome-bearing fields entered the Tanimoto diagnostic")
    development_result = result[result["population"].eq("development_outer_test")]
    release_result = result[result["population"].eq("release_era_transport")]
    if len(development_result) != len(folds) * len(fold_columns) or len(release_result) != len(update):
        raise AssertionError("Tanimoto diagnostic has incomplete query coverage")
    total_overlap = int(sum(item["overlapping_groups"] for item in overlap_checks))
    if total_overlap:
        raise AssertionError("A chemical group crosses a development train/test boundary")

    row_target = Path(row_output_path)
    row_target.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(row_target, index=False)
    summary = {
        "status": "COMPLETE_POST_HOC_OUTCOME_FREE_DIAGNOSTIC",
        "specified_after_primary_results": True,
        "outcome_fields_used": False,
        "fingerprint": "locked chirality-aware radius-2 2048-bit Morgan fingerprint",
        "development_outer_test": _summarise(development_result),
        "release_era_transport": _summarise(release_result),
        "development_by_repeat": {
            str(repeat): _summarise(frame)
            for repeat, frame in development_result.groupby("repeat", sort=True)
        },
        "development_group_overlap_checks": {
            "splits_checked": len(overlap_checks),
            "total_overlapping_groups": total_overlap,
            "details": overlap_checks,
        },
        "created_at_utc": datetime.now(UTC).isoformat(),
        "source_hashes": {
            str(Path(folds_path)): sha256_file(folds_path),
            str(Path(update_groups_path)): sha256_file(update_groups_path),
            str(Path(conventional_features_path)): sha256_file(conventional_features_path),
            str(G3_PATH): sha256_file(G3_PATH),
            str(G4_PATH): sha256_file(G4_PATH),
        },
        "row_output_sha256": sha256_file(row_target),
    }
    write_json(summary_output_path, summary)

    public_rows = []
    for population in ("development_outer_test", "release_era_transport"):
        public_rows.append({"population": population, **summary[population]})
    public_csv = Path(public_summary_csv_path)
    public_csv.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(public_rows).to_csv(public_csv, index=False)
    public_md = Path(public_markdown_path)
    public_md.parent.mkdir(parents=True, exist_ok=True)
    public_md.write_text(_markdown(summary), encoding="utf-8")
    summary["public_summary_csv_sha256"] = sha256_file(public_csv)
    summary["public_markdown_sha256"] = sha256_file(public_md)
    write_json(summary_output_path, summary)
    return summary
