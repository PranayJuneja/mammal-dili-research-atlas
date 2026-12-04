import hashlib
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import pytest

from mammal_dili.acquisition import dilirank
from mammal_dili.acquisition.dilirank import parse_fda_snapshot
from mammal_dili.acquisition.pubchem import candidate_names
from mammal_dili.io import sha256_file


def test_fda_snapshot_has_locked_counts() -> None:
    snapshot = Path("data/raw/dilirank_2_0_fda_page.md")
    if not snapshot.exists():
        pytest.skip("Original FDA snapshot is withheld from the source-only release")
    assert sha256_file(snapshot) == dilirank.FDA_SNAPSHOT_SHA256
    frame = parse_fda_snapshot(snapshot)
    assert len(frame) == 1336
    assert Counter(frame["dili_category"]) == {
        "vMost-DILI-concern": 217,
        "vLess-DILI-concern": 351,
        "vNo-DILI-concern": 414,
        "Ambiguous-DILI-concern": 354,
    }
    assert frame["release_group"].value_counts().to_dict() == {
        "original-list": 1036,
        "added-in-2.0": 300,
    }


def test_pubchem_candidate_names_make_salt_fallback_explicit() -> None:
    assert candidate_names("Fluoxetine hydrochloride") == [
        ("Fluoxetine hydrochloride", "exact-name"),
        ("Fluoxetine", "salt-suffix-fallback"),
    ]
    assert candidate_names("Aspirin") == [("Aspirin", "exact-name")]


def test_acquire_fda_refuses_modified_snapshot_with_same_counts(tmp_path, monkeypatch) -> None:
    snapshot = tmp_path / "raw" / "fda.md"
    output = tmp_path / "interim" / "dilirank.csv"
    original = b"LT999999\tExample\t1\tNone\tvNo-DILI-Concern\tNew\n"
    changed = original.replace(b"Example", b"Edited")
    monkeypatch.setattr(dilirank, "FDA_SNAPSHOT_SHA256", hashlib.sha256(original).hexdigest())
    monkeypatch.setattr(
        dilirank,
        "validate_config",
        lambda _: {"dilirank": {
            "snapshot_path": str(snapshot),
            "snapshot_transport": "https://example.com/download",
            "canonical_url": "https://example.com/source",
            "licence": "test fixture",
            "expected_records": 1,
            "expected_labels": {"vNo-DILI-concern": 1},
        }},
    )

    def mock_download(content):
        monkeypatch.setattr(
            dilirank.requests, "get",
            lambda *_args, **_kwargs: SimpleNamespace(content=content, raise_for_status=lambda: None),
        )

    mock_download(changed)
    with pytest.raises(ValueError, match="SHA-256"):
        dilirank.acquire_dilirank("configs/sources.yaml", output)
    assert not snapshot.exists() and not output.exists()

    mock_download(original)
    frame = dilirank.acquire_dilirank("configs/sources.yaml", output)
    assert frame["release_group"].tolist() == ["added-in-2.0"]
    assert frame["compound_name_source"].tolist() == ["Example"]
    assert frame["outcome"].tolist() == [0]
    original_output = output.read_bytes()

    snapshot.write_bytes(changed)
    with pytest.raises(ValueError, match="SHA-256"):
        dilirank.acquire_dilirank("configs/sources.yaml", output)
    assert output.read_bytes() == original_output
