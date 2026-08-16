
from __future__ import annotations

import math
import unittest

from app.engineering.standards.schneider_nfc import (
    cable_reference_tables as schneider,
)


class NF2024OfficialK2Tests(
    unittest.TestCase
):
    def test_legacy_and_runtime_tables_are_synchronized(self):
        self.assertEqual(
            schneider.K2_GROUPING[
                "perforated_tray_E_F"
            ][5],
            0.76,
        )

        self.assertEqual(
            schneider.K2_GROUPING_EXACT[
                "perforated_horizontal_or_vertical_tray"
            ][5],
            0.76,
        )

    def test_k2_runtime_official_example(self):
        result = schneider.k2_from_grouping(
            installation_method="perforated_tray",
            grouped_circuits=5,
            layers=1,
        )

        self.assertEqual(
            result["case"],
            "perforated_horizontal_or_vertical_tray",
        )

        self.assertEqual(
            result["requested_circuit_count"],
            5,
        )

        self.assertEqual(
            result["selected_circuit_count"],
            5,
        )

        self.assertEqual(
            result["base_K2"],
            0.76,
        )

        self.assertEqual(
            result["layer_factor"],
            1.0,
        )

        self.assertEqual(
            result["factor"],
            0.76,
        )

    def test_official_nf2024_complete_factor(self):
        result = (
            schneider
            .schneider_non_buried_k_final(
                installation_method=(
                    "perforated_tray"
                ),
                cable_family="multicore",
                grouped_circuits=5,
                layers=1,
                ambient_temperature_c=40,
                insulation_type="xlpe",
                third_harmonic_percent=0,
                cables_per_phase=1,
                symmetry_respected=True,
            )
        )

        self.assertEqual(
            result["selection_letter"],
            "E",
        )

        self.assertEqual(
            result["K1"],
            1.0,
        )

        self.assertEqual(
            result["K2"],
            0.76,
        )

        self.assertEqual(
            result["K3"],
            0.91,
        )

        self.assertEqual(
            result["Kn"],
            1.0,
        )

        self.assertEqual(
            result["Ks"],
            1.0,
        )

        self.assertTrue(
            math.isclose(
                result["K_final"],
                0.692,
                rel_tol=0,
                abs_tol=1e-12,
            )
        )

        self.assertEqual(
            round(
                result["K_final"],
                2,
            ),
            0.69,
        )

    def test_official_ampacity_sample_remains_valid(self):
        copper = (
            schneider
            .schneider_ampacity_table(
                is_buried=False,
                selection_letter="E",
                conductor_material="copper",
                insulation_type="xlpe",
                loaded_conductors=3,
            )
        )

        aluminium = (
            schneider
            .schneider_ampacity_table(
                is_buried=False,
                selection_letter="E",
                conductor_material="aluminium",
                insulation_type="xlpe",
                loaded_conductors=3,
            )
        )

        self.assertEqual(
            copper[4.0],
            42.0,
        )

        self.assertEqual(
            aluminium[10.0],
            58.0,
        )

    def test_soil_factors_are_not_modified(self):
        self.assertEqual(
            schneider.K6_SOIL["normal"],
            1.05,
        )

        self.assertEqual(
            schneider.K7_SOIL_TEMPERATURE[
                "pvc"
            ][15],
            1.05,
        )

        self.assertEqual(
            schneider.K6_SOIL_NATURE[
                "normal"
            ],
            1.05,
        )


if __name__ == "__main__":
    unittest.main(
        verbosity=2
    )
