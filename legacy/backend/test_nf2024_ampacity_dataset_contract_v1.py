
from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from app.engineering.standards.nf_c15_100_2024.ampacity_dataset_contract import (
    NF2024DatasetNotBindableError,
    assert_dataset_bindable,
    validate_dataset,
)

BACKEND_ROOT = Path(__file__).resolve().parent
TEMPLATE_FILE = (
    BACKEND_ROOT
    / "app"
    / "engineering"
    / "standards"
    / "nf_c15_100_2024"
    / "ampacity_dataset_template.json"
)


def synthetic_partial_dataset():
    return {
        "schema_version": "NF2024_AMPACITY_DATASET_CONTRACT_V1",
        "dataset_id": "test_partial_dataset",
        "standard_profile": "NF_C15_100_2024",
        "standard_edition": "2024",
        "dataset_status": "VERIFIED_PARTIAL",
        "source": {
            "source_kind": "TEST_ONLY_SYNTHETIC",
            "publisher": "TEST",
            "document_title": "Synthetic test data",
            "document_reference": "TEST-ONLY",
            "revision_or_date": "2026-06-18",
            "source_url": "",
            "usage_authorization": "TEST_ONLY",
        },
        "review": {
            "extracted_by": "automated-test",
            "reviewed_by": "automated-test",
            "approved_by": "",
            "approved_at": "",
        },
        "coverage": {
            "method_coverage": ["E"],
            "expected_column_count": 1,
            "expected_row_count": 2,
            "coverage_definition_source": "Synthetic unit test",
            "coverage_assertion": "Test-only partial column",
        },
        "columns": [
            {
                "column_id": "test_E_CU_PR3",
                "source_table_id": "TEST",
                "source_column_label": "TEST",
                "reference_method": "E",
                "cable_family": "multicore",
                "conductor_material": "copper",
                "insulation_family": "pr_epr",
                "loaded_conductors": 3,
                "supported_sections_mm2": [4, 6],
            }
        ],
        "rows": [
            {
                "column_id": "test_E_CU_PR3",
                "section_mm2": 4,
                "ampacity_a": 10,
                "evidence_locator": "TEST ROW 1",
            },
            {
                "column_id": "test_E_CU_PR3",
                "section_mm2": 6,
                "ampacity_a": 20,
                "evidence_locator": "TEST ROW 2",
            },
        ],
    }


class NF2024AmpacityDatasetContractTests(unittest.TestCase):
    def test_empty_template_is_valid_staging(self):
        payload = json.loads(TEMPLATE_FILE.read_text(encoding="utf-8-sig"))
        report = validate_dataset(payload)
        self.assertTrue(report.valid)
        self.assertFalse(report.bindable)
        self.assertEqual(report.summary["active_engine_binding"], False)

    def test_staging_template_is_not_bindable(self):
        payload = json.loads(TEMPLATE_FILE.read_text(encoding="utf-8-sig"))
        with self.assertRaises(NF2024DatasetNotBindableError):
            assert_dataset_bindable(payload)

    def test_verified_partial_column_is_valid(self):
        report = validate_dataset(synthetic_partial_dataset())
        self.assertTrue(report.valid, report.errors)
        self.assertFalse(report.bindable)

    def test_unknown_reference_method_is_rejected(self):
        payload = synthetic_partial_dataset()
        payload["columns"][0]["reference_method"] = "B"
        report = validate_dataset(payload)
        self.assertFalse(report.valid)

    def test_method_family_conflict_is_rejected(self):
        payload = synthetic_partial_dataset()
        payload["columns"][0]["cable_family"] = "single_core"
        report = validate_dataset(payload)
        self.assertFalse(report.valid)

    def test_duplicate_row_is_rejected(self):
        payload = synthetic_partial_dataset()
        payload["rows"].append(copy.deepcopy(payload["rows"][0]))
        report = validate_dataset(payload)
        self.assertFalse(report.valid)

    def test_non_monotonic_ampacity_is_rejected(self):
        payload = synthetic_partial_dataset()
        payload["rows"][1]["ampacity_a"] = 9
        report = validate_dataset(payload)
        self.assertFalse(report.valid)

    def test_missing_declared_section_is_rejected(self):
        payload = synthetic_partial_dataset()
        payload["rows"].pop()
        report = validate_dataset(payload)
        self.assertFalse(report.valid)

    def test_synthetic_source_cannot_be_bound(self):
        payload = synthetic_partial_dataset()
        payload["dataset_status"] = "VERIFIED_COMPLETE"
        payload["review"]["approved_by"] = "automated-test"
        payload["review"]["approved_at"] = "2026-06-18"
        payload["coverage"]["method_coverage"] = [
            "A1", "A2", "B1", "B2", "C", "E", "F", "G", "D1", "D2"
        ]
        report = validate_dataset(payload)
        self.assertFalse(report.bindable)


if __name__ == "__main__":
    unittest.main(verbosity=2)
