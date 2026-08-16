
from __future__ import annotations

import argparse
import json
from copy import deepcopy
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .ampacity_dataset_contract import (
    canonical_dataset_sha256,
    validate_dataset,
)


REVIEW_CONTRACT_VERSION = (
    "NF2024_AMPACITY_DATASET_REVIEW_V1"
)


class NF2024DatasetReviewError(RuntimeError):
    pass


@dataclass(frozen=True)
class ReviewRequestResult:
    review_contract_version: str
    dataset_id: str
    canonical_sha256: str
    review_status: str
    engine_binding_performed: bool
    request_path: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class PromotionResult:
    review_contract_version: str
    dataset_id: str
    source_canonical_sha256: str
    promoted_canonical_sha256: str
    dataset_status: str
    review_status: str
    engine_binding_performed: bool
    promoted_dataset_path: str
    review_record_path: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _load_json_object(path: str | Path) -> dict[str, Any]:
    source = Path(path)

    if not source.exists():
        raise NF2024DatasetReviewError(
            f"JSON file not found: {source}"
        )

    try:
        payload = json.loads(
            source.read_text(
                encoding="utf-8-sig",
            )
        )
    except json.JSONDecodeError as exc:
        raise NF2024DatasetReviewError(
            f"Invalid JSON in {source}: {exc}"
        ) from exc

    if not isinstance(payload, dict):
        raise NF2024DatasetReviewError(
            f"JSON root must be an object: {source}"
        )

    return payload


def _non_empty(value: Any, field: str) -> str:
    if not isinstance(value, str):
        raise NF2024DatasetReviewError(
            f"{field} must be a string"
        )

    normalized = value.strip()

    if not normalized:
        raise NF2024DatasetReviewError(
            f"{field} must not be empty"
        )

    return normalized


def create_review_request(
    dataset_path: str | Path,
    request_path: str | Path,
) -> ReviewRequestResult:
    dataset_source = Path(dataset_path)
    target = Path(request_path)

    payload = _load_json_object(
        dataset_source
    )

    report = validate_dataset(
        payload
    )

    if not report.valid:
        raise NF2024DatasetReviewError(
            "Dataset validation failed: "
            + "; ".join(report.errors)
        )

    if payload.get("dataset_status") != "STAGING":
        raise NF2024DatasetReviewError(
            "Review requests can only be created "
            "for STAGING datasets"
        )

    dataset_id = _non_empty(
        payload.get("dataset_id"),
        "dataset_id",
    )

    source = payload.get("source")

    if not isinstance(source, dict):
        raise NF2024DatasetReviewError(
            "source must be an object"
        )

    review_request = {
        "review_contract_version": (
            REVIEW_CONTRACT_VERSION
        ),
        "review_status": "PENDING_REVIEW",
        "created_at_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "dataset_id": dataset_id,
        "dataset_path": str(
            dataset_source.resolve()
        ),
        "canonical_sha256": (
            canonical_dataset_sha256(payload)
        ),
        "dataset_status": (
            payload.get("dataset_status")
        ),
        "source_snapshot": {
            "source_kind": source.get(
                "source_kind"
            ),
            "publisher": source.get(
                "publisher"
            ),
            "document_title": source.get(
                "document_title"
            ),
            "document_reference": source.get(
                "document_reference"
            ),
            "revision_or_date": source.get(
                "revision_or_date"
            ),
            "source_url": source.get(
                "source_url"
            ),
        },
        "required_checks": {
            "source_access_confirmed": False,
            "evidence_locators_checked": False,
            "values_checked_against_source": False,
            "column_dimensions_checked": False,
            "coverage_limit_acknowledged": False,
        },
        "reviewer": {
            "reviewed_by": "",
            "reviewed_at_utc": "",
            "review_notes": "",
        },
        "promotion_policy": {
            "allowed_target_status": (
                "VERIFIED_PARTIAL"
            ),
            "engine_binding_performed": False,
            "engine_binding_prohibited": True,
        },
    }

    target.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    target.write_text(
        json.dumps(
            review_request,
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        ).rstrip()
        + "\n",
        encoding="utf-8",
        newline="\n",
    )

    return ReviewRequestResult(
        review_contract_version=(
            REVIEW_CONTRACT_VERSION
        ),
        dataset_id=dataset_id,
        canonical_sha256=(
            review_request["canonical_sha256"]
        ),
        review_status="PENDING_REVIEW",
        engine_binding_performed=False,
        request_path=str(target),
    )


