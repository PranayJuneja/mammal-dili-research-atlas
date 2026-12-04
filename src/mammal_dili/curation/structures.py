from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
from rdkit import Chem
from rdkit.Chem import Descriptors
from rdkit.Chem.MolStandardize import rdMolStandardize

from mammal_dili.config import validate_config
from mammal_dili.io import sha256_file, write_json


def curate_smiles(smiles: str | None, config: dict) -> dict:
    if not isinstance(smiles, str) or not smiles.strip():
        return {"eligibility": False, "exclusion_code": "STRUCTURE_UNAVAILABLE"}
    molecule = Chem.MolFromSmiles(smiles)
    if molecule is None:
        return {"eligibility": False, "exclusion_code": "STRUCTURE_PARSE_FAILURE"}
    fragments = Chem.GetMolFrags(molecule, asMols=True, sanitizeFrags=True)
    organic_fragments = [fragment for fragment in fragments if any(atom.GetAtomicNum() == 6 for atom in fragment.GetAtoms())]
    metal_atomic_numbers = {3, 4, 11, 12, 13, 19, 20, 26, 29, 30}
    has_metal = any(atom.GetAtomicNum() in metal_atomic_numbers for atom in molecule.GetAtoms())
    if has_metal and len(organic_fragments) > 1:
        return {
            "eligibility": False,
            "exclusion_code": "POLYMER_OR_UNRESOLVED_INORGANIC",
            "curation_flags": "METAL_WITH_MULTIPLE_ORGANIC_FRAGMENTS",
        }
    try:
        parent = rdMolStandardize.FragmentParent(molecule)
        parent = rdMolStandardize.Uncharger().uncharge(parent)
        Chem.SanitizeMol(parent)
    except (RuntimeError, ValueError):
        return {"eligibility": False, "exclusion_code": "STRUCTURE_PARSE_FAILURE"}
    if parent.GetNumHeavyAtoms() == 0:
        return {"eligibility": False, "exclusion_code": "POLYMER_OR_UNRESOLVED_INORGANIC"}
    if not any(atom.GetAtomicNum() == 6 for atom in parent.GetAtoms()):
        return {"eligibility": False, "exclusion_code": "POLYMER_OR_UNRESOLVED_INORGANIC"}
    molecular_weight = float(Descriptors.MolWt(parent))
    if molecular_weight > float(config["max_molecular_weight"]) or parent.GetNumHeavyAtoms() > int(
        config["max_heavy_atoms"]
    ):
        return {
            "eligibility": False,
            "exclusion_code": "BIOLOGIC_OR_MACROMOLECULE",
            "curated_molecular_weight": molecular_weight,
            "curated_heavy_atoms": parent.GetNumHeavyAtoms(),
        }
    amide_bonds = int(Chem.rdMolDescriptors.CalcNumAmideBonds(parent))
    if amide_bonds >= int(config["peptide_min_amide_bonds"]) and molecular_weight >= float(
        config["peptide_min_molecular_weight"]
    ):
        return {
            "eligibility": False,
            "exclusion_code": "BIOLOGIC_OR_MACROMOLECULE",
            "curation_flags": "PEPTIDE_OR_PEPTIDOMIMETIC_RULE",
            "curated_molecular_weight": molecular_weight,
            "curated_heavy_atoms": parent.GetNumHeavyAtoms(),
            "curated_amide_bonds": amide_bonds,
        }
    isomeric = Chem.MolToSmiles(parent, canonical=True, isomericSmiles=True)
    return {
        "eligibility": True,
        "exclusion_code": None,
        "standardised_isomeric_smiles": isomeric,
        "parent_inchikey": Chem.MolToInchiKey(parent),
        "curated_formula": Chem.rdMolDescriptors.CalcMolFormula(parent),
        "curated_molecular_weight": molecular_weight,
        "curated_heavy_atoms": parent.GetNumHeavyAtoms(),
        "curated_amide_bonds": amide_bonds,
        "curation_flags": "SALT_OR_MULTICOMPONENT_SOURCE" if "." in smiles else "",
    }


