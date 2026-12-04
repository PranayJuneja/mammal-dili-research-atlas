from __future__ import annotations

import hashlib
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import requests

from mammal_dili.config import validate_config
from mammal_dili.io import sha256_file, write_json

# Exact bytes of the FDA page capture used by the locked 2026-08-12 acquisition.
FDA_SNAPSHOT_SHA256 = "314e47eb686b2d96bbe049037bb05cdfec2e3f1062193e011363985494a55d27"

LABEL_NORMALIZATION = {
    "vMOST-DILI-concern": "vMost-DILI-concern",
    "vNo-DILI-Concern": "vNo-DILI-concern",
}


def parse_fda_snapshot(snapshot_path: str | Path) -> pd.DataFrame:
    return _parse_fda_snapshot(Path(snapshot_path).read_text(encoding="utf-8"))


def _parse_fda_snapshot(contents: str) -> pd.DataFrame:
    rows: list[list[str]] = []
    for line in contents.splitlines():
        fields = line.split("\t")
        if len(fields) == 6 and fields[0].startswith("LT") and fields[0][2:].isdigit():
            rows.append(fields)
    frame = pd.DataFrame(
        rows,
        columns=[
            "dilirank_id",
            "compound_name_source",
            "severity_class",
            "label_section",
            "dili_category",
            "release_comment",
        ],
    )
    frame["dili_category"] = frame["dili_category"].replace(LABEL_NORMALIZATION)
    frame["severity_class"] = pd.to_numeric(frame["severity_class"], errors="coerce").astype("Int64")
    frame["release_group"] = frame["release_comment"].map(
        lambda value: "added-in-2.0" if value == "New" else "original-list"
    )
    frame["outcome"] = frame["dili_category"].map(
        {"vMost-DILI-concern": 1, "vLess-DILI-concern": 1, "vNo-DILI-concern": 0}
    )
    return frame


def acquire_dilirank(config_path: str | Path, output_path: str | Path) -> pd.DataFrame:
    config = validate_config(config_path)["dilirank"]
    snapshot = Path(config["snapshot_path"])
    if snapshot.exists():
        snapshot_bytes = snapshot.read_bytes()
    else:
        response = requests.get(
            config["snapshot_transport"],
            timeout=60,
            headers={"User-Agent": "mammal-dili-research/0.1"},
        )
        response.raise_for_status()
        snapshot_bytes = response.content
    snapshot_hash = hashlib.sha256(snapshot_bytes).hexdigest()
    if snapshot_hash != FDA_SNAPSHOT_SHA256:
        raise ValueError(
            f"FDA snapshot SHA-256 differs from the locked capture ({snapshot_hash}). "
            f"Restore the original capture at {snapshot} to reproduce the study."
        )

    frame = _parse_fda_snapshot(snapshot_bytes.decode("utf-8"))
    counts = Counter(frame["dili_category"])
    expected_counts = config["expected_labels"]
    if len(frame) != config["expected_records"]:
        raise ValueError(f"Expected {config['expected_records']} rows, found {len(frame)}")
    if dict(counts) != expected_counts:
        raise ValueError(f"Label counts differ: expected {expected_counts}, found {dict(counts)}")
    if not frame["dilirank_id"].is_unique:
        raise ValueError("FDA snapshot contains duplicate DILIrank IDs")
    if not snapshot.exists():
        snapshot.parent.mkdir(parents=True, exist_ok=True)
        snapshot.write_bytes(snapshot_bytes)
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(target, index=False)
    write_json(
        target.with_suffix(".manifest.json"),
        {
            "created_at_utc": datetime.now(UTC).isoformat(),
            "canonical_url": config["canonical_url"],
            "transport_url": config["snapshot_transport"],
            "licence": config["licence"],
            "snapshot_path": config["snapshot_path"],
            "snapshot_sha256": snapshot_hash,
            "output_sha256": sha256_file(target),
            "record_count": len(frame),
            "label_counts": dict(counts),
            "release_counts": frame["release_group"].value_counts().to_dict(),
        },
    )
    return frame
