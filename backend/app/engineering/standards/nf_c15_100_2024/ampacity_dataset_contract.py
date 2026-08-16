
from __future__ import annotations

import argparse
import hashlib
import json
import math
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "NF2024_AMPACITY_DATASET_CONTRACT_V1"
STANDARD_PROFILE = "NF_C15_100_2024"
REFERENCE_METHODS = ("A1", "A2", "B1", "B2", "C", "E", "F", "G", "D1", "D2")
DATASET_STATUSES = ("STAGING", "VERIFIED_PARTIAL", "VERIFIED_COMPLETE")
SOURCE_KINDS = (
    "LICENSED_STANDARD",
    "OFFICIAL_PUBLISHER_EXCERPT",
    "MANUFACTURER_GUIDE",
    "TEST_ONLY_SYNTHETIC",
)
BINDABLE_SOURCE_KINDS = (
    "LICENSED_STANDARD",
    "OFFICIAL_PUBLISHER_EXCERPT",
    "MANUFACTURER_GUIDE",
)
MATERIALS = ("copper", "aluminium")
INSULATION_FAMILIES = ("pvc", "pr_epr")
CABLE_FAMILIES = ("single_core", "multicore")
LOADED_CONDUCTOR_COUNTS = (2, 3)
SINGLE_CORE_ONLY_METHODS = {"A1", "B1", "F", "G"}
MULTICORE_ONLY_METHODS = {"A2", "B2", "E"}


class NF2024DatasetNotBindableError(RuntimeError):
    pass


@dataclass(frozen=True)
class ValidationReport:
    valid: bool
    bindable: bool
    errors: tuple[str, ...]
    warnings: tuple[str, ...]
    summary: dict[str, Any]
    canonical_sha256: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def canonical_dataset_sha256(payload: Mapping[str, Any]) -> str:
    encoded = json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _positive_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
        and float(value) > 0
    )


def _required_text(container: Mapping[str, Any], field: str, errors: list[str], prefix: str) -> None:
    value = container.get(field)
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{prefix}.{field} must be a non-empty string")