def _resolve_duplicates(frame: pd.DataFrame) -> pd.DataFrame:
    frame = frame.copy()
    eligible = frame[frame["eligibility"]].copy()
    for _, group in eligible.groupby("parent_inchikey", dropna=True):
        if len(group) < 2:
            continue
        indices = list(group.index)
        if group["outcome"].nunique() > 1:
            frame.loc[indices, "eligibility"] = False
            frame.loc[indices, "exclusion_code"] = "DUPLICATE_LABEL_CONFLICT"
            continue
        keeper = group.sort_values("dilirank_id").index[0]
        duplicates = [index for index in indices if index != keeper]
        frame.loc[duplicates, "eligibility"] = False
        frame.loc[duplicates, "exclusion_code"] = "DUPLICATE_PARENT"
    return frame


def adjudicate_structure(row: dict, config: dict) -> dict:
    """Use a suffix fallback only when it is structurally equivalent to the exact product parent."""
    exact = curate_smiles(row.get("original_smiles"), config)
    active_smiles = row.get("active_moiety_smiles")
    has_active = isinstance(active_smiles, str) and bool(active_smiles.strip())
    if not has_active:
        return exact
    active = curate_smiles(active_smiles, config)
    equivalent = (
        exact.get("eligibility") is True
        and active.get("eligibility") is True
        and exact.get("parent_inchikey") == active.get("parent_inchikey")
    )
    if equivalent:
        active["curation_flags"] = "PUBCHEM_ACTIVE_MOIETY_EQUIVALENCE_CONFIRMED"
        return active
    exact["curation_flags"] = (
        "EXACT_PRODUCT_PARENT_RETAINED_NON_EQUIVALENT_SUFFIX_FALLBACK"
        if exact.get("eligibility")
        else exact.get("curation_flags", "")
    )
    return exact


def curate_cohort(input_path: str | Path, config_path: str | Path, output_path: str | Path) -> pd.DataFrame:
    config = validate_config(config_path)
    frame = pd.read_csv(input_path)
    decisions = []
    for row in frame.to_dict(orient="records"):
        manual_reason = config["manual_exclusions"].get(row["dilirank_id"])
        manual_parent = config["manual_parent_overrides"].get(row["dilirank_id"])
        if manual_reason:
            decisions.append(
                {
                    "eligibility": False,
                    "exclusion_code": manual_reason.split(":", 1)[0],
                    "curation_flags": f"MANUAL_REVIEW:{manual_reason}",
                }
            )
        elif manual_parent:
            decision = curate_smiles(manual_parent["isomeric_smiles"], config)
            decision.update(
                {
                    "curation_flags": "MANUAL_ACTIVE_MOIETY_OVERRIDE",
                    "active_moiety_cid": manual_parent["pubchem_cid"],
                    "active_moiety_formula": manual_parent["formula"],
                    "active_moiety_adjudication": manual_parent["justification"],
                }
            )
            decisions.append(decision)
        elif row.get("identity_status") != "resolved":
            name = str(row.get("compound_name_source", "")).casefold()
            if any(token in name for token in ("ivermectin", "simethicone-cellulose")):
                code = "MIXTURE_OR_COMBINATION"
            elif any(
                token in name
                for token in (
                    "interferon", "toxin", "filgrastim", "somatropin",
                    "pancrelipase", "urokinase", "pegcetacoplan", "defibrotide", "protein",
                    "secretin", "dermatan", "protamine", "enoxaparin", "dalteparin", "porfimer",
                    "glatiramer", "sargramostim", "oprelvekin", "etanercept", "anakinra",
                    "palifermin", "abatacept", "rilonacept", "romiplostim", "casimersen",
                    "eteplirsen", "givosiran", "golodirsen", "inclisiran", "lumasiran",
                    "nusinersen", "patisiran", "viltolarsen",
                )
            ):
                code = "BIOLOGIC_OR_MACROMOLECULE"
            elif any(
                token in name
                for token in (
                    "poly", "ferumox", "sevelamer", "hetastarch", "technetium", "radium",
                    "patiromer", "sucralfate",
                )
            ):
                code = "POLYMER_OR_UNRESOLVED_INORGANIC"
            else:
                code = "IDENTITY_UNRESOLVED"
            decisions.append({"eligibility": False, "exclusion_code": code})
        else:
            decisions.append(adjudicate_structure(row, config))
    decision_frame = pd.DataFrame(decisions)
    curated = frame.reset_index(drop=True).copy()
    for column in decision_frame.columns:
        if column in curated.columns:
            curated[column] = decision_frame[column].combine_first(curated[column])
        else:
            curated[column] = decision_frame[column]
    if not curated.columns.is_unique:
        raise AssertionError("Curated cohort output contains duplicate columns")
    curated = _resolve_duplicates(curated)
    curated["drug_id"] = curated["dilirank_id"]
    curated["review_status"] = "rules-applied-pending-independent-review"
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    curated.to_csv(target, index=False)
    write_json(
        target.with_suffix(".summary.json"),
        {
            "considered": len(curated),
            "eligible": int(curated["eligibility"].sum()),
            "excluded": int((~curated["eligibility"]).sum()),
            "exclusions": curated.loc[~curated["eligibility"], "exclusion_code"].value_counts().to_dict(),
            "eligible_outcomes": curated.loc[curated["eligibility"], "dili_category"].value_counts().to_dict(),
            "human_review_required": True,
        },
    )
    return curated


