from __future__ import annotations

import inspect
import unittest
from pathlib import Path

from app.api.routes import (
    premium_cable_sizing_routes,
)
from app.engineering.standards.nf_c15_100_2024 import (
    resolve_reference_method_2024,
)
from app.schemas.premium_cable_sizing_schema import (
    PremiumCableSizingRequest,
)


BACKEND_ROOT = Path(
    __file__
).resolve().parent

PROJECT_ROOT = BACKEND_ROOT.parent

FRONTEND_ROOT = (
    PROJECT_ROOT
    / "frontend"
)

FORM_FILE = (
    FRONTEND_ROOT
    / "components"
    / "engineering"
    / "forms"
    / "premium-cable-sizing-form.tsx"
)

TYPES_FILE = (
    FRONTEND_ROOT
    / "types"
    / "premium-cable-sizing.ts"
)

SERVICE_FILE = (
    FRONTEND_ROOT
    / "services"
    / "api"
    / "nf2024-reference-method.ts"
)

PUBLIC_RESOLVER_PATH = (
    "/engineering/cable-sizing/"
    "reference-method/resolve"
)

CONTRACT_ONLY_FIELDS = {
    "standard_profile",
    "reference_method",
    "cable_family",
    "single_core_arrangement",
    "buried_installation_type",
    "tray_type",
}


class NF2024M2ApiFrontendContractTests(
    unittest.TestCase
):
    def test_premium_request_remains_legacy_only(self):
        schema_fields = set(
            PremiumCableSizingRequest
            .model_fields
            .keys()
        )

        self.assertTrue(
            CONTRACT_ONLY_FIELDS.isdisjoint(
                schema_fields
            )
        )

    def test_resolver_route_is_not_public(self):
        paths = {
            route.path
            for route
            in premium_cable_sizing_routes
            .router
            .routes
        }

        self.assertNotIn(
            PUBLIC_RESOLVER_PATH,
            paths,
        )

        source = inspect.getsource(
            premium_cable_sizing_routes
        )

        self.assertNotIn(
            "resolve_nf2024_reference_method",
            source,
        )

        self.assertNotIn(
            "NF2024ReferenceMethodResolveRequest",
            source,
        )

    def test_internal_resolver_returns_b1(self):
        response = resolve_reference_method_2024(
            standard_profile="NF_C15_100_2024",
            installation_method="conduit",
            cable_family="single_core",
        )

        self.assertEqual(
            response.reference_method,
            "B1",
        )

        self.assertEqual(
            response.ampacity_table_status,
            "NOT_VERIFIED_AND_NOT_BOUND",
        )

    def test_internal_ambiguous_resolution_is_rejected(self):
        with self.assertRaisesRegex(
            ValueError,
            "AMBIGUOUS_REFERENCE_METHOD",
        ):
            resolve_reference_method_2024(
                standard_profile="NF_C15_100_2024",
                installation_method="conduit",
            )

    def test_legacy_analysis_route_is_unchanged(self):
        source = inspect.getsource(
            premium_cable_sizing_routes
            .premium_cable_sizing_analysis
        )

        self.assertIn(
            "run_premium_cable_sizing",
            source,
        )

        self.assertIn(
            "data.model_dump()",
            source,
        )

    def test_frontend_resolver_service_is_removed(self):
        self.assertFalse(
            SERVICE_FILE.exists()
        )

    def test_frontend_calculation_payload_is_clean(self):
        source = FORM_FILE.read_text(
            encoding="utf-8"
        )

        payload_start = source.index(
            "const payload = {"
        )

        payload_end = source.index(
            "const calculationResults",
            payload_start,
        )

        self.assertNotIn(
            'console.log("PAYLOAD_CABLE_SENT"',
            source,
        )
        self.assertNotIn(
            'console.log("RESULT_CABLE_RECEIVED"',
            source,
        )

        payload_source = source[
            payload_start:payload_end
        ]

        for field in CONTRACT_ONLY_FIELDS:
            with self.subTest(field=field):
                self.assertNotIn(
                    field,
                    payload_source,
                )

    def test_nf2024_calculation_is_internal_only(self):
        source = FORM_FILE.read_text(
            encoding="utf-8"
        )

        self.assertRegex(
            source,
            (
                r"loading\s*\|\|\s*"
                r"formData\.standard_profile"
                r"\s*===\s*"
                r'"NF_C15_100_2024"'
            ),
        )

        self.assertNotIn(
            "resolveNF2024ReferenceMethod",
            source,
        )

        self.assertNotIn(
            PUBLIC_RESOLVER_PATH,
            source,
        )

        self.assertEqual(
            resolve_reference_method_2024(
                standard_profile=(
                    "NF_C15_100_2024"
                ),
                reference_method="E",
            ).ampacity_table_status,
            "NOT_VERIFIED_AND_NOT_BOUND",
        )

    def test_types_are_preserved_for_internal_development(self):
        source = TYPES_FILE.read_text(
            encoding="utf-8"
        )

        self.assertIn(
            "NF2024_REFERENCE_METHOD_TYPES_M2",
            source,
        )

        self.assertIn(
            "NF2024ReferenceMethodResolveRequest",
            source,
        )

        self.assertIn(
            "NF2024ReferenceMethodResolveResponse",
            source,
        )


if __name__ == "__main__":
    unittest.main(
        verbosity=2
    )
