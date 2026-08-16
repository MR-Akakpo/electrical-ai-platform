
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from app.engineering.standards.nf_c15_100_2024.ampacity_dataset_contract import (
    validate_dataset,
)
from app.engineering.standards.nf_c15_100_2024.ampacity_dataset_review import (
    NF2024DatasetReviewError,
    create_review_request,
    promote_to_verified_partial,
)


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


class NF2024DatasetReviewTests(unittest.TestCase):
    def test_review_request_is_pending_and_non_binding(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            request_path = (
                Path(temp_dir)
                / "request.json"
            )

            result = create_review_request(
                DATASET_FILE,
                request_path,
            )

            self.assertEqual(
                result.review_status,
                "PENDING_REVIEW",
            )
            self.assertFalse(
                result.engine_binding_performed
            )

            request = json.loads(
                request_path.read_text(
                    encoding="utf-8",
                )
            )

            self.assertTrue(
                request["promotion_policy"][
                    "engine_binding_prohibited"
                ]
            )

    def test_promotion_requires_all_review_checks(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            request_path = root / "request.json"

            create_review_request(
                DATASET_FILE,
                request_path,
            )

            with self.assertRaises(
                NF2024DatasetReviewError
            ):
                promote_to_verified_partial(
                    DATASET_FILE,
                    request_path,
                    root / "verified.json",
                    root / "review-record.json",
                    reviewed_by="Independent reviewer",
                    review_notes="Checked",
                    source_access_confirmed=True,
                    evidence_locators_checked=True,
                    values_checked_against_source=False,
                    column_dimensions_checked=True,
                    coverage_limit_acknowledged=True,
                )

    def test_hash_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            request_path = root / "request.json"

            create_review_request(
                DATASET_FILE,
                request_path,
            )

            request = json.loads(
                request_path.read_text(
                    encoding="utf-8",
                )
            )

            request["canonical_sha256"] = "0" * 64

            request_path.write_text(
                json.dumps(request),
                encoding="utf-8",
            )

            with self.assertRaises(
                NF2024DatasetReviewError
            ):
                promote_to_verified_partial(
                    DATASET_FILE,
                    request_path,
                    root / "verified.json",
                    root / "review-record.json",
                    reviewed_by="Independent reviewer",
                    review_notes="Checked",
                    source_access_confirmed=True,
                    evidence_locators_checked=True,
                    values_checked_against_source=True,
                    column_dimensions_checked=True,
                    coverage_limit_acknowledged=True,
                )

    def test_successful_partial_promotion_remains_non_bindable(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            request_path = root / "request.json"
            verified_path = root / "verified.json"
            review_record_path = (
                root / "review-record.json"
            )

            create_review_request(
                DATASET_FILE,
                request_path,
            )

            result = promote_to_verified_partial(
                DATASET_FILE,
                request_path,
                verified_path,
                review_record_path,
                reviewed_by="Independent reviewer",
                review_notes=(
                    "Two explicit Schneider sample values checked."
                ),
                source_access_confirmed=True,
                evidence_locators_checked=True,
                values_checked_against_source=True,
                column_dimensions_checked=True,
                coverage_limit_acknowledged=True,
            )

            self.assertEqual(
                result.dataset_status,
                "VERIFIED_PARTIAL",
            )
            self.assertFalse(
                result.engine_binding_performed
            )

            promoted = json.loads(
                verified_path.read_text(
                    encoding="utf-8",
                )
            )

            report = validate_dataset(
                promoted
            )

            self.assertTrue(
                report.valid,
                report.errors,
            )
            self.assertFalse(
                report.bindable
            )

    def test_extractor_cannot_review_same_dataset(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            request_path = root / "request.json"

            create_review_request(
                DATASET_FILE,
                request_path,
            )

            with self.assertRaises(
                NF2024DatasetReviewError
            ):
                promote_to_verified_partial(
                    DATASET_FILE,
                    request_path,
                    root / "verified.json",
                    root / "review-record.json",
                    reviewed_by=(
                        "M3C1 deterministic source-locked installer"
                    ),
                    review_notes="Checked",
                    source_access_confirmed=True,
                    evidence_locators_checked=True,
                    values_checked_against_source=True,
                    column_dimensions_checked=True,
                    coverage_limit_acknowledged=True,
                )


if __name__ == "__main__":
    unittest.main(
        verbosity=2
    )
