
from __future__ import annotations

import unittest

from app.engineering.standards.nf_c15_100_2024 import (
    CONTRACT_STATUS,
    ReferenceMethod2024,
    resolve_reference_method_2024,
)


PROFILE = "NF_C15_100_2024"


class NF2024ReferenceMethodContractTests(
    unittest.TestCase
):
    def test_all_ten_explicit_methods(self):
        expected = {
            "A1",
            "A2",
            "B1",
            "B2",
            "C",
            "E",
            "F",
            "G",
            "D1",
            "D2",
        }

        actual = {
            method.value
            for method in ReferenceMethod2024
        }

        self.assertEqual(
            actual,
            expected,
        )

        for method in sorted(expected):
            with self.subTest(method=method):
                result = resolve_reference_method_2024(
                    standard_profile=PROFILE,
                    reference_method=method,
                )

                self.assertEqual(
                    result.reference_method,
                    method,
                )

    def test_a1_a2_resolution(self):
        cases = [
            (
                "single_core",
                "A1",
            ),
            (
                "multicore",
                "A2",
            ),
        ]

        for family, expected in cases:
            with self.subTest(family=family):
                result = resolve_reference_method_2024(
                    standard_profile=PROFILE,
                    installation_method=(
                        "conduit_in_thermal_insulation"
                    ),
                    cable_family=family,
                )

                self.assertEqual(
                    result.reference_method,
                    expected,
                )

    def test_b1_b2_resolution(self):
        cases = [
            (
                "single_core",
                "B1",
            ),
            (
                "multicore",
                "B2",
            ),
        ]

        for family, expected in cases:
            with self.subTest(family=family):
                result = resolve_reference_method_2024(
                    standard_profile=PROFILE,
                    installation_method="conduit",
                    cable_family=family,
                )

                self.assertEqual(
                    result.reference_method,
                    expected,
                )

    def test_c_e_f_g_resolution(self):
        cases = [
            {
                "installation_method":
                    "non_perforated_tray",
                "cable_family":
                    "multicore",
                "expected": "C",
            },
            {
                "installation_method":
                    "perforated_tray",
                "cable_family":
                    "multicore",
                "expected": "E",
            },
            {
                "installation_method":
                    "perforated_tray",
                "cable_family":
                    "single_core",
                "single_core_arrangement":
                    "touching",
                "expected": "F",
            },
            {
                "installation_method":
                    "free_air",
                "cable_family":
                    "single_core",
                "single_core_arrangement":
                    "trefoil",
                "expected": "F",
            },
            {
                "installation_method":
                    "free_air",
                "cable_family":
                    "single_core",
                "single_core_arrangement":
                    "spaced",
                "expected": "G",
            },
        ]

        for case in cases:
            expected = case.pop(
                "expected"
            )

            with self.subTest(
                case=case
            ):
                result = resolve_reference_method_2024(
                    standard_profile=PROFILE,
                    **case,
                )

                self.assertEqual(
                    result.reference_method,
                    expected,
                )

    def test_d1_d2_resolution(self):
        direct_cases = [
            (
                "buried_duct",
                "D1",
            ),
            (
                "conduit_buried",
                "D1",
            ),
            (
                "direct_buried",
                "D2",
            ),
        ]

        for installation, expected in direct_cases:
            with self.subTest(
                installation=installation
            ):
                result = resolve_reference_method_2024(
                    standard_profile=PROFILE,
                    installation_method=installation,
                )

                self.assertEqual(
                    result.reference_method,
                    expected,
                )

        generic_duct = resolve_reference_method_2024(
            standard_profile=PROFILE,
            installation_method="buried",
            buried_installation_type="duct",
        )

        generic_direct = resolve_reference_method_2024(
            standard_profile=PROFILE,
            installation_method="buried",
            buried_installation_type=(
                "direct_buried"
            ),
        )

        self.assertEqual(
            generic_duct.reference_method,
            "D1",
        )

        self.assertEqual(
            generic_direct.reference_method,
            "D2",
        )

    def test_ambiguous_inputs_are_rejected(self):
        cases = [
            {
                "installation_method":
                    "conduit",
            },
            {
                "installation_method":
                    "perforated_tray",
            },
            {
                "installation_method":
                    "perforated_tray",
                "cable_family":
                    "single_core",
            },
            {
                "installation_method":
                    "buried",
            },
            {
                "installation_method":
                    "cable_tray",
            },
        ]

        for case in cases:
            with self.subTest(case=case):
                with self.assertRaisesRegex(
                    ValueError,
                    "AMBIGUOUS_REFERENCE_METHOD",
                ):
                    resolve_reference_method_2024(
                        standard_profile=PROFILE,
                        **case,
                    )

    def test_invalid_inputs_are_rejected(self):
        invalid_cases = [
            {
                "standard_profile":
                    "UNKNOWN",
                "reference_method":
                    "C",
            },
            {
                "standard_profile":
                    "LEGACY_SCHNEIDER_2009",
                "reference_method":
                    "C",
            },
            {
                "standard_profile":
                    PROFILE,
                "reference_method":
                    "B",
            },
            {
                "standard_profile":
                    PROFILE,
                "installation_method":
                    "conduit",
                "cable_family":
                    "steel",
            },
            {
                "standard_profile":
                    PROFILE,
                "installation_method":
                    "free_air",
                "cable_family":
                    "single_core",
                "single_core_arrangement":
                    "unknown",
            },
            {
                "standard_profile":
                    PROFILE,
                "installation_method":
                    "unknown_method",
            },
        ]

        for case in invalid_cases:
            with self.subTest(case=case):
                with self.assertRaises(
                    ValueError
                ):
                    resolve_reference_method_2024(
                        **case
                    )

    def test_explicit_method_validation(self):
        valid = resolve_reference_method_2024(
            standard_profile=PROFILE,
            reference_method="F",
            installation_method="free_air",
            cable_family="single_core",
            single_core_arrangement="touching",
        )

        self.assertEqual(
            valid.reference_method,
            "F",
        )

        with self.assertRaisesRegex(
            ValueError,
            "REFERENCE_METHOD_CONFLICT",
        ):
            resolve_reference_method_2024(
                standard_profile=PROFILE,
                reference_method="E",
                installation_method=(
                    "direct_buried"
                ),
            )

    def test_contract_never_claims_ampacity_verified(self):
        result = resolve_reference_method_2024(
            standard_profile=PROFILE,
            reference_method="E",
        )

        payload = result.to_dict()

        self.assertEqual(
            payload["contract_status"],
            CONTRACT_STATUS,
        )

        self.assertEqual(
            payload["ampacity_table_status"],
            "NOT_VERIFIED_AND_NOT_BOUND",
        )

        self.assertNotIn(
            "ampacity",
            {
                key
                for key in payload
                if key not in {
                    "ampacity_table_status"
                }
            },
        )


if __name__ == "__main__":
    unittest.main(
        verbosity=2
    )