def create_review_packets(
    cohort_path: str | Path,
    curation_config_path: str | Path,
    seeds_config_path: str | Path,
    output_directory: str | Path,
) -> dict:
    config = validate_config(curation_config_path)
    seeds = validate_config(seeds_config_path)
    frame = pd.read_csv(cohort_path)
    evidence_columns = [
        "drug_id",
        "compound_name_source",
        "dili_category",
        "identity_status",
        "resolution_method",
        "pubchem_query",
        "pubchem_cid",
        "pubchem_title",
        "source_formula",
        "source_molecular_weight",
        "pubchem_candidate_count",
        "identity_adjudication",
        "active_moiety_query",
        "active_moiety_cid",
        "active_moiety_title",
        "active_moiety_smiles",
        "active_moiety_inchikey",
        "active_moiety_formula",
        "active_moiety_adjudication",
        "original_smiles",
        "standardised_isomeric_smiles",
        "parent_inchikey",
        "curated_formula",
        "curated_molecular_weight",
        "curated_heavy_atoms",
        "curated_amide_bonds",
        "curation_flags",
        "eligibility",
        "exclusion_code",
        "review_status",
    ]
    columns = [column for column in evidence_columns if column in frame.columns]
    exclusions = frame.loc[~frame["eligibility"].astype(bool), columns].copy()
    eligible = frame.loc[frame["eligibility"].astype(bool), columns].copy()
    sample_size = max(1, int(np.ceil(len(eligible) * float(config["review_fraction"]))))
    routine = eligible.sample(n=sample_size, random_state=int(seeds["cohort_review_sample"])).sort_values(
        "drug_id"
    )
    target = Path(output_directory)
    target.mkdir(parents=True, exist_ok=True)
    exclusions.to_csv(target / "all_exclusions.csv", index=False)
    routine.to_csv(target / "routine_inclusions_10pct.csv", index=False)
    summary = {
        "status": "AWAITING_INDEPENDENT_VALIDATOR_REVIEW",
        "all_exclusions_rows": len(exclusions),
        "routine_inclusion_population": len(eligible),
        "routine_inclusion_sample_rows": len(routine),
        "routine_inclusion_fraction": float(config["review_fraction"]),
        "sampling_seed": int(seeds["cohort_review_sample"]),
        "review_instructions": (
            "Confirm identity, active-moiety choice, eligibility and exclusion code for every exclusion; "
            "apply the same checks to every routine inclusion sample row. Record disagreements explicitly."
        ),
    }
    write_json(target / "review_packet_manifest.json", summary)
    return summary


