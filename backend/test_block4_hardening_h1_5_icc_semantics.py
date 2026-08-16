from pathlib import Path

import pytest

from app.engineering.cable_sizing_premium.cable_sizing_premium_engine import (
    run_premium_cable_sizing,
)


ROOT = Path(__file__).resolve().parents[1]
ENGINE = (
    ROOT
    / "backend/app/engineering/cable_sizing_premium/"
    "cable_sizing_premium_engine.py"
)


def auto_payload() -> dict[str, object]:
    return {
        "input_mode": "kw",
        "power_kw": 80,
        "voltage_v": 400,
        "frequency_hz": 50,
        "power_factor": 0.9,
        "system_type": "three_phase",
        "current_type": "AC",
        "conductor_material": "copper",
        "insulation_type": "xlpe",
        "installation_method": "perforated_tray",
        "ambient_temperature_c": 30,
        "grouped_circuits": 1,
        "cable_length_m": 25,
        "max_voltage_drop_percent": 5,
        "icc_source_mode": "auto",
        "fault_current_ka": 1,
        "transformer_kva": 630,
        "transformer_uk_percent": 4,
        "fault_duration_s": 0.1,
        "future_margin_percent": 20,
        "parallel_cables": 1,
    }


def test_source_forbids_a50_as_minimum_current() -> None:
    source = ENGINE.read_text(encoding="utf-8-sig")

    assert "SCHNEIDER_A50_CABLE_END_CALCULATION" not in source
    assert (
        "effective_fault_current_min_ka = "
        "candidate_schneider_icc"
    ) not in source
    assert (
        'thermal_fault_current_ka = '
        'candidate_schneider_icc.get("icc_aval_ka"'
    ) not in source


def test_source_qualifies_a50_as_downstream_maximum() -> None:
    source = ENGINE.read_text(encoding="utf-8-sig")

    assert "DOWNSTREAM_PROSPECTIVE_MAXIMUM_SCREENING" in source
    assert '["is_minimum_fault_current"] = False' in source
    assert '"a50_used_as_minimum": False' in source


def test_auto_mode_without_independent_minimum_stays_fail_closed() -> None:
    result = run_premium_cable_sizing(**auto_payload())

    minimum = result["icc_min_end_calculation"]
    assert minimum["status"] in {
        "CALCULATED",
        "CALCULATED_WITH_ASSUMPTIONS",
    }
    assert minimum["a50_used_as_minimum"] is False
    assert result["icc_min_end_ka"] is not None
    assert result["icc_min_end_ka"] > 0
    assert result["icc_min_end_ka"] < result["effective_icc_amont_ka"]

def test_independent_minimum_input_is_traced_only_as_user_input() -> None:
    payload = auto_payload()
    payload["fault_current_min_ka"] = 2.0

    result = run_premium_cable_sizing(**payload)
    minimum = result["icc_min_end_calculation"]

    assert minimum["status"] in {"USER_INPUT", "MANUAL_DECLARED"}
    assert minimum["a50_used_as_minimum"] is False
    assert abs(result["icc_min_end_ka"] - 2.0) < 1e-9
