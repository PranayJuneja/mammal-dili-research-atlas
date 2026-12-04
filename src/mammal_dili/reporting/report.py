from __future__ import annotations

import csv
import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.metrics import precision_recall_curve, roc_curve

from mammal_dili.gates import (
    G3_PATH,
    G4_PATH,
    PREDICTION_PATHS,
    require_frozen_reporting_locks,
)
from mammal_dili.io import sha256_file, write_json
from mammal_dili.lock import LOCK_PATH

RESULT_PATHS = {
    "primary": Path("artifacts/results/results.json"),
    "update_transport": Path("artifacts/results/update_results.json"),
    "vmost_vs_vno": Path("artifacts/results/vmost_vno_results.json"),
    "stratified_random": Path("artifacts/results/random_split_results.json"),
    "class_balanced": Path("artifacts/results/balanced_results.json"),
}

SITE_DOWNLOAD_FILES = (
    "research_report.md",
    "plain_language_summary.md",
    "tripod_ai_applicability.md",
    "tripod_ai_checklist.csv",
    "presentation_outline.md",
    "kuhs_submission_protocol.md",
    "primary_effect.svg",
    "repeat_stability.svg",
    "model_performance.csv",
    "model_metric_uncertainty.csv",
    "sensitivity_analyses.csv",
    "important_false_negatives.csv",
    "research_summary.json",
    "report_manifest.json",
)

REPORT_COMPANION_FILES = (frozenset(SITE_DOWNLOAD_FILES) - {"report_manifest.json"}) | {
    "calibration.csv",
    "cohort_scaffold_summary.csv",
    "kuhs_word_counts.json",
    "precision_recall_curves.csv",
    "repeat_stability.csv",
    "roc_curves.csv",
    "study_flow.json",
}

PUBLIC_ADDENDUM_FILES = (
    "final_reporting_addendum.md",
    "largest_group_influence.md",
    "largest_group_influence_summary.csv",
    "tanimoto_separation.md",
    "tanimoto_separation_summary.csv",
    "tripod_ai_resolution_addendum.csv",
)

TRIPOD_AI_RESOLUTION = Path("public/results/tripod_ai_resolution_addendum.csv")
TRIPOD_AI_ITEM_IDS = (
    "1", "2", "3a", "3b", "3c", "4", "5a", "5b", "6a", "6b", "6c", "7",
    "8a", "8b", "8c", "9a", "9b", "9c", "10", "11", "12a", "12b", "12c",
    "12d", "12e", "12f", "12g", "13", "14", "15", "16", "17", "18a", "18b",
    "18c", "18d", "18e", "18f", "19", "20a", "20b", "20c", "21", "22", "23a",
    "23b", "24", "25", "26", "27a", "27b", "27c",
)


def _publish_site_bundle(report_directory: Path, public_directory: Path) -> dict[str, str]:
    sources = {name: report_directory / name for name in SITE_DOWNLOAD_FILES}
    addenda = {name: public_directory / name for name in PUBLIC_ADDENDUM_FILES}
    for path in (*sources.values(), *addenda.values()):
        if not path.is_file():
            raise AssertionError(f"Required public report file is missing: {path}")

    public_directory.mkdir(parents=True, exist_ok=True)
    for name, source in sources.items():
        shutil.copyfile(source, public_directory / name)
    published = {name: sha256_file(public_directory / name) for name in (*sources, *addenda)}
    write_json(public_directory / "download_manifest.json", {"files": published})
    return published


