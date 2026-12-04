import subprocess

import pytest

from mammal_dili import lock
from mammal_dili.io import sha256_file, write_json


def test_protocol_lock_rejects_committed_implementation_drift(tmp_path, monkeypatch) -> None:
    marker = {
        "status": "LOCKED_FOR_EXECUTION",
        "config_bundle_sha256": "same",
        "implementation_revision_at_lock": "locked",
        "approved_amendment_hashes": {"PA": "same"},
    }
    marker_path = tmp_path / "lock.json"
    marker_path.write_text(__import__("json").dumps(marker), encoding="utf-8")
    monkeypatch.setattr(lock, "validate_config_bundle", lambda _: ({}, "same"))
    monkeypatch.setattr(lock, "_validate_amendments", lambda: {"PA": "same"})
    monkeypatch.setattr(lock, "require_governance_evidence", lambda _: None)
    monkeypatch.setattr(subprocess, "check_call", lambda *args, **kwargs: 0)

    def output(command, **kwargs):
        if command[1] == "diff":
            return "src/mammal_dili/modelling/nested_cv.py\n"
        return ""

    monkeypatch.setattr(subprocess, "check_output", output)
    with pytest.raises(RuntimeError, match="implementation changed"):
        lock.require_protocol_lock(marker_path)



def test_protocol_lock_refuses_changed_governance_evidence(tmp_path, monkeypatch) -> None:
    evidence = tmp_path / "clearance.md"
    evidence.write_text("original clearance", encoding="utf-8")
    monkeypatch.setattr(lock, "CLEARANCE_PATH", evidence)
    monkeypatch.setattr(lock, "validate_config_bundle", lambda _: ({}, "same"))
    marker = {
        "status": "LOCKED_FOR_EXECUTION",
        "config_bundle_sha256": "same",
        "governance_evidence": evidence.as_posix().replace("/", chr(92)),
        "governance_evidence_sha256": sha256_file(evidence),
    }
    marker_path = tmp_path / "lock.json"
    write_json(marker_path, marker)
    lock.require_governance_evidence(marker)
    evidence.write_text("changed clearance", encoding="utf-8")
    with pytest.raises(RuntimeError, match="governance evidence"):
        lock.require_protocol_lock(marker_path)
