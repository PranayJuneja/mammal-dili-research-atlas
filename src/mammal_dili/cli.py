from __future__ import annotations

import argparse
import json

from mammal_dili.acquisition.dilirank import acquire_dilirank
from mammal_dili.acquisition.pubchem import resolve_pubchem
from mammal_dili.chemistry.features import build_conventional_features
from mammal_dili.curation.structures import (
    create_blinded_full_review_packet,
    create_review_packets,
    curate_cohort,
)
from mammal_dili.diagnostics.influence import run_largest_group_influence
from mammal_dili.diagnostics.similarity import run_tanimoto_separation_diagnostic
from mammal_dili.embeddings.mammal import (
    extract_embeddings,
    preflight_pilot,
    prepare_full_blind_input,
    select_blind_pilot,
    select_embedding_verification_sample,
    validate_full_extraction,
    validate_pilot,
)
from mammal_dili.gates import create_feature_fold_lock, create_prediction_lock
from mammal_dili.grouping.scaffolds import (
    build_analysis_groups_and_folds,
    build_groups_and_folds,
)
from mammal_dili.lock import create_protocol_lock
from mammal_dili.modelling.nested_cv import run_nested_cv, run_update_transport
from mammal_dili.reporting.report import generate_research_report
from mammal_dili.statistics.estimate import estimate_results, estimate_update_results
from mammal_dili.statistics.precision import simulate_precision


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(prog="mammal-dili")
    commands = root.add_subparsers(dest="command", required=True)

    commands.add_parser("acquire")
    commands.add_parser("resolve-pubchem")
    commands.add_parser("curate")
    commands.add_parser("make-review-packets")
    blinded_review = commands.add_parser("make-blinded-full-review-packet")
    blinded_review.add_argument("--output-directory", default="audit/reviews/submission-blinded")
    commands.add_parser("build-features")
    commands.add_parser("build-folds")
    commands.add_parser("build-analysis-folds")
    commands.add_parser("lock-protocol")
    pilot_select = commands.add_parser("select-pilot")
    pilot_select.add_argument("--total", type=int, default=20)
    commands.add_parser("preflight-pilot")
    commands.add_parser("prepare-mammal-input")
    commands.add_parser("select-embedding-qc-sample")
    mammal = commands.add_parser("extract-mammal")
    mammal.add_argument("--input", required=True)
    mammal.add_argument("--output", required=True)
    mammal.add_argument("--reverse-order", action="store_true")
    commands.add_parser("validate-pilot")
    commands.add_parser("validate-full-extraction")
    commands.add_parser("freeze-g3")
    commands.add_parser("freeze-g4")
    commands.add_parser("cross-validate")
    commands.add_parser("cross-validate-vmost")
    commands.add_parser("cross-validate-random")
    commands.add_parser("cross-validate-balanced")
    commands.add_parser("evaluate-update")
    commands.add_parser("estimate")
    commands.add_parser("estimate-vmost")
    commands.add_parser("estimate-random")
    commands.add_parser("estimate-balanced")
    commands.add_parser("estimate-update")
    commands.add_parser("simulate-precision")
    commands.add_parser("generate-report")
    commands.add_parser("diagnose-tanimoto-separation")
    commands.add_parser("analyse-largest-group-influence")
    return root