def promote_to_verified_partial(
    dataset_path: str | Path,
    request_path: str | Path,
    output_dataset_path: str | Path,
    output_review_record_path: str | Path,
    *,
    reviewed_by: str,
    review_notes: str,
    source_access_confirmed: bool,
    evidence_locators_checked: bool,
    values_checked_against_source: bool,
    column_dimensions_checked: bool,
    coverage_limit_acknowledged: bool,
) -> PromotionResult:
    dataset_source = Path(dataset_path)
    request_source = Path(request_path)
    promoted_target = Path(
        output_dataset_path
    )
    record_target = Path(
        output_review_record_path
    )

    payload = _load_json_object(
        dataset_source
    )
    request = _load_json_object(
        request_source
    )

    source_report = validate_dataset(
        payload
    )

    if not source_report.valid:
        raise NF2024DatasetReviewError(
            "Source dataset validation failed: "
            + "; ".join(source_report.errors)
        )

    if payload.get("dataset_status") != "STAGING":
        raise NF2024DatasetReviewError(
            "Only a STAGING dataset can be promoted"
        )

    if (
        request.get("review_contract_version")
        != REVIEW_CONTRACT_VERSION
    ):
        raise NF2024DatasetReviewError(
            "Unsupported review contract version"
        )

    if request.get("review_status") != "PENDING_REVIEW":
        raise NF2024DatasetReviewError(
            "Review request is not pending"
        )

    dataset_id = _non_empty(
        payload.get("dataset_id"),
        "dataset_id",
    )

    if request.get("dataset_id") != dataset_id:
        raise NF2024DatasetReviewError(
            "Review request dataset_id mismatch"
        )

    source_hash = canonical_dataset_sha256(
        payload
    )

    if (
        request.get("canonical_sha256")
        != source_hash
    ):
        raise NF2024DatasetReviewError(
            "Review request hash does not match "
            "the current dataset"
        )

    reviewer = _non_empty(
        reviewed_by,
        "reviewed_by",
    )

    notes = _non_empty(
        review_notes,
        "review_notes",
    )

    extracted_by = (
        payload.get("review", {})
        .get("extracted_by")
    )

    if (
        isinstance(extracted_by, str)
        and extracted_by.strip()
        and extracted_by.strip().casefold()
        == reviewer.casefold()
    ):
        raise NF2024DatasetReviewError(
            "reviewed_by must be different "
            "from extracted_by"
        )

    required_flags = {
        "source_access_confirmed":
            source_access_confirmed,
        "evidence_locators_checked":
            evidence_locators_checked,
        "values_checked_against_source":
            values_checked_against_source,
        "column_dimensions_checked":
            column_dimensions_checked,
        "coverage_limit_acknowledged":
            coverage_limit_acknowledged,
    }

    missing_checks = [
        name
        for name, confirmed in (
            required_flags.items()
        )
        if confirmed is not True
    ]

    if missing_checks:
        raise NF2024DatasetReviewError(
            "Mandatory review checks are missing: "
            + ", ".join(missing_checks)
        )

    promoted = deepcopy(payload)
    promoted["dataset_status"] = (
        "VERIFIED_PARTIAL"
    )

    review = promoted.get("review")

    if not isinstance(review, dict):
        review = {}
        promoted["review"] = review

    reviewed_at = datetime.now(
        timezone.utc
    ).isoformat()

    review["reviewed_by"] = reviewer
    review["reviewed_at_utc"] = reviewed_at
    review["review_notes"] = notes
    review["approved_by"] = ""
    review["approved_at"] = ""

    promoted_report = validate_dataset(
        promoted
    )

    if not promoted_report.valid:
        raise NF2024DatasetReviewError(
            "Promoted dataset validation failed: "
            + "; ".join(promoted_report.errors)
        )

    if promoted_report.bindable:
        raise NF2024DatasetReviewError(
            "VERIFIED_PARTIAL dataset must not "
            "be bindable"
        )

    promoted_target.parent.mkdir(
        parents=True,
        exist_ok=True,
    )
    record_target.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    promoted_target.write_text(
        json.dumps(
            promoted,
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        ).rstrip()
        + "\n",
        encoding="utf-8",
        newline="\n",
    )

    promoted_hash = (
        canonical_dataset_sha256(
            promoted
        )
    )

    review_record = {
        "review_contract_version": (
            REVIEW_CONTRACT_VERSION
        ),
        "review_status": "APPROVED_PARTIAL",
        "reviewed_at_utc": reviewed_at,
        "dataset_id": dataset_id,
        "source_canonical_sha256": (
            source_hash
        ),
        "promoted_canonical_sha256": (
            promoted_hash
        ),
        "reviewed_by": reviewer,
        "review_notes": notes,
        "confirmed_checks": required_flags,
        "target_dataset_status": (
            "VERIFIED_PARTIAL"
        ),
        "bindable": False,
        "engine_binding_performed": False,
        "engine_binding_prohibited": True,
        "promoted_dataset_path": str(
            promoted_target.resolve()
        ),
    }

    record_target.write_text(
        json.dumps(
            review_record,
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        ).rstrip()
        + "\n",
        encoding="utf-8",
        newline="\n",
    )

    return PromotionResult(
        review_contract_version=(
            REVIEW_CONTRACT_VERSION
        ),
        dataset_id=dataset_id,
        source_canonical_sha256=source_hash,
        promoted_canonical_sha256=(
            promoted_hash
        ),
        dataset_status=(
            "VERIFIED_PARTIAL"
        ),
        review_status="APPROVED_PARTIAL",
        engine_binding_performed=False,
        promoted_dataset_path=str(
            promoted_target
        ),
        review_record_path=str(
            record_target
        ),
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Create or process a controlled NF 2024 "
            "ampacity dataset review."
        )
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
    )

    request_parser = subparsers.add_parser(
        "request"
    )

    request_parser.add_argument(
        "dataset",
        type=Path,
    )

    request_parser.add_argument(
        "--output",
        type=Path,
        required=True,
    )

    approve_parser = subparsers.add_parser(
        "approve-partial"
    )

    approve_parser.add_argument(
        "dataset",
        type=Path,
    )

    approve_parser.add_argument(
        "request",
        type=Path,
    )

    approve_parser.add_argument(
        "--output-dataset",
        type=Path,
        required=True,
    )

    approve_parser.add_argument(
        "--output-review-record",
        type=Path,
        required=True,
    )

    approve_parser.add_argument(
        "--reviewed-by",
        required=True,
    )

    approve_parser.add_argument(
        "--review-notes",
        required=True,
    )

    approve_parser.add_argument(
        "--source-access-confirmed",
        action="store_true",
    )

    approve_parser.add_argument(
        "--evidence-locators-checked",
        action="store_true",
    )

    approve_parser.add_argument(
        "--values-checked-against-source",
        action="store_true",
    )

    approve_parser.add_argument(
        "--column-dimensions-checked",
        action="store_true",
    )

    approve_parser.add_argument(
        "--coverage-limit-acknowledged",
        action="store_true",
    )

    arguments = parser.parse_args()

    try:
        if arguments.command == "request":
            result = create_review_request(
                arguments.dataset,
                arguments.output,
            )

        else:
            result = promote_to_verified_partial(
                arguments.dataset,
                arguments.request,
                arguments.output_dataset,
                arguments.output_review_record,
                reviewed_by=arguments.reviewed_by,
                review_notes=arguments.review_notes,
                source_access_confirmed=(
                    arguments.source_access_confirmed
                ),
                evidence_locators_checked=(
                    arguments.evidence_locators_checked
                ),
                values_checked_against_source=(
                    arguments.values_checked_against_source
                ),
                column_dimensions_checked=(
                    arguments.column_dimensions_checked
                ),
                coverage_limit_acknowledged=(
                    arguments.coverage_limit_acknowledged
                ),
            )

    except NF2024DatasetReviewError as exc:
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