def _load_json(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _primary_svg(primary: dict) -> str:
    estimate = float(primary["delta_auroc"])
    lower, upper = (float(value) for value in primary["ci95"])
    x_min = min(-0.10, lower - 0.01)
    x_max = max(0.10, upper + 0.01)

    def x(value: float) -> float:
        return 90 + (value - x_min) / (x_max - x_min) * 760

    ticks = np.linspace(x_min, x_max, 9)
    tick_markup = "".join(
        f'<line x1="{x(value):.2f}" y1="172" x2="{x(value):.2f}" y2="180" />'
        f'<text x="{x(value):.2f}" y="202" text-anchor="middle">{value:+.2f}</text>'
        for value in ticks
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="940" height="270" viewBox="0 0 940 270" role="img" aria-labelledby="title desc">
<title id="title">Primary paired change in AUROC</title>
<desc id="desc">Estimate {estimate:+.4f}, 95 percent confidence interval {lower:+.4f} to {upper:+.4f}, practical benchmark plus 0.03.</desc>
<rect width="940" height="270" rx="24" fill="#f4f8f7" />
<text x="54" y="52" fill="#102b35" font-family="sans-serif" font-size="20" font-weight="700">Incremental value of frozen mean-pooled MAMMAL</text>
<text x="54" y="80" fill="#587078" font-family="sans-serif" font-size="14">Paired Model D minus Model B AUROC · repeated scaffold-grouped validation</text>
<g stroke="#9db2b6" fill="#587078" font-family="monospace" font-size="12">
<line x1="90" y1="172" x2="850" y2="172" />{tick_markup}</g>
<line x1="{x(0):.2f}" y1="108" x2="{x(0):.2f}" y2="172" stroke="#36505a" stroke-width="2" />
<line x1="{x(0.03):.2f}" y1="102" x2="{x(0.03):.2f}" y2="172" stroke="#d18b28" stroke-width="2" stroke-dasharray="5 5" />
<text x="{x(0.03):.2f}" y="94" text-anchor="middle" fill="#9a6118" font-family="sans-serif" font-size="12">+0.03 benchmark</text>
<line x1="{x(lower):.2f}" y1="136" x2="{x(upper):.2f}" y2="136" stroke="#167f87" stroke-width="8" stroke-linecap="round" />
<line x1="{x(lower):.2f}" y1="124" x2="{x(lower):.2f}" y2="148" stroke="#167f87" stroke-width="3" />
<line x1="{x(upper):.2f}" y1="124" x2="{x(upper):.2f}" y2="148" stroke="#167f87" stroke-width="3" />
<circle cx="{x(estimate):.2f}" cy="136" r="10" fill="#ef7e65" stroke="#fff" stroke-width="3" />
<text x="470" y="242" text-anchor="middle" fill="#102b35" font-family="sans-serif" font-size="14" font-weight="700">ΔAUROC {estimate:+.3f} (95% CI {lower:+.3f} to {upper:+.3f})</text>
</svg>"""


def _curve_data(predictions: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    roc_rows = []
    pr_rows = []
    calibration_rows = []
    for (model, repeat), frame in predictions.groupby(["model", "repeat"]):
        y = frame["outcome"].to_numpy(dtype=int)
        probability = frame["predicted_probability"].to_numpy(dtype=float)
        false_positive, true_positive, _ = roc_curve(y, probability)
        precision, recall, _ = precision_recall_curve(y, probability)
        for index, (fpr, tpr) in enumerate(zip(false_positive, true_positive, strict=True)):
            roc_rows.append(
                {"model": model, "repeat": repeat, "point": index, "fpr": fpr, "tpr": tpr}
            )
        for index, (precision_value, recall_value) in enumerate(
            zip(precision, recall, strict=True)
        ):
            pr_rows.append(
                {
                    "model": model,
                    "repeat": repeat,
                    "point": index,
                    "precision": precision_value,
                    "recall": recall_value,
                }
            )
        observed, predicted = calibration_curve(y, probability, n_bins=10, strategy="quantile")
        for index, (observed_value, predicted_value) in enumerate(
            zip(observed, predicted, strict=True)
        ):
            calibration_rows.append(
                {
                    "model": model,
                    "repeat": repeat,
                    "bin": index,
                    "mean_predicted": predicted_value,
                    "observed_fraction": observed_value,
                }
            )
    return pd.DataFrame(roc_rows), pd.DataFrame(pr_rows), pd.DataFrame(calibration_rows)


def _important_false_negatives(predictions: pd.DataFrame, cohort: pd.DataFrame) -> pd.DataFrame:
    important = predictions[predictions["dili_category"].str.startswith("vMost")].copy()
    important["classified_negative"] = (
        important["predicted_probability"] < important["youden_threshold"]
    )
    important["below_sensitivity_threshold"] = (
        important["predicted_probability"] < important["sensitivity_threshold"]
    )
    summary = (
        important.groupby(
            ["drug_id", "compound_name_source", "dili_category", "scaffold_id", "model"], as_index=False
        )
        .agg(
            mean_probability=("predicted_probability", "mean"),
            minimum_probability=("predicted_probability", "min"),
            negative_repeats=("classified_negative", "sum"),
            sensitivity_negative_repeats=("below_sensitivity_threshold", "sum"),
            repeats=("repeat", "nunique"),
            mean_youden_threshold=("youden_threshold", "mean"),
            mean_sensitivity_threshold=("sensitivity_threshold", "mean"),
            convergence_warnings=("convergence_warnings", "sum"),
        )
    )
    summary["youden_false_negative_persistence"] = summary["negative_repeats"] / summary["repeats"]
    summary["sensitivity_false_negative_persistence"] = summary["sensitivity_negative_repeats"] / summary["repeats"]
    curation_columns = [
        "drug_id", "curation_flags", "review_status", "resolution_method",
        "identity_adjudication", "active_moiety_adjudication",
    ]
    summary = summary.merge(
        cohort[curation_columns], on="drug_id", how="left", validate="many_to_one", indicator=True
    )
    if (summary.pop("_merge") != "both").any():
        raise AssertionError("A vMost prediction lacks its frozen curation record")
    summary["curation_flags"] = summary["curation_flags"].fillna("").replace("", "none")
    summary["active_moiety_adjudication"] = (
        summary["active_moiety_adjudication"].fillna("").replace("", "not applicable")
    )
    summary["training_context"] = (
        "Out-of-fold prediction for a molecule and chemical group excluded from that fit."
    )
    summary["therapeutic_class"] = (
        "Not available in the locked DILIrank source; no post hoc class was inferred."
    )
    return summary[summary["negative_repeats"] > 0].sort_values(
        ["negative_repeats", "mean_probability"], ascending=[False, True]
    )


def _repeat_stability_svg(repeat_metrics: pd.DataFrame) -> str:
    rows = repeat_metrics[repeat_metrics["model"].isin(["B", "D"])]
    values = rows["auroc"].to_numpy(float)
    low, high = min(values) - 0.02, max(values) + 0.02
    def x(value: float) -> float:
        return 110 + (value - low) / max(high - low, 1e-9) * 710
    marks = []
    for model, y, colour in [("B", 95, "#365f91"), ("D", 155, "#e77961")]:
        subset = rows[rows["model"] == model].sort_values("repeat")
        marks.append(f'<text x="55" y="{y + 5}" font-family="sans-serif" font-weight="700">{model}</text>')
        marks.extend(
            f'<circle cx="{x(float(row.auroc)):.2f}" cy="{y}" r="7" fill="{colour}"><title>Repeat {int(row.repeat) + 1}: {float(row.auroc):.4f}</title></circle>'
            for row in subset.itertuples()
        )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="230" viewBox="0 0 880 230" role="img" aria-label="Repeat-level AUROC stability for models B and D">
<rect width="880" height="230" rx="22" fill="#f4f8f7"/><text x="44" y="42" font-family="sans-serif" font-size="18" font-weight="700" fill="#102b35">Repeat-level AUROC stability</text>
<line x1="110" y1="190" x2="820" y2="190" stroke="#9db2b6"/><text x="110" y="215" font-family="monospace" font-size="11">{low:.3f}</text><text x="820" y="215" text-anchor="end" font-family="monospace" font-size="11">{high:.3f}</text>{''.join(marks)}</svg>'''


def _validate_result_lineage(result_path: str | Path, prediction_key: str) -> dict:
    target = Path(result_path)
    if target != RESULT_PATHS[prediction_key]:
        raise AssertionError(f"Report requires the frozen {prediction_key} result path")
    manifest_path = target.with_suffix(".manifest.json")
    manifest = _load_json(manifest_path)
    if manifest.get("analysis_key") != prediction_key:
        raise AssertionError(f"Result manifest analysis does not match {prediction_key}: {target}")
    if manifest.get("output_sha256") != sha256_file(target):
        raise AssertionError(f"Stale result manifest: {target}")
    if manifest.get("prediction_sha256") != sha256_file(PREDICTION_PATHS[prediction_key]):
        raise AssertionError(f"Result is not bound to current {prediction_key} predictions")
    if manifest.get("g4_prediction_lock_sha256") != sha256_file(G4_PATH):
        raise AssertionError(f"Result was not produced from the accepted G4 lock: {target}")
    bootstrap_path = target.with_name(f"{target.stem}.bootstrap_delta_auroc.npy")
    if manifest.get("bootstrap_sha256") != sha256_file(bootstrap_path):
        raise AssertionError(f"Result bootstrap companion is stale: {target}")
    if prediction_key != "update_transport":
        repeat_metrics_path = target.with_name(f"{target.stem}.repeat_metrics.csv")
        if manifest.get("repeat_metrics_sha256") != sha256_file(repeat_metrics_path):
            raise AssertionError(f"Result repeat-metrics companion is stale: {target}")
    result = _load_json(target)
    provenance = result["provenance"]
    for key, path in (
        ("protocol_lock_sha256", LOCK_PATH),
        ("g3_feature_lock_sha256", G3_PATH),
        ("g4_prediction_lock_sha256", G4_PATH),
        ("prediction_sha256", PREDICTION_PATHS[prediction_key]),
        ("prediction_manifest_sha256", PREDICTION_PATHS[prediction_key].with_suffix(".manifest.json")),
        ("config_file_sha256", Path("configs/analysis.yaml")),
    ):
        if provenance.get(key) != sha256_file(path):
            raise AssertionError(f"Result {key} provenance is stale: {target}")
    return result


def _paper_markdown(summary: dict) -> str:
    primary = summary["primary"]
    lower, upper = primary["ci95"]
    model_rows = "\n".join(
        f"| {model} | {values['auroc']:.3f} ({summary['model_repeat_uncertainty'][model]['auroc']['repeat_sd']:.3f}) | {values['pr_auroc']:.3f} | "
        f"{values['brier']:.3f} | {values['calibration_intercept']:.3f} | "
        f"{values['calibration_slope']:.3f} |"
        for model, values in summary["models"].items()
    )
    update = summary["update_transport"]["paired_delta_auroc"]
    update_lower, update_upper = update["ci95"]
    robustness_rows = "\n".join(
        f"| {name.replace('_', ' ')} | {result['primary']['delta_auroc']:+.3f} | "
        f"{result['primary']['ci95'][0]:+.3f} to {result['primary']['ci95'][1]:+.3f} |"
        for name, result in summary["robustness"].items()
    )
    return f"""# Incremental value of a frozen mean-pooled MAMMAL representation for DILIrank 2.0: a scaffold-grouped negative benchmark

## Abstract

**Objective.** To determine whether one pre-specified frozen 768-dimensional, final-layer, all-attended-token mean-pooled MAMMAL representation adds discrimination beyond physicochemical descriptors and a chirality-aware Morgan fingerprint for drug-level DILIrank 2.0 concern classification.

**Design.** Repeated nested scaffold-grouped validation with a common L2-regularised logistic-regression learner. Model B used descriptors plus Morgan bits; Model D added the frozen mean-pooled 768-dimensional MAMMAL vector. The primary estimand was mean repeat-level `AUROC(D) - AUROC(B)`, with a 95% interval from 2,000 complete-scaffold bootstrap resamples and a pre-specified +0.03 practical benchmark.

**Data.** Of {summary['flow']['dilirank_records']:,} DILIrank 2.0 records, {summary['flow']['non_ambiguous_records_considered']:,} non-ambiguous records underwent rule-based structural curation; {summary['flow']['eligible_drugs']:,} were eligible. The primary development cohort contained {summary['flow']['development_drugs']:,} original-list drugs and the untouched transport cohort contained {summary['flow']['update_drugs']:,} added drugs.

**Results.** Adding the frozen mean-pooled MAMMAL representation changed AUROC by **{primary['delta_auroc']:+.3f}** (95% CI **{lower:+.3f} to {upper:+.3f}**). {primary['interpretation']} In the untouched release-era cohort, the paired AUROC change was {update['estimate']:+.3f} (95% CI {update_lower:+.3f} to {update_upper:+.3f}); this is exploratory transport evidence.

**Conclusion.** {primary['interpretation']} This conclusion applies only to the frozen checkpoint, prompt, mean-pooling rule, eligible drug-level cohort, conventional comparator, learner, and validation procedure studied here. The experiment did not test MAMMAL's published task-specific fine-tuning regime. It is not a patient-risk estimate or clinical recommendation.

## Research question and estimand

The study asks an incremental question: does one frozen mean-pooled MAMMAL representation [3] improve ranking performance when added to a strong conventional molecular baseline? Models B and D shared the drugs, folds, preprocessing rules, tuning grid, threshold-selection rules, and classifier family. Each model learned its own preprocessing parameters, regularisation, and thresholds within training partitions. The only intended difference was the MAMMAL block. The primary point estimate is the arithmetic mean of five paired repeat-level AUROC differences.

## Methods

### Cohort and outcome

DILIrank 2.0 categories [1,2] `vMost` and `vLess` were coded positive and `vNo` negative. Ambiguous labels were excluded before structural review. Names were mapped to PubChem candidates [4], active moieties were adjudicated, parent structures were standardised while preserving justified stereochemistry, unsupported biologics/complexes/mixtures were excluded, and duplicate parents were resolved before grouping. G3 checked the frozen cohort and its artifact lineage. The row-level curation records retain the pending independent-review flag, and completed outcome-blinded review of all rows has not been documented.

### Representations

- Model A: pre-specified physicochemical descriptors.
- Model B: descriptors plus 2,048 radius-2 chirality-aware Morgan bits [5].
- Model C: frozen mean-pooled MAMMAL representation alone [3].
- Model D: descriptors, Morgan bits, and the frozen mean-pooled MAMMAL representation [3,5].

MAMMAL weights were never updated using DILI labels. The checkpoint, revision, tokenizer bytes, checkpoint-native molecule syntax, final encoder state, attention-mask-aware mean pooling, L2 normalisation, maximum length, failure rules, and CPU execution were frozen after an outcome-blind 20-structure pilot. This investigator-defined frozen probe is not MAMMAL's published endpoint-specific fine-tuning regime.

### Validation and analysis

Bemis-Murcko scaffolds [6] defined groups for ring-containing structures. Acyclic structures were similarity-clustered. Five outer folds were repeated five times. Preprocessing, regularisation selection, and threshold selection used training data only. The 300 release-era additions were outside development. The {summary['flow']['update_drugs']:,} eligible additions were evaluated once after the development pipeline was fixed. The primary 95% percentile interval used 2,000 complete-group resamples of the frozen paired out-of-fold predictions, preserving chemical clustering and model pairing. It is conditional on those predictions and does not propagate the uncertainty from rerunning preprocessing, tuning, or fitting, or fully account for dependence between cross-validation folds and repeats.

## Results

### Study flow

- DILIrank 2.0 records: {summary['flow']['dilirank_records']:,}
- Non-ambiguous records structurally considered: {summary['flow']['non_ambiguous_records_considered']:,}
- Eligible / excluded: {summary['flow']['eligible_drugs']:,} / {summary['flow']['excluded_drugs']:,}
- Chemical groups: {summary['flow']['scaffold_groups']:,} across all eligible drugs; {summary['flow']['development_groups']:,} constructed independently in development and {summary['flow']['update_groups']:,} constructed separately in the update cohort
- Development / untouched release-era drugs: {summary['flow']['development_drugs']:,} / {summary['flow']['update_drugs']:,}

### Model performance

| Model | AUROC mean (repeat SD) | Average precision (AP) | Brier | Calibration intercept | Calibration slope |
|---|---:|---:|---:|---:|---:|
{model_rows}

The machine-readable legacy field `pr_auroc` contains scikit-learn average precision. AP is a recall-increment-weighted precision sum and is not trapezoidal precision-recall curve area.

### Primary answer

The paired change was **{primary['delta_auroc']:+.3f}** (95% CI **{lower:+.3f} to {upper:+.3f}**) against the pre-specified practical benchmark of +{primary['practical_gain_benchmark']:.2f}. **{primary['interpretation']}** Repeat-specific differences were {', '.join(f'{value:+.3f}' for value in primary['repeat_deltas'])}.

The pre-performance precision simulation on the final development group vector had minimum empirical coverage {summary['precision_diagnostics']['minimum_empirical_coverage']:.3f}, maximum mean interval width {summary['precision_diagnostics']['maximum_mean_ci_width']:.3f}, and maximum 100-versus-2,000-resample endpoint shift {summary['precision_diagnostics']['maximum_endpoint_shift_100_to_2000']:.3f}. The coverage check used {summary['precision_diagnostics']['coverage_experiments_per_scenario']} simulations per scenario and {summary['precision_diagnostics']['coverage_bootstrap_resamples']} resamples per simulated dataset. Its minimum empirical coverage motivates caution about nominal 95% coverage. The frozen estimator was unchanged.

### Transport and error review

The untouched added-drug cohort estimate was {update['estimate']:+.3f} (95% CI {update_lower:+.3f} to {update_upper:+.3f}). The machine-readable error table contains {summary['important_false_negative_rows']} model-drug rows representing {summary['important_false_negative_drugs']} distinct `vMost` drugs. A row is included when that drug fell below the model's training-derived Youden threshold in at least one repeat. Within these rows, the table also shows persistence at the training-derived sensitivity-prioritised threshold.

### Pre-specified robustness analyses

| Analysis | D-minus-B AUROC | 95% CI |
|---|---:|---:|
{robustness_rows}

The random-split analysis is explicitly optimistic and cannot replace scaffold-grouped validation. The `vMost`-versus-`vNo` and class-balanced analyses are sensitivity checks; none redefines the primary estimand.

Across the primary fits, {summary['convergence']['primary']['warning_count']} convergence warnings were recorded. All are retained and disclosed; no prediction is silently removed. Repeat-level metric ranges and standard deviations, the cohort/scaffold table, sensitivity table, and both false-negative persistence definitions are provided as machine-readable companion files.

## Interpretation

{primary['interpretation']} The result should be interpreted jointly with precision-recall performance, probability error, calibration, sensitivity/specificity, transport behavior, and important false negatives. A positive AUROC difference does not establish clinical utility; an interval crossing zero does not prove equivalence; and an upper interval below +0.03 addresses only the pre-specified size of improvement under this design.

## Limitations

The outcome is a curated drug-level concern category, not individual patient injury. Molecular structure omits dose, exposure, metabolism, immune mechanisms, genetics, comorbidity, and co-medication. Labels are imperfect regulatory/evidentiary constructs. Scaffold separation limits downstream analogue leakage but cannot establish whether a pretrained foundation model encountered study molecules. Results concern one frozen mean-pooled representation recipe and one conventional learner, not MAMMAL's task-specific fine-tuning regime or the full MAMMAL family. The source contains no person-level sociodemographic attributes, so clinical subgroup fairness cannot be assessed.

## Future research

Future work should evaluate independently curated drug sets, representation recipes fixed without outcome feedback, exposure and host-context features, and—before any clinical claim—patient-level cohorts with explicit fairness and clinical-utility assessment. The current benchmark is not implementation-ready.

## Reporting completeness

The companion `tripod_ai_applicability.md` and `tripod_ai_checklist.csv` map all 52 TRIPOD+AI subitems [7]. The accompanying `final_reporting_addendum.md` and `tripod_ai_resolution_addendum.csv` document the latest dispositions. Exact IEC amendment wording remains pending verification against signed records. The historical G5 verdict covers only the report and download manifests identified by SHA-256 in `audit/gates/g5-validator.md`, including the independently replayed locked estimates. The regenerated report bundle requires review against its current manifests.

## Scope statement

This study evaluates drug-level prediction of curated DILI concern within DILIrank 2.0. It does not estimate an individual patient's probability of liver injury, establish drug-specific causality, recommend prescribing decisions, or replace laboratory, clinical, pharmacovigilance, or regulatory assessment.

## References

1. Olubamiwa AO, Qu Y, Connor S, Tong W, Li D, Chen M. DILIrank 2.0: an updated and expanded database for drug-induced liver injury risk based on FDA labeling and a literature review. Drug Discov Today. 2025;30(11):104485. doi:10.1016/j.drudis.2025.104485.
2. US Food and Drug Administration. Drug-Induced Liver Injury Rank (DILIrank) 2.0 Dataset. Available from: https://www.fda.gov/science-research/liver-toxicity-knowledge-base-ltkb/drug-induced-liver-injury-rank-dilirank-20-dataset. Accessed 2026 Aug 12.
3. Shoshan Y, Raboh M, Ozery-Flato M, Ratner V, Golts A, Weber JK, et al. MAMMAL—Molecular Aligned Multi-Modal Architecture and Language for biomedical discovery. npj Drug Discov. 2026;3:14. doi:10.1038/s44386-026-00047-4.
4. Kim S, Chen J, Cheng T, Gindulyte A, He J, He S, et al. PubChem 2023 update. Nucleic Acids Res. 2023;51(D1):D1373–D1380. doi:10.1093/nar/gkac956.
5. Rogers D, Hahn M. Extended-connectivity fingerprints. J Chem Inf Model. 2010;50(5):742–754. doi:10.1021/ci100050t.
6. Bemis GW, Murcko MA. The properties of known drugs. 1. Molecular frameworks. J Med Chem. 1996;39(15):2887–2893. doi:10.1021/jm9602928.
7. Collins GS, Moons KGM, Dhiman P, Riley RD, Beam AL, Van Calster B, et al. TRIPOD+AI statement: updated guidance for reporting clinical prediction models that use regression or machine learning methods. BMJ. 2024;385:e078378. doi:10.1136/bmj-2023-078378.
"""


def _plain_language_summary(summary: dict) -> str:
    primary = summary["primary"]
    lower, upper = primary["ci95"]
    update = summary["update_transport"]["paired_delta_auroc"]
    return f"""# Plain-language research summary

## The question

We tested whether adding one fixed numerical description made by the MAMMAL molecular foundation model improves a strong conventional chemistry model for ranking medicines by established drug-induced liver-injury concern.

## What we did

The comparison was deliberately matched. Model B used ordinary physicochemical measurements plus a Morgan fingerprint. Model D used exactly the same information and learner, then added one frozen 768-number MAMMAL vector. Related molecular cores stayed together during validation so close chemical relatives could not make performance look unrealistically good.

The primary analysis used {summary['flow']['development_drugs']:,} eligible drugs from the original DILIrank list. Another {summary['flow']['update_drugs']:,} eligible drugs added in DILIrank 2.0 were held aside until development was finished.

## The answer

Adding MAMMAL changed AUROC by **{primary['delta_auroc']:+.3f}**. The 95% confidence interval was **{lower:+.3f} to {upper:+.3f}**. {primary['interpretation']}

In the untouched added-drug cohort, the corresponding exploratory difference was {update['estimate']:+.3f} (95% CI {update['ci95'][0]:+.3f} to {update['ci95'][1]:+.3f}). This secondary result does not replace the primary answer.

## What this does not mean

This is a drug-level research benchmark. It does not estimate one patient's chance of liver injury, prove causality for a medicine, or recommend prescribing. Dose, exposure, metabolism, genetics, illness, immune response, and co-medications are outside the primary structure-only model.

## How the result was checked

The checkpoint, tokenizer, prompt, pooling rule, molecule set, comparator, folds, learner, metric, practical benchmark, resampling method, and interpretation wording were frozen before performance was opened. Independent checks verified the technical pilot, frozen cohort and feature files, folds, and prediction coverage. The original results were independently recalculated from the frozen predictions. Outcome-blinded review of every structure has yet to be documented. The interval describes variation when chemical groups are resampled from the saved predictions. It does not include uncertainty from building new models.
"""


def _tripod_ai_rows(resolution_path: Path = TRIPOD_AI_RESOLUTION) -> list[dict[str, str]]:
    # Item IDs and D/E applicability follow the official 7-February-2024
    # TRIPOD+AI expanded checklist. Descriptions are concise project-specific
    # paraphrases; the official checklist remains the normative source.
    values = [
        ("1", "D;E", "Informative title", "research_report.md title", "Reported"),
        ("2", "D;E", "Structured abstract", "TRIPOD+AI for Abstracts line audit", "Pending"),
        ("3a", "D;E", "Context and rationale", "research_report.md Research question", "Reported"),
        ("3b", "D;E", "Target and intended purpose", "research_report.md Scope statement", "Reported"),
        ("3c", "D;E", "Known health inequalities", "No human population or attributes", "Not applicable"),
        ("4", "D;E", "Objectives", "research_report.md Abstract and Research question", "Reported"),
        ("5a", "D;E", "Data sources and rationale", "Methods; source manifests; evidence ledger", "Reported"),
        ("5b", "D;E", "Data dates", "FDA release manifest and cohort audit", "Reported"),
        ("6a", "D;E", "Setting and centres", "Public drug records; no clinical centres", "Not applicable"),
        ("6b", "D;E", "Eligibility criteria", "Methods; cohort_audit.csv", "Reported"),
        ("6c", "D;E", "Treatments received", "No participants or treatment pathway", "Not applicable"),
        ("7", "D;E", "Preparation and quality checks", "Methods; curation and QC manifests", "Reported"),
        ("8a", "D;E", "Outcome definition", "Methods Cohort and outcome", "Reported"),
        ("8b", "D;E", "Outcome assessor details", "Verify upstream DILIrank assessor reporting", "Pending"),
        ("8c", "D;E", "Outcome-assessment blinding", "Verify upstream DILIrank assessor blinding", "Pending"),
        ("9a", "D", "Initial predictor choice", "Methods Representations; protocol", "Reported"),
        ("9b", "D;E", "Predictor definitions", "Feature manifests and configs/analysis.yaml", "Reported"),
        ("9c", "D;E", "Predictor assessor details", "Deterministic software measurements", "Not applicable"),
        ("10", "D;E", "Study-size rationale", "Precision assessment and study flow", "Reported"),
        ("11", "D;E", "Missing-data handling", "Methods; common-complete and fold-only imputation", "Reported"),
        ("12a", "D", "Data partitioning", "Methods Validation and analysis; fold summary", "Reported"),
        ("12b", "D", "Predictor transformations", "Analysis config and feature manifests", "Reported"),
        ("12c", "D", "Model building and validation", "Methods; prediction manifest", "Reported"),
        ("12d", "D;E", "Cluster heterogeneity", "Chemical groups used for separation, not centres", "Not applicable"),
        ("12e", "D;E", "Performance measures and plots", "Methods; model tables and SVG companions", "Reported"),
        ("12f", "E", "Updating after evaluation", "Post-evaluation updating prohibited", "Not applicable"),
        ("12g", "E", "Prediction calculation", "REPRODUCING.md and prediction manifests", "Reported"),
        ("13", "D;E", "Class-imbalance methods", "Primary unweighted and locked balanced sensitivity", "Reported"),
        ("14", "D;E", "Fairness approach", "No person-level protected attributes; limitation stated", "Not applicable"),
        ("15", "D", "Model output and thresholds", "Probability outputs and fold-derived thresholds", "Reported"),
        ("16", "D;E", "Development/evaluation differences", "Development versus update cohort tables", "Reported"),
        ("17", "D;E", "Ethics approval and consent", "Original approval reported; exact amendment wording requires restricted signed records", "Pending exact amendment wording"),
        ("18a", "D;E", "Funding and funder role", "Author declaration in final_reporting_addendum.md", "Reported"),
        ("18b", "D;E", "Conflicts and disclosures", "Author declaration in final_reporting_addendum.md", "Reported"),
        ("18c", "D;E", "Protocol availability", "docs/02; PA-01; PA-02; execution lock", "Reported"),
        ("18d", "D;E", "Study registration", "Final registration statement or identifier", "Pending"),
        ("18e", "D;E", "Data availability", "FDA/PubChem terms and final archive statement", "Pending"),
        ("18f", "D;E", "Code availability", "REPRODUCING.md; exact environment locks", "Reported"),
        ("19", "D;E", "Patient/public involvement", "Final no-involvement declaration", "Pending"),
        ("20a", "D;E", "Record flow", "study_flow.json and research_report.md Study flow", "Reported"),
        ("20b", "D;E", "Data characteristics", "Full predictor/missingness table by source", "Pending"),
        ("20c", "E", "Evaluation/development comparison", "Detailed update-distribution comparison", "Pending"),
        ("21", "D;E", "Analysis sample/event counts", "Per-analysis n and event-count table", "Pending"),
        ("22", "D", "Full model specification", "Code is available; fitted-model export", "Pending"),
        ("23a", "D;E", "Performance with uncertainty", "Model table, primary CI, repeat companions", "Reported"),
        ("23b", "D;E", "Performance heterogeneity by centres", "No clinical centre clusters", "Not applicable"),
        ("24", "E", "Updated-model results", "No post-evaluation model updating", "Not applicable"),
        ("25", "D;E", "Interpretation and fairness", "research_report.md Interpretation", "Reported"),
        ("26", "D;E", "Limitations and generalisability", "research_report.md Limitations", "Reported"),
        ("27a", "D", "Poor/unavailable implementation inputs", "Not an implementation-ready clinical model", "Not applicable"),
        ("27b", "D", "User interaction and expertise", "No intended clinical users", "Not applicable"),
        ("27c", "D;E", "Future evaluation", "Limitations and final discussion", "Reported"),
    ]
    rows = [
        {
            "item": item,
            "applies_to": applies_to,
            "requirement": requirement,
            "evidence_location": evidence,
            "status": status,
        }
        for item, applies_to, requirement, evidence, status in values
    ]
    if tuple(row["item"] for row in rows) != TRIPOD_AI_ITEM_IDS:
        raise AssertionError("TRIPOD+AI mapping must contain all 52 official subitems")
    by_item = {row["item"]: row for row in rows}
    with resolution_path.open(encoding="utf-8", newline="") as stream:
        resolutions = list(csv.DictReader(stream))
    resolved_items = [row["item_id"] for row in resolutions]
    if len(set(resolved_items)) != len(resolved_items) or not set(resolved_items) <= by_item.keys():
        raise AssertionError("TRIPOD+AI addendum must use unique official subitem identifiers")
    for resolution in resolutions:
        row = by_item[resolution["item_id"]]
        row["status"] = resolution["final_disposition"]
        row["evidence_location"] = resolution["evidence_location"]
    return rows


def _tripod_ai_mapping(rows: list[dict[str, str]]) -> str:
    body = "\n".join(
        f"| {row['item']} | {row['applies_to']} | {row['requirement']} | "
        f"{row['evidence_location']} | {row['status']} |"
        for row in rows
    )
    return f"""# TRIPOD+AI applicability map

This table maps each of the 52 official TRIPOD+AI item and subitem identifiers to the comparative drug-level prediction benchmark. It incorporates the latest dispositions from `tripod_ai_resolution_addendum.csv`.

| Item | D/E | Concise requirement | Exact project evidence | Disposition |
|---|---|---|---|---|
{body}

Normative source: Collins GS, Moons KGM, Dhiman P, et al. BMJ. 2024;385:e078378. doi:10.1136/bmj-2023-078378. Expanded checklist version 7-February-2024: https://www.tripod-statement.org/wp-content/uploads/2024/04/TRIPODAI-Supplement.pdf.

Exact IEC amendment wording awaits verification against the signed records. Authors should verify manuscript page and line references against the official checklist before submission.
"""


def _presentation_outline(summary: dict) -> str:
    primary = summary["primary"]
    return f"""# Presentation and poster outline

## Slide 1 — One question
Does one frozen mean-pooled MAMMAL representation improve a strong conventional molecular baseline for drug-level DILI concern?

## Slide 2 — Evidence flow
1,336 FDA records → 982 non-ambiguous records reviewed → {summary['flow']['eligible_drugs']} eligible → {summary['flow']['development_drugs']} development + {summary['flow']['update_drugs']} untouched release-era drugs.

## Slide 3 — Matched experiment
Show Models A–D. Emphasise that B versus D changes only the added MAMMAL block.

## Slide 4 — Leakage controls
Show chemical grouping, repeated nested validation, training-fold-only preprocessing, and the outcome-blind representation lock.

## Slide 5 — Primary answer
Display `primary_effect.svg`: ΔAUROC {primary['delta_auroc']:+.3f}, 95% CI {primary['ci95'][0]:+.3f} to {primary['ci95'][1]:+.3f}. State the locked interpretation verbatim: {primary['interpretation']}

## Slide 6 — More than AUROC
Show average precision (AP), Brier score, calibration, threshold performance, and `repeat_stability.svg`. State that the legacy `pr_auroc` field is scikit-learn average precision, not trapezoidal PR-curve area.

## Slide 7 — Robustness and transport
Compare vMost-vNo, balanced-class, optimistic random-split, and untouched release-era results. Keep the random split explicitly non-primary.

## Slide 8 — Important false negatives
Show persistence below both Youden and sensitivity-prioritised thresholds with curation context. Do not use errors to alter the fitted pipeline.

## Slide 9 — Boundaries
Drug is not patient; concern is not perfect truth; structure omits exposure and host biology; pretraining overlap is unknown; one frozen recipe is not the model family.

## Slide 10 — Reproducibility
Show the protocol, configuration and code locks, G2–G4 lineage, and the public reproduction path. Identify G5 as the historical verdict bound to its original report manifests, and show the current manifest separately.

## Poster arrangement
Use a three-column flow: question/design → primary effect and metrics → robustness/errors/limitations. Keep the primary effect directly below the B-versus-D diagram and reserve the largest visual area for the answer, not the technology branding.
"""


def _kuhs_submission_protocol(summary: dict) -> tuple[str, dict]:
    sections = {
        "title": "Incremental value of a frozen mean-pooled MAMMAL representation for drug-level liver-injury concern classification",
        "introduction": (
            "Drug-induced liver injury is a clinically important and mechanistically diverse safety problem. "
            "DILIrank 2.0 organises FDA-approved drugs by established concern using regulatory labelling and causality evidence. "
            "Traditional molecular prediction uses physicochemical descriptors and substructure fingerprints, while foundation models can encode broader learned regularities. "
            "A fair test must ask whether a frozen representation adds information beyond a strong conventional baseline, without allowing related chemical scaffolds or outcome-guided engineering to exaggerate performance. "
            "This study therefore compares matched logistic-regression models under repeated nested scaffold-grouped validation, with one primary contrast and a prospectively defined practical-gain benchmark."
        ),
        "objectives": (
            "Primary: estimate the paired change in AUROC when one frozen mean-pooled MAMMAL representation is added to descriptors and a Morgan fingerprint. "
            "Secondary: describe calibration, precision-recall performance, threshold behaviour, important vMost false negatives, pre-specified robustness analyses, and transport to drugs added in DILIrank 2.0."
        ),
        "methodology": (
            f"Public DILIrank 2.0 records were parsed and checked against fixed counts. Ambiguous labels were excluded. Chemical identities, active moieties, parent structures, stereochemistry, duplicate parents, conflicts, biologics, mixtures and unsupported complexes were adjudicated under a versioned rule set. Of 1,336 records, {summary['flow']['eligible_drugs']} were structurally eligible. The primary development population comprised {summary['flow']['development_drugs']} original-list drugs; {summary['flow']['update_drugs']} added drugs were isolated before grouping and retained for one exploratory transport evaluation. "
            "Model A used pre-specified physicochemical descriptors. Model B added 2,048-bit radius-2 chirality-aware Morgan fingerprints. Model C used the frozen 768-dimensional mean-pooled MAMMAL representation. Model D combined Model B with that representation. All models used the same L2-regularised logistic-regression family and tuning grid. MAMMAL weights, checkpoint revision, tokenizer files, checkpoint-native prompt, final encoder state, attention-mask-aware mean pooling, L2 normalisation, length rule and CPU runtime were frozen after a label-blind technical pilot; this was not MAMMAL's published task-specific fine-tuning regime. "
            "Ring-containing drugs were grouped by Bemis–Murcko scaffold and acyclic drugs by fingerprint similarity. The primary analysis used five repeats of nested five-fold scaffold-grouped cross-validation. Imputation, scaling, regularisation and thresholds were selected inside training partitions. The primary estimand was the arithmetic mean of repeat-level AUROC(Model D) minus AUROC(Model B). A 95% percentile interval used 2,000 paired complete-group bootstrap resamples of frozen out-of-fold predictions. It is conditional on the saved predictions. We interpreted it against zero and a +0.03 practical benchmark. Secondary measures included scikit-learn average precision (not trapezoidal precision-recall area), Brier score, calibration, sensitivity, specificity, precision and balanced accuracy. Pre-specified sensitivity analyses examined vMost versus vNo, class weighting and an explicitly optimistic random split. All stages were hash-bound and independently gated before result narration."
        ),
        "implications": (
            f"The observed paired AUROC change was {summary['primary']['delta_auroc']:+.3f} with a 95% confidence interval from {summary['primary']['ci95'][0]:+.3f} to {summary['primary']['ci95'][1]:+.3f}. {summary['primary']['interpretation']} "
            "The result concerns one frozen representation and one drug-level benchmark. It does not estimate patient risk, prove drug-specific causality, or guide prescribing."
        ),
        "references": (
            "1. US Food and Drug Administration. Drug-Induced Liver Injury Rank (DILIrank) 2.0 Dataset. "
            "2. Shoshan Y, Raboh M, Ozery-Flato M, et al. MAMMAL - Molecular Aligned Multi-Modal Architecture and Language for biomedical discovery. npj Drug Discov. 2026;3:14. doi:10.1038/s44386-026-00047-4. "
            "3. Rogers D, Hahn M. Extended-connectivity fingerprints. J Chem Inf Model. 2010;50:742-754. "
            "4. Collins GS, et al. TRIPOD+AI statement. BMJ. 2024;385:e078378."
        ),
    }
    limits = {"title": 25, "introduction": 300, "objectives": 100, "methodology": 800, "implications": 100, "references": 300}
    counts = {name: len(text.split()) for name, text in sections.items()}
    if any(counts[name] > limits[name] for name in sections):
        raise AssertionError("Generated KUHS section exceeds its locked word limit")
    markdown = "# Anonymised KUHS submission protocol\n\n" + "\n\n".join(
        f"## {name.title()}\n\n{text}\n\n*Word count: {counts[name]} / {limits[name]}*"
        for name, text in sections.items()
    )
    return markdown + "\n", {name: {"words": counts[name], "limit": limits[name]} for name in sections}


def generate_research_report(
    cohort_path: str | Path,
    folds_path: str | Path,
    all_folds_path: str | Path,
    update_groups_path: str | Path,
    predictions_path: str | Path,
    results_path: str | Path,
    update_results_path: str | Path,
    vmost_results_path: str | Path,
    random_results_path: str | Path,
    balanced_results_path: str | Path,
    output_directory: str | Path,
    site_data_path: str | Path | None = None,
    site_public_directory: str | Path | None = None,
) -> dict:
    # Report regeneration is read-only with respect to the analysis. It accepts
    # reporting-source edits only when every frozen input, lineage hash, and
    # independent G3/G4 verdict still verifies byte-for-byte.
    g3, g4 = require_frozen_reporting_locks()
    expected_inputs = {
        "cohort": (Path(cohort_path), Path("data/processed/cohort_audit.csv")),
        "folds": (Path(folds_path), Path("artifacts/folds/development_folds.csv")),
        "all_folds": (Path(all_folds_path), Path("artifacts/folds/outer_folds.csv")),
        "update_groups": (Path(update_groups_path), Path("artifacts/folds/update_groups.csv")),
        "predictions": (Path(predictions_path), PREDICTION_PATHS["primary"]),
    }
    for label, (actual_path, expected_path) in expected_inputs.items():
        if actual_path != expected_path:
            raise AssertionError(f"Report requires the frozen {label} path: {expected_path}")
    if g4["source_hashes"][str(PREDICTION_PATHS["primary"])] != sha256_file(predictions_path):
        raise AssertionError("Report primary prediction input does not match G4")
    g3_hash_contract = {
        "cohort": cohort_path,
        "development_folds": folds_path,
        "all_cohort_folds": all_folds_path,
        "update_groups": update_groups_path,
    }
    for key, path in g3_hash_contract.items():
        if g3["source_hashes"].get(key) != sha256_file(path):
            raise AssertionError(f"Report {key} input does not match G3")
    cohort = pd.read_csv(cohort_path)
    folds = pd.read_csv(folds_path)
    all_folds = pd.read_csv(all_folds_path)
    update_groups = pd.read_csv(update_groups_path)
    predictions = pd.read_csv(predictions_path)
    results = _validate_result_lineage(results_path, "primary")
    update_results = _validate_result_lineage(update_results_path, "update_transport")
    robustness = {
        "vmost_vs_vno": _validate_result_lineage(vmost_results_path, "vmost_vs_vno"),
        "stratified_random": _validate_result_lineage(random_results_path, "stratified_random"),
        "class_balanced": _validate_result_lineage(balanced_results_path, "class_balanced"),
    }
    resolution_path = (
        Path(site_public_directory) / TRIPOD_AI_RESOLUTION.name
        if site_public_directory is not None
        else TRIPOD_AI_RESOLUTION
    )
    tripod_rows = _tripod_ai_rows(resolution_path)
    target = Path(output_directory)
    target.mkdir(parents=True, exist_ok=True)

    model_table = pd.DataFrame(results["models"]).T.reset_index(names="model")
    model_table.to_csv(target / "model_performance.csv", index=False)
    roc_data, pr_data, calibration_data = _curve_data(predictions)
    roc_data.to_csv(target / "roc_curves.csv", index=False)
    pr_data.to_csv(target / "precision_recall_curves.csv", index=False)
    calibration_data.to_csv(target / "calibration.csv", index=False)
    errors = _important_false_negatives(predictions, cohort)
    errors.to_csv(target / "important_false_negatives.csv", index=False)
    (target / "primary_effect.svg").write_text(
        _primary_svg(results["primary"]), encoding="utf-8"
    )
    repeat_metrics_path = Path(results_path).with_suffix(".repeat_metrics.csv")
    shutil.copyfile(repeat_metrics_path, target / "repeat_stability.csv")
    primary_repeat_metrics = pd.read_csv(repeat_metrics_path)
    (target / "repeat_stability.svg").write_text(
        _repeat_stability_svg(primary_repeat_metrics), encoding="utf-8"
    )
    uncertainty_rows = []
    for model, metrics in results["model_repeat_uncertainty"].items():
        for metric, values in metrics.items():
            uncertainty_rows.append({"model": model, "metric": metric, **values})
    pd.DataFrame(uncertainty_rows).to_csv(target / "model_metric_uncertainty.csv", index=False)
    sensitivity_rows = []
    for name, value in robustness.items():
        sensitivity_rows.append(
            {
                "analysis": name,
                "delta_auroc": value["primary"]["delta_auroc"],
                "ci95_lower": value["primary"]["ci95"][0],
                "ci95_upper": value["primary"]["ci95"][1],
                "interpretation": value["primary"]["interpretation"],
                "convergence_warnings": value["convergence"]["warning_count"],
            }
        )
    pd.DataFrame(sensitivity_rows).to_csv(target / "sensitivity_analyses.csv", index=False)

    eligible = cohort[cohort["eligibility"]]
    flow = {
        "dilirank_records": 1336,
        "non_ambiguous_records_considered": len(cohort),
        "eligible_drugs": len(eligible),
        "excluded_drugs": int((~cohort["eligibility"]).sum()),
        "development_drugs": int((eligible["release_group"] == "original-list").sum()),
        "update_drugs": int((eligible["release_group"] == "added-in-2.0").sum()),
        "scaffold_groups": int(all_folds["scaffold_id"].nunique()),
        "development_groups": int(folds["scaffold_id"].nunique()),
        "update_groups": int(update_groups["scaffold_id"].nunique()),
        "outcome_counts": eligible["dili_category"].value_counts().to_dict(),
    }
    write_json(target / "study_flow.json", flow)
    scaffold_summary = pd.DataFrame(
        [
            {
                "population": "all structurally eligible",
                "drugs": len(all_folds),
                "groups": int(all_folds["scaffold_id"].nunique()),
                "largest_group": int(all_folds["scaffold_id"].value_counts().max()),
                "singleton_groups": int((all_folds["scaffold_id"].value_counts() == 1).sum()),
            },
            {
                "population": "original-list development",
                "drugs": len(folds),
                "groups": int(folds["scaffold_id"].nunique()),
                "largest_group": int(folds["scaffold_id"].value_counts().max()),
                "singleton_groups": int((folds["scaffold_id"].value_counts() == 1).sum()),
            },
            {
                "population": "added-in-2.0 untouched release-era",
                "drugs": len(update_groups),
                "groups": int(update_groups["scaffold_id"].nunique()),
                "largest_group": int(update_groups["scaffold_id"].value_counts().max()),
                "singleton_groups": int((update_groups["scaffold_id"].value_counts() == 1).sum()),
            },
        ]
    )
    scaffold_summary.to_csv(target / "cohort_scaffold_summary.csv", index=False)

    primary = results["primary"]
    summary = {
        "status": "complete",
        "research_question": (
            "Does adding one frozen mean-pooled MAMMAL representation improve drug-level DILI "
            "concern discrimination beyond descriptors and a Morgan fingerprint?"
        ),
        "answer": primary["interpretation"],
        "primary": primary,
        "models": results["models"],
        "model_repeat_uncertainty": results["model_repeat_uncertainty"],
        "update_transport": update_results,
        "robustness": robustness,
        "flow": flow,
        "important_false_negative_rows": len(errors),
        "important_false_negative_drugs": int(errors["drug_id"].nunique()),
        "precision_diagnostics": _load_json("audit/qc/precision_simulation.summary.json"),
        "uncertainty_note": "Per-model repeat statistics describe variation across five dependent repeats. The paired complete-group bootstrap interval is conditional on the frozen out-of-fold predictions and does not repeat model development.",
        "convergence": {
            "primary": results["convergence"],
            "robustness": {name: value["convergence"] for name, value in robustness.items()},
            "update": update_results["convergence"],
        },
        "provenance": {
            "protocol_lock_sha256": sha256_file(LOCK_PATH),
            "g3_feature_lock_sha256": sha256_file(G3_PATH),
            "g4_prediction_lock_sha256": sha256_file(G4_PATH),
            "g4_contracts": g4["prediction_contracts"],
            "primary_result": results["provenance"],
        },
        "scope": results["scope"],
        "source_hashes": {
            "cohort": sha256_file(cohort_path),
            "folds": sha256_file(folds_path),
            "all_folds": sha256_file(all_folds_path),
            "update_groups": sha256_file(update_groups_path),
            "predictions": sha256_file(predictions_path),
            "results": sha256_file(results_path),
            "update_results": sha256_file(update_results_path),
            "vmost_results": sha256_file(vmost_results_path),
            "random_results": sha256_file(random_results_path),
            "balanced_results": sha256_file(balanced_results_path),
        },
    }
    write_json(target / "research_summary.json", summary)
    (target / "research_report.md").write_text(_paper_markdown(summary), encoding="utf-8")
    (target / "plain_language_summary.md").write_text(
        _plain_language_summary(summary), encoding="utf-8"
    )
    (target / "tripod_ai_applicability.md").write_text(
        _tripod_ai_mapping(tripod_rows), encoding="utf-8"
    )
    pd.DataFrame(tripod_rows).to_csv(target / "tripod_ai_checklist.csv", index=False)
    (target / "presentation_outline.md").write_text(
        _presentation_outline(summary), encoding="utf-8"
    )
    kuhs_protocol, kuhs_counts = _kuhs_submission_protocol(summary)
    (target / "kuhs_submission_protocol.md").write_text(
        kuhs_protocol, encoding="utf-8"
    )
    write_json(target / "kuhs_word_counts.json", kuhs_counts)
    write_json(
        target / "report_manifest.json",
        {
            "g4_prediction_lock_sha256": sha256_file(G4_PATH),
            "research_summary_sha256": sha256_file(target / "research_summary.json"),
            "research_report_sha256": sha256_file(target / "research_report.md"),
            "site_data_sha256": (
                sha256_file(target / "research_summary.json")
                if site_data_path is not None
                else None
            ),
            "generated_files": {
                name: sha256_file(target / name)
                for name in sorted(REPORT_COMPANION_FILES)
            },
        },
    )
    if site_public_directory is not None:
        _publish_site_bundle(target, Path(site_public_directory))
    # Publish the website's completion marker last. Any companion-generation or
    # download-bundle failure therefore leaves the checked-in pending state intact.
    if site_data_path is not None:
        write_json(site_data_path, summary)
    return summary
