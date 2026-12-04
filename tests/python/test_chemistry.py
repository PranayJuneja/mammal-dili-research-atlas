import numpy as np
import pandas as pd
import pytest

from mammal_dili.chemistry.features import molecule_features
from mammal_dili.curation.structures import create_blinded_full_review_packet, curate_smiles
from mammal_dili.grouping.scaffolds import assign_scaffold_groups

CONFIG = {
    "max_molecular_weight": 2000,
    "max_heavy_atoms": 160,
    "peptide_min_amide_bonds": 6,
    "peptide_min_molecular_weight": 700,
}


def test_parent_selection_collapses_sodium_counterion() -> None:
    acid = curate_smiles("CC(=O)O", CONFIG)
    salt = curate_smiles("CC(=O)[O-].[Na+]", CONFIG)
    assert acid["eligibility"] is True
    assert salt["eligibility"] is True
    assert acid["parent_inchikey"] == salt["parent_inchikey"]


def test_invalid_structure_is_excluded_with_code() -> None:
    result = curate_smiles("not-a-smiles", CONFIG)
    assert result == {"eligibility": False, "exclusion_code": "STRUCTURE_PARSE_FAILURE"}


def test_carbon_free_inorganic_entity_is_excluded() -> None:
    result = curate_smiles("[Cu+2]", CONFIG)
    assert result == {
        "eligibility": False,
        "exclusion_code": "POLYMER_OR_UNRESOLVED_INORGANIC",
    }


def test_calcium_acetate_is_not_collapsed_to_acetic_acid() -> None:
    result = curate_smiles("CC(=O)[O-].CC(=O)[O-].[Ca+2]", CONFIG)
    assert result["eligibility"] is False
    assert result["curation_flags"] == "METAL_WITH_MULTIPLE_ORGANIC_FRAGMENTS"


def test_large_peptide_is_excluded_even_under_size_ceiling() -> None:
    peptide = "NCC(=O)NCC(=O)NCC(=O)NCC(=O)NCC(=O)NCC(=O)N" + "C" * 45
    result = curate_smiles(peptide, CONFIG)
    assert result["eligibility"] is False
    assert result["exclusion_code"] == "BIOLOGIC_OR_MACROMOLECULE"


def test_features_are_fixed_and_deterministic() -> None:
    names = ["MolWt", "MolLogP", "TPSA"]
    first_descriptors, first_bits = molecule_features("CCO", names, 2, 2048)
    second_descriptors, second_bits = molecule_features("CCO", names, 2, 2048)
    assert first_descriptors == second_descriptors
    assert first_bits.shape == (2048,)
    assert np.array_equal(first_bits, second_bits)


def test_same_ring_scaffold_stays_in_one_group() -> None:
    groups = assign_scaffold_groups(["Cc1ccccc1", "Oc1ccccc1", "CCO", "CCCO"], 0.5)
    assert groups[0] == groups[1]
    assert groups[2].startswith("acyclic:")
    assert groups[3].startswith("acyclic:")


def test_full_review_packet_removes_outcome_fields_and_reconciles_rows(tmp_path) -> None:
    source = tmp_path / "cohort.csv"
    output = tmp_path / "review"
    pd.DataFrame(
        [
            {
                "drug_id": "D1",
                "compound_name_source": "Example one",
                "dili_category": "vMost-DILI-concern",
                "outcome": 1,
                "severity_class": 5,
                "label_section": "warning",
                "identity_status": "resolved",
                "resolution_method": "exact-name",
                "pubchem_candidate_count": 1,
                "identity_adjudication": "exact-title-among-candidates",
                "original_smiles": "CCO",
                "standardised_isomeric_smiles": "CCO",
                "eligibility": True,
                "exclusion_code": "",
            },
            {
                "drug_id": "D2",
                "compound_name_source": "Example two",
                "dili_category": "vNo-DILI-concern",
                "outcome": 0,
                "severity_class": 0,
                "label_section": "none",
                "identity_status": "unresolved",
                "resolution_method": "manual",
                "pubchem_candidate_count": 0,
                "identity_adjudication": "unresolved",
                "original_smiles": "",
                "standardised_isomeric_smiles": "",
                "eligibility": False,
                "exclusion_code": "DUPLICATE_LABEL_CONFLICT",
            },
        ]
    ).to_csv(source, index=False)

    manifest = create_blinded_full_review_packet(source, output, expected_rows=2)
    packet = pd.read_csv(output / "label_blinded_full_curation_review.csv")

    assert manifest["required_review_rows"] == 2
    assert manifest["unique_drug_ids"] == 2
    assert manifest["provisionally_eligible_rows"] == 1
    assert manifest["provisionally_excluded_rows"] == 1
    assert manifest["outcome_fields_present"] is False
    assert not {"outcome", "dili_category", "severity_class", "label_section"}.intersection(packet.columns)
    assert "DUPLICATE_LABEL_CONFLICT" not in packet.to_csv(index=False)
    assert packet.loc[packet["drug_id"] == "D2", "exclusion_code"].item() == (
        "DUPLICATE_PARENT_ADJUDICATION_REQUIRED"
    )
    assert set(packet["drug_id"]) == {"D1", "D2"}
    assert packet.loc[packet["drug_id"] == "D2", "priority_review"].item()



def test_duplicate_parent_review_masks_retention_and_outcome_conflicts(tmp_path) -> None:
    cohort = tmp_path / "cohort.csv"
    reviewer_packet = tmp_path / "review"
    pd.DataFrame(
        {
            "drug_id": ["retained", "same-label", "conflict-a", "conflict-b"],
            "outcome": [1, 1, 0, 1],
            "parent_inchikey": ["same", "same", "conflict", "conflict"],
            "eligibility": [True, False, False, False],
            "exclusion_code": [
                None,
                "DUPLICATE_PARENT",
                "DUPLICATE_LABEL_CONFLICT",
                "DUPLICATE_LABEL_CONFLICT",
            ],
            "curation_flags": [None, "DUPLICATE_PARENT", "DUPLICATE_LABEL_CONFLICT", None],
        }
    ).to_csv(cohort, index=False)

    manifest = create_blinded_full_review_packet(cohort, reviewer_packet, expected_rows=4)
    packet = pd.read_csv(reviewer_packet / "label_blinded_full_curation_review.csv")
    assert packet["eligibility"].isna().all()
    assert set(packet["exclusion_code"]) == {"DUPLICATE_PARENT_ADJUDICATION_REQUIRED"}
    assert packet["priority_review"].all()
    assert not packet["priority_reasons"].str.contains("excluded-record").any()
    assert "DUPLICATE_LABEL_CONFLICT" not in packet.to_csv(index=False)
    assert manifest["provisionally_eligible_rows"] == 1
    assert manifest["provisionally_excluded_rows"] == 3
    assert manifest["masked_duplicate_parent_rows"] == 4


def test_blinded_review_rerun_preserves_returned_decisions(tmp_path) -> None:
    packet = tmp_path / "packet"
    packet.mkdir()
    response = packet / "REVIEWER_ATTESTATION.md"
    response.write_text("returned response", encoding="utf-8")
    with pytest.raises(FileExistsError, match="already exists"):
        create_blinded_full_review_packet(tmp_path / "unused.csv", packet)
    assert response.read_text(encoding="utf-8") == "returned response"