def _priority_reasons(row: pd.Series) -> str:
    reasons: list[str] = []
    if str(row.get("identity_status", "")) != "resolved":
        reasons.append("identity-not-resolved")
    if str(row.get("resolution_method", "")) != "exact-name":
        reasons.append("non-exact-resolution-method")
    candidate_count = pd.to_numeric(row.get("pubchem_candidate_count"), errors="coerce")
    if pd.isna(candidate_count) or candidate_count != 1:
        reasons.append("pubchem-candidate-count-not-one")
    if str(row.get("identity_adjudication", "")) != "exact-title-among-candidates":
        reasons.append("non-exact-pubchem-adjudication")
    active_moiety_cid = row.get("active_moiety_cid")
    if pd.notna(active_moiety_cid) and str(active_moiety_cid).strip():
        reasons.append("active-moiety-decision")
    flags = row.get("curation_flags")
    if pd.notna(flags) and str(flags).strip():
        reasons.append("curation-flag")
    eligibility = row["eligibility"]
    if pd.isna(eligibility):
        reasons.append("duplicate-parent-adjudication-required")
    elif not eligibility:
        reasons.append("excluded-record")
    if "." in str(row.get("original_smiles", "")):
        reasons.append("multicomponent-or-salt-source")
    original = str(row.get("original_smiles", ""))
    standardised = str(row.get("standardised_isomeric_smiles", ""))
    if any(marker in original or marker in standardised for marker in ("@", "/", "\\")):
        reasons.append("stereochemistry-present")
    return ";".join(reasons) if reasons else "routine"


def create_blinded_full_review_packet(
    cohort_path: str | Path,
    output_directory: str | Path,
    expected_rows: int = 982,
) -> dict:
    """Publish a fresh packet together, preserving returned reviewer decisions."""
    target = Path(output_directory)
    if target.exists():
        raise FileExistsError(f"Review packet destination already exists: {target}. Choose a new directory.")
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as workspace:
        staged = Path(workspace) / "packet"
        summary = _write_blinded_full_review_packet(cohort_path, staged, expected_rows)
        staged.rename(target)
    return summary