def main() -> None:
    args = parser().parse_args()
    if args.command == "acquire":
        result = acquire_dilirank("configs/sources.yaml", "data/interim/dilirank.csv")
        print(f"Validated {len(result)} DILIrank records")
    elif args.command == "resolve-pubchem":
        result = resolve_pubchem(
            "data/interim/dilirank.csv",
            "configs/sources.yaml",
            "data/interim/identity_resolution.csv",
            "data/interim/pubchem_cache_v3.json",
        )
        print(result["identity_status"].value_counts().to_string())
    elif args.command == "curate":
        result = curate_cohort(
            "data/interim/identity_resolution.csv",
            "configs/curation.yaml",
            "data/processed/cohort_audit.csv",
        )
        print(result["eligibility"].value_counts().to_string())
    elif args.command == "make-review-packets":
        result = create_review_packets(
            "data/processed/cohort_audit.csv",
            "configs/curation.yaml",
            "configs/seeds.yaml",
            "audit/reviews/phase-1",
        )
        print(json.dumps(result, indent=2))
    elif args.command == "make-blinded-full-review-packet":
        result = create_blinded_full_review_packet(
            "data/processed/cohort_audit.csv",
            args.output_directory,
        )
        print(json.dumps(result, indent=2))
    elif args.command == "build-features":
        print(
            build_conventional_features(
                "data/processed/cohort_audit.csv",
                "configs/features.yaml",
                "artifacts/features/conventional.npz",
            )
        )
    elif args.command == "build-folds":
        result = build_groups_and_folds(
            "data/processed/cohort_audit.csv", "configs/folds.yaml", "artifacts/folds/outer_folds.csv"
        )
        print(f"Locked {len(result)} drugs across {result['scaffold_id'].nunique()} groups")
    elif args.command == "build-analysis-folds":
        development, update = build_analysis_groups_and_folds(
            "data/processed/cohort_audit.csv",
            "configs/folds.yaml",
            "artifacts/folds/development_folds.csv",
            "artifacts/folds/update_groups.csv",
        )
        print(
            f"Locked {len(development)} development drugs without influence from "
            f"{len(update)} separately grouped update drugs"
        )
    elif args.command == "lock-protocol":
        print(json.dumps(create_protocol_lock(), indent=2))
    elif args.command == "select-pilot":
        result = select_blind_pilot(
            "data/processed/cohort_audit.csv", "audit/pilot/frozen_pilot_v2.csv", args.total
        )
        print(f"Selected {len(result)} label-blind pilot molecules")
    elif args.command == "preflight-pilot":
        report = preflight_pilot(
            "audit/pilot/frozen_pilot_v2.csv",
            "configs/mammal_embedding.yaml",
            "audit/pilot/tokenizer_preflight.json",
        )
        print(json.dumps(report, indent=2))
        if not report["passed"]:
            raise SystemExit(2)
    elif args.command == "prepare-mammal-input":
        result = prepare_full_blind_input(
            "data/processed/cohort_audit.csv", "data/processed/mammal_full_blind.csv"
        )
        print(f"Prepared {len(result)} label-blind full-cohort structures")
    elif args.command == "select-embedding-qc-sample":
        result = select_embedding_verification_sample(
            "data/processed/mammal_full_blind.csv",
            "data/processed/mammal_verification_sample.csv",
        )
        print(f"Selected {len(result)} deterministic verification structures")
    elif args.command == "extract-mammal":
        print(
            extract_embeddings(
                args.input,
                "configs/mammal_embedding.yaml",
                args.output,
                reverse_order=args.reverse_order,
            )
        )
    elif args.command == "validate-pilot":
        from mammal_dili.lock import require_protocol_lock

        lock = require_protocol_lock()
        report = validate_pilot(
            "artifacts/pilot/mammal_pilot_baseline.npz",
            "artifacts/pilot/mammal_pilot_same_order.npz",
            "artifacts/pilot/mammal_pilot_reordered.npz",
            "configs/mammal_embedding.yaml",
            "artifacts/pilot/pilot_report.json",
            require_pa03_frozen_artifacts=True,
            validation_implementation_revision=lock["implementation_revision_at_lock"],
        )
        print(json.dumps(report, indent=2))
        if not report["passed"]:
            raise SystemExit(2)
    elif args.command == "validate-full-extraction":
        report = validate_full_extraction(
            "data/processed/mammal_full_blind.csv",
            "data/processed/mammal_verification_sample.csv",
            "artifacts/features/mammal.npz",
            "artifacts/features/mammal_verification_repeat.npz",
            "configs/mammal_embedding.yaml",
            "audit/qc/full_embedding_validation.json",
        )
        print(json.dumps(report, indent=2))
        if not report["passed"]:
            raise SystemExit(2)
    elif args.command == "freeze-g3":
        report = create_feature_fold_lock()
        print(f"Created G3 lock for {report['counts']['full_feature_rows']} common-complete drugs")
    elif args.command == "freeze-g4":
        report = create_prediction_lock()
        print(f"Created G4 lock for {len(report['prediction_contracts'])} frozen analyses")
    elif args.command == "cross-validate":
        result = run_nested_cv(
            "artifacts/folds/development_folds.csv",
            "artifacts/features/conventional.npz",
            "artifacts/features/mammal.npz",
            "configs/analysis.yaml",
            "artifacts/predictions/oof_predictions.csv",
        )
        print(f"Generated {len(result)} out-of-fold predictions")
    elif args.command == "cross-validate-vmost":
        result = run_nested_cv(
            "artifacts/folds/development_folds.csv",
            "artifacts/features/conventional.npz",
            "artifacts/features/mammal.npz",
            "configs/analysis.yaml",
            "artifacts/predictions/vmost_vno_oof_predictions.csv",
            population="vmost_vs_vno",
            model_names=("B", "D"),
        )
        print(f"Generated {len(result)} vMost-versus-vNo sensitivity predictions")
    elif args.command == "cross-validate-random":
        result = run_nested_cv(
            "artifacts/folds/development_folds.csv",
            "artifacts/features/conventional.npz",
            "artifacts/features/mammal.npz",
            "configs/analysis.yaml",
            "artifacts/predictions/random_split_oof_predictions.csv",
            model_names=("B", "D"),
            validation_design="stratified_random",
        )
        print(f"Generated {len(result)} optimistic random-split robustness predictions")
    elif args.command == "cross-validate-balanced":
        result = run_nested_cv(
            "artifacts/folds/development_folds.csv",
            "artifacts/features/conventional.npz",
            "artifacts/features/mammal.npz",
            "configs/analysis.yaml",
            "artifacts/predictions/balanced_oof_predictions.csv",
            model_names=("B", "D"),
            class_weight_mode="balanced_robustness",
        )
        print(f"Generated {len(result)} class-balanced robustness predictions")
    elif args.command == "estimate":
        result = estimate_results(
            "artifacts/predictions/oof_predictions.csv",
            "configs/analysis.yaml",
            "artifacts/results/results.json",
        )
        print(json.dumps(result["primary"], indent=2))
    elif args.command == "estimate-vmost":
        result = estimate_results(
            "artifacts/predictions/vmost_vno_oof_predictions.csv",
            "configs/analysis.yaml",
            "artifacts/results/vmost_vno_results.json",
            analysis_label="pre-specified vMost-versus-vNo sensitivity analysis",
            analysis_key="vmost_vs_vno",
        )
        print(json.dumps(result["primary"], indent=2))
    elif args.command == "estimate-random":
        result = estimate_results(
            "artifacts/predictions/random_split_oof_predictions.csv",
            "configs/analysis.yaml",
            "artifacts/results/random_split_results.json",
            analysis_label="pre-specified optimistic stratified-random robustness analysis",
            analysis_key="stratified_random",
        )
        print(json.dumps(result["primary"], indent=2))
    elif args.command == "estimate-balanced":
        result = estimate_results(
            "artifacts/predictions/balanced_oof_predictions.csv",
            "configs/analysis.yaml",
            "artifacts/results/balanced_results.json",
            analysis_label="pre-specified class-balanced logistic-regression robustness analysis",
            analysis_key="class_balanced",
        )
        print(json.dumps(result["primary"], indent=2))
    elif args.command == "evaluate-update":
        result = run_update_transport(
            "artifacts/folds/development_folds.csv",
            "artifacts/folds/update_groups.csv",
            "artifacts/features/conventional.npz",
            "artifacts/features/mammal.npz",
            "artifacts/predictions/oof_predictions.csv",
            "configs/analysis.yaml",
            "artifacts/predictions/update_predictions.csv",
        )
        print(f"Generated {len(result)} untouched release-era-cohort predictions")
    elif args.command == "estimate-update":
        result = estimate_update_results(
            "artifacts/predictions/update_predictions.csv",
            "configs/analysis.yaml",
            "artifacts/results/update_results.json",
        )
        print(json.dumps(result["paired_delta_auroc"], indent=2))
    elif args.command == "simulate-precision":
        print(json.dumps(simulate_precision("audit/qc/precision_simulation.csv"), indent=2))
    elif args.command == "generate-report":
        result = generate_research_report(
            "data/processed/cohort_audit.csv",
            "artifacts/folds/development_folds.csv",
            "artifacts/folds/outer_folds.csv",
            "artifacts/folds/update_groups.csv",
            "artifacts/predictions/oof_predictions.csv",
            "artifacts/results/results.json",
            "artifacts/results/update_results.json",
            "artifacts/results/vmost_vno_results.json",
            "artifacts/results/random_split_results.json",
            "artifacts/results/balanced_results.json",
            "artifacts/report",
            "src/data/generated-results.json",
            "public/results",
        )
        print(json.dumps(result["primary"], indent=2))
    elif args.command == "diagnose-tanimoto-separation":
        result = run_tanimoto_separation_diagnostic(
            "artifacts/folds/development_folds.csv",
            "artifacts/folds/update_groups.csv",
            "artifacts/features/conventional.npz",
            "artifacts/posthoc/tanimoto_train_test_per_drug.csv",
            "audit/posthoc/tanimoto_separation_manifest.json",
            "public/results/tanimoto_separation_summary.csv",
            "public/results/tanimoto_separation.md",
        )
        print(json.dumps(result, indent=2))
    elif args.command == "analyse-largest-group-influence":
        result = run_largest_group_influence()
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
