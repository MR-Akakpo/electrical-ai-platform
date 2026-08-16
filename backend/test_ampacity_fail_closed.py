
from __future__ import annotations

import inspect
import unittest

from app.engineering.cable_sizing_premium import (
    cable_sizing_premium_engine as engine,
)

from app.engineering.iec_ampacity import (
    iec_ampacity_tables as iec,
)

from app.engineering.standards.schneider_nfc import (
    cable_reference_tables as schneider,
)


def find_key(value, target):
    if isinstance(value, dict):
        if target in value:
            return value[target]

        for nested in value.values():
            found = find_key(
                nested,
                target,
            )

            if found is not None:
                return found

    elif isinstance(value, list):
        for nested in value:
            found = find_key(
                nested,
                target,
            )

            if found is not None:
                return found

    return None


class AmpacityFailClosedTests(
    unittest.TestCase
):
    def test_invalid_adapter_inputs_are_rejected(self):
        invalid_cases = [
            {
                "conductor_material": "steel",
                "insulation_type": "xlpe",
                "cable_family": "multicore",
                "installation_method": "method_c",
            },
            {
                "conductor_material": "copper",
                "insulation_type": "unknown",
                "cable_family": "multicore",
                "installation_method": "method_c",
            },
            {
                "conductor_material": "copper",
                "insulation_type": "xlpe",
                "cable_family": "multicore",
                "installation_method": "unknown",
            },
        ]

        for case in invalid_cases:
            with self.subTest(case=case):
                with self.assertRaises(
                    ValueError
                ):
                    iec.get_ampacity_table(
                        **case
                    )

    def test_invalid_direct_inputs_are_rejected(self):
        invalid_cases = [
            {
                "is_buried": False,
                "selection_letter": "Z",
                "conductor_material": "copper",
                "insulation_type": "xlpe",
                "loaded_conductors": 3,
            },
            {
                "is_buried": False,
                "selection_letter": "C",
                "conductor_material": "steel",
                "insulation_type": "xlpe",
                "loaded_conductors": 3,
            },
            {
                "is_buried": False,
                "selection_letter": "C",
                "conductor_material": "copper",
                "insulation_type": "unknown",
                "loaded_conductors": 3,
            },
            {
                "is_buried": False,
                "selection_letter": "C",
                "conductor_material": "copper",
                "insulation_type": "xlpe",
                "loaded_conductors": 4,
            },
        ]

        for case in invalid_cases:
            with self.subTest(case=case):
                with self.assertRaises(
                    ValueError
                ):
                    schneider.schneider_ampacity_table(
                        **case
                    )

    def test_matrix_is_structural_or_explicitly_unsupported(self):
        supported = 0
        unsupported = 0

        for is_buried in (
            False,
            True,
        ):
            letters = (
                ("D",)
                if is_buried
                else (
                    "B",
                    "C",
                    "E",
                    "F",
                )
            )

            for letter in letters:
                for material in (
                    "copper",
                    "aluminium",
                ):
                    for insulation in (
                        "pvc",
                        "xlpe",
                    ):
                        for loaded in (
                            2,
                            3,
                        ):
                            try:
                                table = (
                                    schneider
                                    .schneider_ampacity_table(
                                        is_buried=is_buried,
                                        selection_letter=letter,
                                        conductor_material=material,
                                        insulation_type=insulation,
                                        loaded_conductors=loaded,
                                    )
                                )

                            except ValueError:
                                unsupported += 1
                                continue

                            supported += 1

                            self.assertTrue(table)

                            sections = list(
                                table.keys()
                            )

                            ampacities = list(
                                table.values()
                            )

                            self.assertTrue(
                                all(
                                    sections[index]
                                    < sections[index + 1]
                                    for index in range(
                                        len(sections) - 1
                                    )
                                )
                            )

                            self.assertTrue(
                                all(
                                    ampacities[index]
                                    < ampacities[index + 1]
                                    for index in range(
                                        len(ampacities) - 1
                                    )
                                )
                            )

                            self.assertTrue(
                                all(
                                    value > 0
                                    for value
                                    in ampacities
                                )
                            )

                            if material == "aluminium":
                                self.assertNotIn(
                                    1.5,
                                    table,
                                )

        self.assertGreater(
            supported,
            0,
        )

        self.assertEqual(
            supported + unsupported,
            40,
        )

    def test_aluminium_never_falls_back_to_copper(self):
        # Une combinaison non couverte doit être rejetée
        # explicitement. Lorsqu'une table aluminium existe,
        # elle ne doit jamais être identique à la table cuivre.
        supported_pairs = 0
        explicit_rejections = 0

        for letter in (
            "B",
            "C",
            "E",
            "F",
        ):
            for insulation in (
                "pvc",
                "xlpe",
            ):
                for loaded in (
                    2,
                    3,
                ):
                    with self.subTest(
                        letter=letter,
                        insulation=insulation,
                        loaded=loaded,
                    ):
                        copper = None
                        aluminium = None

                        copper_error = None
                        aluminium_error = None

                        try:
                            copper = (
                                schneider
                                .schneider_ampacity_table(
                                    is_buried=False,
                                    selection_letter=letter,
                                    conductor_material="copper",
                                    insulation_type=insulation,
                                    loaded_conductors=loaded,
                                )
                            )

                        except ValueError as exc:
                            copper_error = exc

                        try:
                            aluminium = (
                                schneider
                                .schneider_ampacity_table(
                                    is_buried=False,
                                    selection_letter=letter,
                                    conductor_material="aluminium",
                                    insulation_type=insulation,
                                    loaded_conductors=loaded,
                                )
                            )

                        except ValueError as exc:
                            aluminium_error = exc

                        for explicit_error in (
                            copper_error,
                            aluminium_error,
                        ):
                            if explicit_error is not None:
                                self.assertIn(
                                    "UNSUPPORTED",
                                    str(explicit_error),
                                )

                        if (
                            copper_error is not None
                            or aluminium_error is not None
                        ):
                            explicit_rejections += 1
                            continue

                        supported_pairs += 1

                        self.assertIsInstance(
                            copper,
                            dict,
                        )

                        self.assertIsInstance(
                            aluminium,
                            dict,
                        )

                        self.assertTrue(copper)
                        self.assertTrue(aluminium)

                        self.assertNotEqual(
                            copper,
                            aluminium,
                            msg=(
                                "Une table aluminium ne doit jamais "
                                "être identique à la table cuivre "
                                "pour la même configuration."
                            ),
                        )

                        self.assertNotIn(
                            1.5,
                            aluminium,
                            msg=(
                                "Une table aluminium Schneider "
                                "ne doit pas contenir 1.5 mm2."
                            ),
                        )

        self.assertGreater(
            supported_pairs,
            0,
        )

        self.assertGreater(
            explicit_rejections,
            0,
        )


    def test_adapter_matches_direct_or_rejects_both(self):
        methods = [
            ("method_b", False, "B"),
            ("method_c", False, "C"),
            ("perforated_tray", False, "E"),
            ("method_d", True, "D"),
            ("direct_buried", True, "D"),
        ]

        for material in (
            "copper",
            "aluminium",
        ):
            for insulation in (
                "pvc",
                "xlpe",
            ):
                for (
                    method,
                    is_buried,
                    letter,
                ) in methods:
                    with self.subTest(
                        material=material,
                        insulation=insulation,
                        method=method,
                    ):
                        adapter_error = None
                        direct_error = None

                        try:
                            adapter = (
                                iec.get_ampacity_table(
                                    conductor_material=material,
                                    insulation_type=insulation,
                                    cable_family="multicore",
                                    installation_method=method,
                                )
                            )
                        except ValueError as exc:
                            adapter_error = exc
                            adapter = None

                        try:
                            direct = (
                                schneider
                                .schneider_ampacity_table(
                                    is_buried=is_buried,
                                    selection_letter=letter,
                                    conductor_material=material,
                                    insulation_type=insulation,
                                    loaded_conductors=3,
                                )
                            )
                        except ValueError as exc:
                            direct_error = exc
                            direct = None

                        self.assertEqual(
                            adapter_error is None,
                            direct_error is None,
                        )

                        if adapter is not None:
                            self.assertEqual(
                                adapter,
                                direct,
                            )

    def test_engine_uses_only_active_table_sections(self):
        source = inspect.getsource(
            engine
        )

        self.assertNotIn(
            ".get(section, 0)",
            source,
        )

        self.assertIn(
            "for section in available_sections",
            source,
        )

        self.assertIn(
            "ampacity_table_available_sections_mm2",
            source,
        )

    def test_three_phase_uses_three_loaded_conductors(self):
        result = engine.run_premium_cable_sizing(
            input_mode="current",
            current_a=63,
            voltage_v=400,
            power_factor=0.9,
            system_type="three_phase",
            current_type="AC",
            conductor_material="copper",
            insulation_type="xlpe",
            installation_method="perforated_tray",
            ambient_temperature_c=30,
            grouped_circuits=1,
            cable_length_m=10,
            max_voltage_drop_percent=5,
            fault_current_ka=0.5,
            future_margin_percent=0,
            parallel_cables=1,
        )

        self.assertEqual(
            find_key(
                result,
                "ampacity_table_loaded_conductors",
            ),
            3,
        )

        sections = find_key(
            result,
            "ampacity_table_available_sections_mm2",
        )

        self.assertTrue(sections)

        self.assertNotIn(
            800.0,
            sections,
        )

        self.assertNotIn(
            1000.0,
            sections,
        )

    def test_single_phase_uses_two_loaded_conductors(self):
        result = engine.run_premium_cable_sizing(
            input_mode="current",
            current_a=20,
            voltage_v=230,
            power_factor=0.9,
            system_type="single_phase",
            current_type="AC",
            conductor_material="copper",
            insulation_type="xlpe",
            installation_method="wall",
            ambient_temperature_c=30,
            grouped_circuits=1,
            cable_length_m=10,
            max_voltage_drop_percent=5,
            fault_current_ka=0.5,
            future_margin_percent=0,
            parallel_cables=1,
        )

        self.assertEqual(
            find_key(
                result,
                "ampacity_table_loaded_conductors",
            ),
            2,
        )


if __name__ == "__main__":
    unittest.main(
        verbosity=2
    )
