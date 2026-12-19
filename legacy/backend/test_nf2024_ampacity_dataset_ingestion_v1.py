
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from app.engineering.standards.nf_c15_100_2024.ampacity_dataset_ingestion import (
    NF2024DatasetIngestionError,
    ingest_dataset,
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


def load_template() -> dict:
    return json.loads(
        TEMPLATE_FILE.read_text(
            encoding="utf-8-sig",
        )
    )


class NF2024AmpacityDatasetIngestionTests(
    unittest.TestCase
):
    def test_valid_staging_dataset_is_quarantined(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            source = temp_root / "candidate.json"
            quarantine = temp_root / "quarantine"

            source.write_text(
                json.dumps(
                    load_template(),
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )

            result = ingest_dataset(
                source,
                quarantine,
            )

            self.assertEqual(
                result.quarantine_status,
                "VALID_NON_BINDABLE",
            )
            self.assertFalse(result.bindable)
            self.assertFalse(
                result.engine_binding_performed
            )
            self.assertTrue(
                Path(result.dataset_path).exists()
            )
            self.assertTrue(
                Path(result.manifest_path).exists()
            )

    def test_ingestion_is_idempotent_for_same_content(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            source = temp_root / "candidate.json"
            quarantine = temp_root / "quarantine"

            source.write_text(
                json.dumps(
                    load_template(),
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )

            first = ingest_dataset(
                source,
                quarantine,
            )
            second = ingest_dataset(
                source,
                quarantine,
            )

            self.assertFalse(first.already_present)
            self.assertTrue(second.already_present)
            self.assertEqual(
                first.dataset_path,
                second.dataset_path,
            )
            self.assertEqual(
                first.canonical_sha256,
                second.canonical_sha256,
            )

    def test_invalid_dataset_is_rejected_without_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            source = temp_root / "invalid.json"
            quarantine = temp_root / "quarantine"

            payload = load_template()
            payload["standard_profile"] = "LEGACY"

            source.write_text(
                json.dumps(payload),
                encoding="utf-8",
            )

            with self.assertRaises(
                NF2024DatasetIngestionError
            ):
                ingest_dataset(
                    source,
                    quarantine,
                )

            self.assertFalse(
                quarantine.exists()
            )

    def test_invalid_json_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            source = temp_root / "invalid.json"
            quarantine = temp_root / "quarantine"

            source.write_text(
                "{ invalid json",
                encoding="utf-8",
            )

            with self.assertRaises(
                NF2024DatasetIngestionError
            ):
                ingest_dataset(
                    source,
                    quarantine,
                )

            self.assertFalse(
                quarantine.exists()
            )

    def test_manifest_explicitly_forbids_binding(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_root = Path(temp_dir)
            source = temp_root / "candidate.json"
            quarantine = temp_root / "quarantine"

            source.write_text(
                json.dumps(
                    load_template(),
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )

            result = ingest_dataset(
                source,
                quarantine,
            )

            manifest = json.loads(
                Path(result.manifest_path).read_text(
                    encoding="utf-8",
                )
            )

            self.assertFalse(
                manifest["engine_binding_performed"]
            )
            self.assertIn(
                "never binds",
                manifest["binding_prohibition"],
            )


if __name__ == "__main__":
    unittest.main(
        verbosity=2
    )
