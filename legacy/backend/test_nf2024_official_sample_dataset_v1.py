from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from app.engineering.standards.nf_c15_100_2024.ampacity_dataset_contract import validate_dataset
from app.engineering.standards.nf_c15_100_2024.ampacity_dataset_ingestion import ingest_dataset

BACKEND_ROOT = Path(__file__).resolve().parent
DATASET_FILE = (
    BACKEND_ROOT
    / "app"
    / "engineering"
    / "standards"
    / "nf_c15_100_2024"
    / "datasets"
    / "candidates"
    / "nf2024_schneider_guide_method_e_pr3_sample_v1.json"
)


class NF2024OfficialSampleDatasetTests(unittest.TestCase):
    def load_payload(self) -> dict:
        return json.loads(DATASET_FILE.read_text(encoding="utf-8-sig"))

    def test_dataset_is_valid_but_not_bindable(self):
        report = validate_dataset(self.load_payload())
        self.assertTrue(report.valid, report.errors)
        self.assertFalse(report.bindable)
        self.assertEqual(report.summary["dataset_status"], "STAGING")
        self.assertEqual(report.summary["declared_methods"], ["E"])
        self.assertFalse(report.summary["active_engine_binding"])

    def test_dataset_contains_only_two_explicit_rows(self):
        payload = self.load_payload()
        self.assertEqual(len(payload["columns"]), 2)
        self.assertEqual(len(payload["rows"]), 2)
        values = {
            (row["column_id"], row["section_mm2"]): row["ampacity_a"]
            for row in payload["rows"]
        }
        self.assertEqual(values[("schneider_gf9_E_CU_PR3_3", 4)], 42)
        self.assertEqual(values[("schneider_gf9_E_AL_PR3_3", 10)], 58)

    def test_dataset_does_not_claim_full_coverage(self):
        payload = self.load_payload()
        self.assertEqual(payload["coverage"]["method_coverage"], ["E"])
        self.assertEqual(payload["dataset_status"], "STAGING")
        self.assertIn("Partial sample only", payload["coverage"]["coverage_assertion"])

    def test_dataset_is_quarantined_without_binding(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            result = ingest_dataset(DATASET_FILE, Path(temp_dir) / "quarantine")
            self.assertEqual(result.quarantine_status, "VALID_NON_BINDABLE")
            self.assertFalse(result.bindable)
            self.assertFalse(result.engine_binding_performed)
            manifest = json.loads(Path(result.manifest_path).read_text(encoding="utf-8"))
            self.assertFalse(manifest["engine_binding_performed"])

    def test_source_is_locked_to_schneider_guide(self):
        source = self.load_payload()["source"]
        self.assertEqual(source["publisher"], "Schneider Electric")
        self.assertEqual(source["source_kind"], "MANUFACTURER_GUIDE")
        self.assertIn("electrical-installation.org", source["source_url"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
