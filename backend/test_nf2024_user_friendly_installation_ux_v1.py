from __future__ import annotations

import re
import unittest
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_ROOT.parent

FORM_FILE = (
    PROJECT_ROOT
    / "frontend"
    / "components"
    / "engineering"
    / "forms"
    / "premium-cable-sizing-form.tsx"
)


class NF2024InternalOnlyUXTests(
    unittest.TestCase
):
    @classmethod
    def setUpClass(cls):
        cls.source = FORM_FILE.read_text(
            encoding="utf-8-sig"
        )

    def test_nf2024_panel_is_not_exposed(self):
        self.assertNotIn(
            "NF2024_USER_FRIENDLY_INSTALLATION_PANEL_V1",
            self.source,
        )

        for label in (
            "Dans une paroi isolée",
            "Dans une gaine sur ou dans un mur",
            "Fixé directement sur un mur",
            "Sur chemin de câbles ou à l’air libre",
            "Enterré dans un conduit",
            "Directement enterré",
        ):
            self.assertNotIn(
                label,
                self.source,
            )

    def test_profile_selector_is_not_exposed(self):
        self.assertNotIn(
            'value={formData.standard_profile}',
            self.source,
        )

        self.assertIn(
            "CABLE_SIZING_OPERATIONAL_PROFILE_ONLY_V1",
            self.source,
        )

        self.assertIn(
            "Schneider / NF C 15-100 — calcul opérationnel",
            self.source,
        )

    def test_frontend_resolver_is_not_used(self):
        for forbidden in (
            "resolveNF2024ReferenceMethod",
            "resolveNF2024Preview",
            "referenceResolution",
            "resolvedInstallationLabel",
            "/reference-method/resolve",
        ):
            self.assertNotIn(
                forbidden,
                self.source,
            )

    def test_internal_calculation_lock_is_preserved(self):
        self.assertRegex(
            self.source,
            (
                r"disabled=\{\s*loading\s*\|\|\s*"
                r"formData\.standard_profile\s*===\s*"
                r"[\"']NF_C15_100_2024[\"']\s*\}"
            ),
        )

    def test_backend_payload_remains_legacy_only(self):
        match = re.search(
            (
                r"async function runCalculation\(\)"
                r"\s*\{(?P<body>.*?)\n\s*return\s*\("
            ),
            self.source,
            flags=re.DOTALL,
        )

        self.assertIsNotNone(match)
        body = match.group("body")

        self.assertNotIn(
            "standard_profile:",
            body,
        )

        self.assertNotIn(
            "reference_method:",
            body,
        )


if __name__ == "__main__":
    unittest.main(
        verbosity=2
    )
