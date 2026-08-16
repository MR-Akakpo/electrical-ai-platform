
from __future__ import annotations

import json
import math
import unittest
from pathlib import Path
from typing import Any

from app.api.routes.premium_cable_sizing_routes import (
    premium_cable_sizing_analysis,
)
from app.schemas.premium_cable_sizing_schema import (
    PremiumCableSizingRequest,
)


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


def walk_values(value: Any, path: tuple[str, ...] = ()):
    if isinstance(value, dict):
        for key, item in value.items():
            yield from walk_values(item, path + (str(key),))
        return

    if isinstance(value, list):
        for index, item in enumerate(value):
            yield from walk_values(item, path + (str(index),))
        return

    yield path, value


def positive_values_for_token(value: Any, token: str) -> list[float]:
    found: list[float] = []

    for path, item in walk_values(value):
        path_text = ".".join(path).lower()

        if (
            token in path_text
            and isinstance(item, (int, float))
            and not isinstance(item, bool)
            and float(item) > 0
        ):
            found.append(float(item))

    return found


CASES = {
    "three_phase_motor_copper": {
        "input_mode": "kw",
        "power_kw": 250,
        "power_kva": 300,
        "current_a": 450,
        "voltage_v": 400,
        "frequency_hz": 50,
        "power_factor": 0.9,
        "efficiency": 0.96,
        "current_type": "AC",
        "system_type": "three_phase",
        "conductor_material": "Cuivre",
        "insulation_type": "XLPE",
        "installation_method": "perforated_tray",
        "ambient_temperature_c": 40,
        "grouped_circuits": 3,
        "cable_length_m": 120,
        "max_voltage_drop_percent": 3,
        "icc_source_mode": "manual",
        "fault_current_ka": 36,
        "fault_duration_s": 0.1,
        "inrush_current_multiplier": 6,
        "inrush_duration_ms": 1000,
        "motor_starting_method": "direct_on_line",
        "earthing_system": "TN-S",
        "load_type": "motor",
        "environment": "industrial",
        "future_margin_percent": 20,
        "parallel_cables": 1,
    },
    "single_phase_standard_load": {
        "input_mode": "kw",
        "power_kw": 8,
        "voltage_v": 230,
        "frequency_hz": 50,
        "power_factor": 0.95,
        "current_type": "AC",
        "system_type": "single_phase",
        "conductor_material": "copper",
        "insulation_type": "xlpe",
        "installation_method": "wall",
        "ambient_temperature_c": 30,
        "grouped_circuits": 1,
        "cable_length_m": 30,
        "max_voltage_drop_percent": 3,
        "icc_source_mode": "manual",
        "fault_current_ka": 6,
        "fault_duration_s": 0.2,
        "earthing_system": "TN-S",
        "load_type": "standard",
        "environment": "building",
        "future_margin_percent": 15,
        "parallel_cables": 1,
    },
    "three_phase_aluminium": {
        "input_mode": "kw",
        "power_kw": 60,
        "voltage_v": 400,
        "frequency_hz": 50,
        "power_factor": 0.9,
        "current_type": "AC",
        "system_type": "three_phase",
        "conductor_material": "aluminium",
        "insulation_type": "xlpe",
        "installation_method": "perforated_tray",
        "ambient_temperature_c": 35,
        "grouped_circuits": 2,
        "cable_length_m": 80,
        "max_voltage_drop_percent": 5,
        "icc_source_mode": "manual",
        "fault_current_ka": 10,
        "fault_duration_s": 0.5,
        "earthing_system": "TN-S",
        "load_type": "standard",
        "environment": "industrial",
        "future_margin_percent": 20,
        "parallel_cables": 1,
    },
    "buried_three_phase": {
        "input_mode": "kw",
        "power_kw": 30,
        "voltage_v": 400,
        "frequency_hz": 50,
        "power_factor": 0.9,
        "current_type": "AC",
        "system_type": "three_phase",
        "conductor_material": "copper",
        "insulation_type": "xlpe",
        "installation_method": "buried",
        "ambient_temperature_c": 30,
        "grouped_circuits": 1,
        "buried_spacing": "touching",
        "buried_layers": 1,
        "soil_nature": "normal",
        "soil_temperature_c": 20,
        "cable_length_m": 70,
        "max_voltage_drop_percent": 5,
        "icc_source_mode": "manual",
        "fault_current_ka": 8,
        "fault_duration_s": 0.5,
        "earthing_system": "TN-S",
        "load_type": "standard",
        "environment": "outdoor",
        "future_margin_percent": 20,
        "parallel_cables": 1,
    },
    "direct_current_load": {
        "input_mode": "current",
        "current_a": 80,
        "voltage_v": 110,
        "frequency_hz": 50,
        "power_factor": None,
        "current_type": "DC",
        "system_type": "dc",
        "conductor_material": "copper",
        "insulation_type": "xlpe",
        "installation_method": "perforated_tray",
        "ambient_temperature_c": 30,
        "grouped_circuits": 1,
        "cable_length_m": 25,
        "max_voltage_drop_percent": 3,
        "icc_source_mode": "manual",
        "fault_current_ka": 5,
        "fault_duration_s": 0.1,
        "earthing_system": "not_specified",
        "load_type": "dc_load",
        "environment": "industrial",
        "dc_time_constant_ms": 10,
        "dc_poles_in_series": 2,
        "dc_grounding": "isolated",
        "future_margin_percent": 15,
        "parallel_cables": 1,
    },
}


class CableSizingReleaseCandidateTests(unittest.TestCase):
    def test_frontend_operational_status_is_explicit(self):
        source = FORM_FILE.read_text(encoding="utf-8-sig")

        for marker in (
            "CABLE_SIZING_OPERATIONAL_STATUS_V1",
            "Calcul opérationnel complet",
            "NF C 15-100-1:2024 — aperçu uniquement",
            "PRÊT AU CALCUL",
            "APERÇU UNIQUEMENT",
        ):
            self.assertIn(marker, source)

        self.assertRegex(
            source,
            r"disabled=\{\s*"
            r"loading\s*\|\|\s*"
            r"(?:!automaticIccInputReady\s*\|\|\s*)?"
            r"formData\.standard_profile\s*===\s*"
            r"[\"']NF_C15_100_2024[\"']\s*"
            r"\}",
        )

    def test_operational_cases_end_to_end(self):
        summaries = {}

        for name, payload in CASES.items():
            with self.subTest(case=name):
                model = PremiumCableSizingRequest(**payload)
                result = premium_cable_sizing_analysis(model)

                self.assertIsInstance(result, dict)
                self.assertTrue(result)

                json.dumps(
                    result,
                    ensure_ascii=False,
                    allow_nan=False,
                )

                for path, item in walk_values(result):
                    if isinstance(item, float):
                        self.assertTrue(
                            math.isfinite(item),
                            f"Non-finite number at {'.'.join(path)}",
                        )

                sections = positive_values_for_token(
                    result,
                    "section",
                )
                currents = positive_values_for_token(
                    result,
                    "current",
                )

                self.assertTrue(
                    sections,
                    "No positive cable section found",
                )
                self.assertTrue(
                    currents,
                    "No positive current value found",
                )

                factors = result.get("correction_factors")
                self.assertIsInstance(factors, dict)
                self.assertTrue(factors)

                summaries[name] = {
                    "sections": sorted(set(sections))[:8],
                    "currents": sorted(set(currents))[:8],
                    "top_level_keys": sorted(result.keys()),
                }

        print()
        print(
            json.dumps(
                {"release_candidate_cases": summaries},
                ensure_ascii=False,
                indent=2,
            )
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
