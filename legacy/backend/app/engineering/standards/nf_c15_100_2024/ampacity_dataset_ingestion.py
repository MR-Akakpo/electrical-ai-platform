
from __future__ import annotations

import argparse
import json
import re
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .ampacity_dataset_contract import (
    ValidationReport,
    canonical_dataset_sha256,
    validate_dataset,
)


DEFAULT_QUARANTINE_ROOT = (
    Path(__file__).resolve().parent
    / "datasets"
    / "quarantine"
)

INGESTION_CONTRACT_VERSION = (
    "NF2024_AMPACITY_DATASET_INGESTION_V1"
)


class NF2024DatasetIngestionError(RuntimeError):
    pass


@dataclass(frozen=True)
class IngestionResult:
    ingestion_contract_version: str
    dataset_id: str
    canonical_sha256: str
    quarantine_status: str
    bindable: bool
    engine_binding_performed: bool
    dataset_path: str
    manifest_path: str
    already_present: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _safe_dataset_id(value: str) -> str:
    normalized = re.sub(
        r"[^A-Za-z0-9._-]+",
        "_",
        value.strip(),
    ).strip("._-")

    if not normalized:
        raise NF2024DatasetIngestionError(
            "dataset_id cannot be converted to a safe filename"
        )

    return normalized[:120]


def _canonical_json_bytes(payload: dict[str, Any]) -> bytes:
    return (
        json.dumps(
            payload,
            ensure_ascii=False,
            sort_keys=True,
            indent=2,
        ).rstrip()
        + "\n"
    ).encode("utf-8")


def _status_from_report(report: ValidationReport) -> str:
    if report.bindable:
        return "VALID_BINDABLE_BUT_NOT_BOUND"

    return "VALID_NON_BINDABLE"


def ingest_dataset(
    source_path: str | Path,
    quarantine_root: str | Path = DEFAULT_QUARANTINE_ROOT,
) -> IngestionResult:
    source = Path(source_path)
    root = Path(quarantine_root)

    if not source.exists():
        raise NF2024DatasetIngestionError(
            f"Dataset source not found: {source}"
        )

    if not source.is_file():
        raise NF2024DatasetIngestionError(
            f"Dataset source is not a file: {source}"
        )

    try:
        payload = json.loads(
            source.read_text(
                encoding="utf-8-sig",
            )
        )
    except json.JSONDecodeError as exc:
        raise NF2024DatasetIngestionError(
            f"Invalid JSON: {exc}"
        ) from exc

    if not isinstance(payload, dict):
        raise NF2024DatasetIngestionError(
            "Dataset root must be a JSON object"
        )

    report = validate_dataset(payload)

    if not report.valid:
        raise NF2024DatasetIngestionError(
            "Dataset validation failed: "
            + "; ".join(report.errors)
        )

    dataset_id = payload.get("dataset_id")

    if not isinstance(dataset_id, str):
        raise NF2024DatasetIngestionError(
            "dataset_id must be a string"
        )

    safe_id = _safe_dataset_id(dataset_id)
    canonical_sha256 = canonical_dataset_sha256(payload)
    short_hash = canonical_sha256[:16]
    base_name = f"{safe_id}__{short_hash}"

    dataset_target = root / f"{base_name}.json"
    manifest_target = root / f"{base_name}.manifest.json"

    root.mkdir(
        parents=True,
        exist_ok=True,
    )

    canonical_bytes = _canonical_json_bytes(payload)
    already_present = (
        dataset_target.exists()
        and manifest_target.exists()
    )

    if dataset_target.exists():
        existing_payload = json.loads(
            dataset_target.read_text(
                encoding="utf-8-sig",
            )
        )

        existing_sha256 = canonical_dataset_sha256(
            existing_payload
        )

        if existing_sha256 != canonical_sha256:
            raise NF2024DatasetIngestionError(
                "Quarantine filename collision with different content"
            )

    else:
        dataset_target.write_bytes(
            canonical_bytes
        )

    quarantine_status = _status_from_report(
        report
    )

    manifest = {
        "ingestion_contract_version": (
            INGESTION_CONTRACT_VERSION
        ),
        "ingested_at_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "source_filename": source.name,
        "dataset_id": dataset_id,
        "canonical_sha256": canonical_sha256,
        "quarantine_status": quarantine_status,
        "validation_report": report.to_dict(),
        "engine_binding_performed": False,
        "binding_prohibition": (
            "Ingestion never binds a dataset to the engine."
        ),
    }

    if not manifest_target.exists():
        manifest_target.write_text(
            json.dumps(
                manifest,
                ensure_ascii=False,
                indent=2,
                sort_keys=True,
            ).rstrip()
            + "\n",
            encoding="utf-8",
            newline="\n",
        )

    return IngestionResult(
        ingestion_contract_version=(
            INGESTION_CONTRACT_VERSION
        ),
        dataset_id=dataset_id,
        canonical_sha256=canonical_sha256,
        quarantine_status=quarantine_status,
        bindable=report.bindable,
        engine_binding_performed=False,
        dataset_path=str(dataset_target),
        manifest_path=str(manifest_target),
        already_present=already_present,
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Validate and quarantine an NF C 15-100-1:2024 "
            "ampacity dataset without binding it to the engine."
        )
    )

    parser.add_argument(
        "dataset",
        type=Path,
    )

    parser.add_argument(
        "--quarantine-root",
        type=Path,
        default=DEFAULT_QUARANTINE_ROOT,
    )

    arguments = parser.parse_args()

    try:
        result = ingest_dataset(
            arguments.dataset,
            arguments.quarantine_root,
        )
    except NF2024DatasetIngestionError as exc:
        print(
            json.dumps(
                {
                    "success": False,
                    "error": str(exc),
                    "engine_binding_performed": False,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 1

    print(
        json.dumps(
            {
                "success": True,
                **result.to_dict(),
            },
            ensure_ascii=False,
            indent=2,
        )
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