def validate_dataset(payload: Mapping[str, Any]) -> ValidationReport:
    if not isinstance(payload, Mapping):
        raise TypeError("Dataset payload must be a mapping")

    errors: list[str] = []
    warnings: list[str] = []

    schema_version = payload.get("schema_version")
    dataset_id = payload.get("dataset_id")
    status = payload.get("dataset_status")

    if schema_version != SCHEMA_VERSION:
        errors.append(f"schema_version must be {SCHEMA_VERSION}")
    if not isinstance(dataset_id, str) or not dataset_id.strip():
        errors.append("dataset_id must be a non-empty string")
        dataset_id = ""
    if payload.get("standard_profile") != STANDARD_PROFILE:
        errors.append(f"standard_profile must be {STANDARD_PROFILE}")
    if payload.get("standard_edition") != "2024":
        errors.append("standard_edition must be 2024")
    if status not in DATASET_STATUSES:
        errors.append("dataset_status is unsupported")

    source = payload.get("source")
    review = payload.get("review")
    coverage = payload.get("coverage")
    columns = payload.get("columns")
    rows = payload.get("rows")

    if not isinstance(source, Mapping):
        errors.append("source must be an object")
        source = {}
    if not isinstance(review, Mapping):
        errors.append("review must be an object")
        review = {}
    if not isinstance(coverage, Mapping):
        errors.append("coverage must be an object")
        coverage = {}
    if not isinstance(columns, list):
        errors.append("columns must be an array")
        columns = []
    if not isinstance(rows, list):
        errors.append("rows must be an array")
        rows = []

    source_kind = source.get("source_kind")
    if source_kind not in SOURCE_KINDS:
        errors.append("source.source_kind is unsupported")
    if source_kind == "TEST_ONLY_SYNTHETIC" and not str(dataset_id).startswith("test_"):
        errors.append("TEST_ONLY_SYNTHETIC dataset_id must start with test_")

    verified = status in {"VERIFIED_PARTIAL", "VERIFIED_COMPLETE"}
    if verified:
        for field in (
            "publisher",
            "document_title",
            "document_reference",
            "revision_or_date",
            "usage_authorization",
        ):
            _required_text(source, field, errors, "source")
        for field in ("extracted_by", "reviewed_by"):
            _required_text(review, field, errors, "review")

    if status == "VERIFIED_COMPLETE":
        for field in ("approved_by", "approved_at"):
            _required_text(review, field, errors, "review")

    definitions: dict[str, dict[str, Any]] = {}
    declared_methods: set[str] = set()

    for index, column in enumerate(columns):
        prefix = f"columns[{index}]"
        if not isinstance(column, Mapping):
            errors.append(f"{prefix} must be an object")
            continue

        column_id = column.get("column_id")
        if not isinstance(column_id, str) or not column_id.strip():
            errors.append(f"{prefix}.column_id must be non-empty")
            continue
        column_id = column_id.strip()
        if column_id in definitions:
            errors.append(f"Duplicate column_id: {column_id}")
            continue

        method = column.get("reference_method")
        family = column.get("cable_family")
        material = column.get("conductor_material")
        insulation = column.get("insulation_family")
        loaded = column.get("loaded_conductors")
        sections = column.get("supported_sections_mm2")

        if method not in REFERENCE_METHODS:
            errors.append(f"{prefix}.reference_method is unsupported")
        else:
            declared_methods.add(method)
        if family not in CABLE_FAMILIES:
            errors.append(f"{prefix}.cable_family is unsupported")
        if method in SINGLE_CORE_ONLY_METHODS and family != "single_core":
            errors.append(f"{prefix}: method {method} requires single_core")
        if method in MULTICORE_ONLY_METHODS and family != "multicore":
            errors.append(f"{prefix}: method {method} requires multicore")
        if material not in MATERIALS:
            errors.append(f"{prefix}.conductor_material is unsupported")
        if insulation not in INSULATION_FAMILIES:
            errors.append(f"{prefix}.insulation_family is unsupported")
        if loaded not in LOADED_CONDUCTOR_COUNTS:
            errors.append(f"{prefix}.loaded_conductors must be 2 or 3")

        normalized_sections: list[float] = []
        if not isinstance(sections, list):
            errors.append(f"{prefix}.supported_sections_mm2 must be an array")
        else:
            for section_index, section in enumerate(sections):
                if not _positive_number(section):
                    errors.append(
                        f"{prefix}.supported_sections_mm2[{section_index}] must be positive"
                    )
                    continue
                normalized_sections.append(float(section))
            if normalized_sections != sorted(set(normalized_sections)):
                errors.append(f"{prefix}.supported_sections_mm2 must be sorted and unique")

        if verified:
            _required_text(column, "source_table_id", errors, prefix)
            _required_text(column, "source_column_label", errors, prefix)

        definitions[column_id] = {
            "method": method,
            "sections": tuple(normalized_sections),
        }

    row_keys: set[tuple[str, float]] = set()
    rows_by_column: dict[str, list[tuple[float, float]]] = {}

    for index, row in enumerate(rows):
        prefix = f"rows[{index}]"
        if not isinstance(row, Mapping):
            errors.append(f"{prefix} must be an object")
            continue

        column_id = row.get("column_id")
        if not isinstance(column_id, str) or not column_id.strip():
            errors.append(f"{prefix}.column_id must be non-empty")
            continue
        column_id = column_id.strip()
        if column_id not in definitions:
            errors.append(f"{prefix}.column_id references unknown column {column_id}")

        section = row.get("section_mm2")
        ampacity = row.get("ampacity_a")
        if not _positive_number(section):
            errors.append(f"{prefix}.section_mm2 must be positive")
            continue
        if not _positive_number(ampacity):
            errors.append(f"{prefix}.ampacity_a must be positive")
            continue

        section_value = float(section)
        ampacity_value = float(ampacity)
        key = (column_id, section_value)
        if key in row_keys:
            errors.append(f"Duplicate ampacity row for {column_id} / {section_value} mm2")
        row_keys.add(key)

        definition = definitions.get(column_id)
        if definition is not None and section_value not in definition["sections"]:
            errors.append(f"{prefix}.section_mm2 is not declared by its column")

        if verified:
            _required_text(row, "evidence_locator", errors, prefix)

        rows_by_column.setdefault(column_id, []).append((section_value, ampacity_value))

    for column_id, definition in definitions.items():
        expected_sections = set(definition["sections"])
        actual_rows = rows_by_column.get(column_id, [])
        actual_sections = {section for section, _ in actual_rows}

        if verified and actual_sections != expected_sections:
            errors.append(
                f"Column {column_id} row coverage is incomplete; "
                f"missing={sorted(expected_sections - actual_sections)}, "
                f"extra={sorted(actual_sections - expected_sections)}"
            )
        elif not verified and actual_sections != expected_sections:
            warnings.append(f"Staging column {column_id} is incomplete")

        sorted_rows = sorted(actual_rows)
        for previous, current in zip(sorted_rows, sorted_rows[1:]):
            if current[1] <= previous[1]:
                errors.append(
                    f"Column {column_id} ampacity must strictly increase with section"
                )
                break

    if status == "STAGING" and not columns and not rows:
        warnings.append("Dataset is an empty staging template")

    if status == "VERIFIED_PARTIAL" and (not columns or not rows):
        errors.append("VERIFIED_PARTIAL requires at least one complete column and one row")

    if status == "VERIFIED_COMPLETE":
        method_coverage = coverage.get("method_coverage")
        if (
            not isinstance(method_coverage, list)
            or set(method_coverage) != set(REFERENCE_METHODS)
            or len(method_coverage) != len(REFERENCE_METHODS)
        ):
            errors.append("VERIFIED_COMPLETE requires exact coverage of all 10 methods")
        if declared_methods != set(REFERENCE_METHODS):
            errors.append("Declared columns do not cover all 10 methods")

        expected_columns = coverage.get("expected_column_count")
        expected_rows = coverage.get("expected_row_count")
        if not isinstance(expected_columns, int) or isinstance(expected_columns, bool) or expected_columns <= 0:
            errors.append("coverage.expected_column_count must be positive")
        elif expected_columns != len(columns):
            errors.append("coverage.expected_column_count does not match columns")
        if not isinstance(expected_rows, int) or isinstance(expected_rows, bool) or expected_rows <= 0:
            errors.append("coverage.expected_row_count must be positive")
        elif expected_rows != len(rows):
            errors.append("coverage.expected_row_count does not match rows")
        _required_text(coverage, "coverage_definition_source", errors, "coverage")
        _required_text(coverage, "coverage_assertion", errors, "coverage")

    valid = not errors
    bindable = bool(
        valid
        and status == "VERIFIED_COMPLETE"
        and source_kind in BINDABLE_SOURCE_KINDS
    )

    if status == "VERIFIED_COMPLETE" and source_kind == "TEST_ONLY_SYNTHETIC":
        warnings.append("Synthetic datasets are never bindable")

    summary = {
        "schema_version": schema_version,
        "dataset_id": dataset_id,
        "dataset_status": status,
        "source_kind": source_kind,
        "column_count": len(columns),
        "row_count": len(rows),
        "declared_methods": sorted(declared_methods),
        "expected_method_count": len(REFERENCE_METHODS),
        "active_engine_binding": False,
        "ampacity_table_status": "NOT_VERIFIED_AND_NOT_BOUND",
    }

    return ValidationReport(
        valid=valid,
        bindable=bindable,
        errors=tuple(errors),
        warnings=tuple(warnings),
        summary=summary,
        canonical_sha256=canonical_dataset_sha256(payload),
    )


def load_and_validate_dataset(path: str | Path) -> tuple[dict[str, Any], ValidationReport]:
    dataset_path = Path(path)
    payload = json.loads(dataset_path.read_text(encoding="utf-8-sig"))
    return payload, validate_dataset(payload)


def assert_dataset_bindable(payload: Mapping[str, Any]) -> ValidationReport:
    report = validate_dataset(payload)
    if not report.valid:
        raise NF2024DatasetNotBindableError(
            "Dataset validation failed: " + "; ".join(report.errors)
        )
    if not report.bindable:
        raise NF2024DatasetNotBindableError(
            "Dataset is not bindable. It must be VERIFIED_COMPLETE and use an approved source."
        )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate an NF C 15-100-1:2024 ampacity dataset."
    )
    parser.add_argument("dataset", type=Path)
    parser.add_argument("--require-bindable", action="store_true")
    args = parser.parse_args()

    _, report = load_and_validate_dataset(args.dataset)
    print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))

    if not report.valid:
        return 1
    if args.require_bindable and not report.bindable:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