def _write_blinded_full_review_packet(
    cohort_path: str | Path, output_directory: Path, expected_rows: int
) -> dict:
    frame = pd.read_csv(cohort_path)
    if len(frame) != expected_rows or frame["drug_id"].nunique() != expected_rows:
        raise AssertionError(f"Blinded full review requires exactly {expected_rows} unique cohort rows")

    forbidden = {
        "outcome",
        "dili_category",
        "severity_class",
        "label_section",
        "release_comment",
        "release_group",
    }
    evidence_columns = [
        "drug_id",
        "compound_name_source",
        "identity_status",
        "resolution_method",
        "pubchem_query",
        "pubchem_cid",
        "pubchem_title",
        "source_formula",
        "source_molecular_weight",
        "pubchem_candidate_count",
        "pubchem_candidate_cids",
        "identity_adjudication",
        "active_moiety_query",
        "active_moiety_cid",
        "active_moiety_title",
        "active_moiety_smiles",
        "active_moiety_inchikey",
        "active_moiety_formula",
        "active_moiety_adjudication",
        "original_smiles",
        "canonical_smiles_source",
        "source_inchi",
        "source_inchikey",
        "standardised_isomeric_smiles",
        "parent_inchikey",
        "curated_formula",
        "curated_molecular_weight",
        "curated_heavy_atoms",
        "curated_amide_bonds",
        "curation_flags",
        "eligibility",
        "exclusion_code",
    ]
    columns = [column for column in evidence_columns if column in frame.columns]
    packet = frame.loc[:, columns].copy()
    if forbidden.intersection(packet.columns):
        raise AssertionError("Outcome-bearing fields must not enter the blinded packet")
    eligibility = packet["eligibility"].astype("boolean")
    if eligibility.isna().any():
        raise AssertionError("Blinded full review requires a provisional eligibility decision on each row")
    eligible_count = int(eligibility.sum())

    duplicate_codes = {"DUPLICATE_PARENT", "DUPLICATE_LABEL_CONFLICT"}
    masked_code = "DUPLICATE_PARENT_ADJUDICATION_REQUIRED"
    if "exclusion_code" in packet.columns:
        duplicate_rows = packet["exclusion_code"].isin(duplicate_codes)
        if "parent_inchikey" in packet.columns:
            duplicate_parents = packet.loc[duplicate_rows, "parent_inchikey"].dropna()
            duplicate_rows |= eligibility & packet["parent_inchikey"].isin(duplicate_parents)
        # Suppress provisional outcomes of the label-dependent duplicate rule for
        # both retained and excluded rows in each affected parent group.
        eligibility = eligibility.mask(duplicate_rows)
        packet.loc[duplicate_rows, "exclusion_code"] = masked_code
    packet["eligibility"] = eligibility
    if "curation_flags" in packet.columns:
        flags = packet["curation_flags"].astype("string")
        packet["curation_flags"] = flags.str.replace(
            r"DUPLICATE_LABEL_CONFLICT|DUPLICATE_PARENT(?:_ADJUDICATION_REQUIRED)?",
            "",
            regex=True,
        ).str.strip(" ;,")
    packet.insert(1, "priority_reasons", packet.apply(_priority_reasons, axis=1))
    packet.insert(2, "priority_review", packet["priority_reasons"].ne("routine"))
    for column in (
        "review_identity_decision",
        "review_structure_decision",
        "review_eligibility_decision",
        "corrected_pubchem_cid",
        "corrected_isomeric_smiles",
        "corrected_parent_inchikey",
        "corrected_exclusion_code",
        "review_rationale",
        "authoritative_sources_checked",
        "reviewer_initials",
        "reviewed_at_utc",
    ):
        packet[column] = ""
    packet = packet.sort_values(["priority_review", "drug_id"], ascending=[False, True]).reset_index(drop=True)

    target = Path(output_directory)
    target.mkdir(parents=True, exist_ok=True)
    full_path = target / "label_blinded_full_curation_review.csv"
    priority_path = target / "label_blinded_priority_queue.csv"
    packet.to_csv(full_path, index=False)
    packet.loc[packet["priority_review"]].to_csv(priority_path, index=False)
    attestation = f"""# Independent molecular-curation reviewer attestation

This form accompanies `label_blinded_full_curation_review.csv`.

- Reviewer name and qualifications:
- Institutional role/affiliation:
- Independence from study data curation and model development:
- I attest that I was not given DILI outcome labels, model predictions, performance results, or information about which decisions would favour either model: [yes/no]
- I reviewed all {expected_rows} unique rows: [yes/no]
- Missing decisions: [must be 0]
- Duplicate decisions: [must be 0]
- Accepted without correction:
- Corrected:
- Uncertain/escalated:
- Reviewer signature:
- Date and time zone:

Duplicate-parent rows have blank provisional eligibility so the reviewer can adjudicate the molecular evidence without seeing an outcome-dependent disposition. Molecular identity is visible for evidence checking. Do not consult DILIrank labels, model results, or public study results during this review.

Any correction must be returned in the review columns of the full CSV. The project must version the returned file, reconcile it against the manifest, rerun the complete pipeline if an identity/structure/eligibility decision changes, and retain the original analysis as provenance.
"""
    (target / "REVIEWER_ATTESTATION.md").write_text(attestation, encoding="utf-8")
    summary = {
        "status": "AWAITING_QUALIFIED_INDEPENDENT_REVIEW",
        "outcome_fields_present": False,
        "required_review_rows": expected_rows,
        "unique_drug_ids": int(packet["drug_id"].nunique()),
        "provisionally_eligible_rows": eligible_count,
        "provisionally_excluded_rows": expected_rows - eligible_count,
        "masked_duplicate_parent_rows": int(eligibility.isna().sum()),
        "priority_rows": int(packet["priority_review"].sum()),
        "routine_rows": int((~packet["priority_review"]).sum()),
        "full_packet_sha256": sha256_file(full_path),
        "priority_queue_sha256": sha256_file(priority_path),
        "review_completion_rule": (
            f"Require {expected_rows}/{expected_rows} unique label-free decisions with zero missing "
            "or duplicate decisions, and a signed qualification, independence and blinding attestation. "
            f"Reconcile to the source roster ({eligible_count} provisionally eligible, "
            f"{expected_rows - eligible_count} provisionally excluded)."
        ),
    }
    write_json(target / "label_blinded_review_manifest.json", summary)
    return summary
