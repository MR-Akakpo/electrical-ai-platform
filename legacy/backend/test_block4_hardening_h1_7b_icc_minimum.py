from __future__ import annotations

import math

from app.engineering.short_circuit.schneider_icc_engine import (
    cable_impedance,
    calculate_icc_from_components,
    calculate_icc_min_from_components,
    temperature_corrected_cable_impedance,
)
from app.engineering.cable_sizing_premium.cable_sizing_premium_engine import (
    run_premium_cable_sizing,
)


def base_payload(**overrides):
    payload = {
        "input_mode": "kw",
        "power_kw": 180,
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
        "cable_length_m": 70,
        "max_voltage_drop_percent": 5,
        "icc_source_mode": "auto",
        "icc_min_source_mode": "auto",
        "fault_current_ka": 1,
        "fault_current_min_ka": None,
        "transformer_kva": 630,
        "transformer_uk_percent": 4,
        "transformer_voltage_v": 420,
        "transformer_copper_losses_w": 7800,
        "upstream_network_scc_mva": 500,
        "upstream_network_scc_min_mva": None,
        "upstream_cable_length_m": 5,
        "upstream_cable_section_mm2": 150,
        "upstream_cable_material": "copper",
        "upstream_parallel_count": 3,
        "min_voltage_factor": 0.95,
        "short_circuit_conductor_temperature_c": None,
        "fault_duration_s": 0.1,
        "future_margin_percent": 20,
        "parallel_cables": 1,
    }
    payload.update(overrides)
    return payload


def test_h17b_engine_temperature_correction_and_min_formula() -> None:
    cold = cable_impedance(70, 185, "cuivre", 1, "unipolar_spaced")
    hot = temperature_corrected_cable_impedance(
        70,
        185,
        "cuivre",
        1,
        "unipolar_spaced",
        90,
    )

    assert hot["R_mohm"] > cold["R_mohm"]
    assert hot["X_mohm"] == cold["X_mohm"]
    assert hot["resistance_temperature_factor"] > 1

    maximum = calculate_icc_from_components([cold], 400, 1.05, 1.05)
    minimum = calculate_icc_min_from_components([hot], 400, 0.95)

    assert 0 < minimum["icc_min_ka"] < maximum["icc_max_ka"]
    assert minimum["c_min_factor"] == 0.95


def test_h17b_auto_min_is_calculated_with_traceable_assumptions() -> None:
    result = run_premium_cable_sizing(**base_payload())
    calculation = result["icc_min_end_calculation"]

    assert result["selected_cable"] is not None
    assert result["icc_min_end_ka"] is not None
    assert calculation["status"] in {"CALCULATED", "CALCULATED_WITH_ASSUMPTIONS"}
    assert calculation["method"] == "H1.7_A48_MINIMUM_END_OF_CIRCUIT"
    assert calculation["a50_used_as_minimum"] is False
    assert calculation["is_minimum_fault_current"] is True
    assert calculation["value_ka"] == result["icc_min_end_ka"]
    assert 0 < result["icc_min_end_ka"] < result["effective_icc_amont_ka"]

    # With no declared upstream minimum SCC and default conductor temperature,
    # the result must be calculated but explicitly assumption-based.
    assert calculation["status"] == "CALCULATED_WITH_ASSUMPTIONS"
    assumption_codes = {item["code"] for item in calculation["assumptions"]}
    assert "UPSTREAM_NETWORK_SCC_MIN_NOT_DECLARED" in assumption_codes
    assert "SHORT_CIRCUIT_CONDUCTOR_TEMPERATURE_INFERRED" in assumption_codes


def test_h17b_auto_min_can_be_calculated_without_assumptions_when_declared() -> None:
    result = run_premium_cable_sizing(**base_payload(
        upstream_network_scc_min_mva=250,
        short_circuit_conductor_temperature_c=90,
    ))
    calculation = result["icc_min_end_calculation"]

    assert result["selected_cable"] is not None
    assert calculation["status"] == "CALCULATED"
    assert calculation["assumptions"] == []
    assert calculation["final_trip_proof_available"] is True
    assert calculation["engineering_review_required"] is False
    assert result["icc_min_end_ka"] == calculation["value_ka"]


def test_h17b_min_decreases_when_length_or_temperature_increases() -> None:
    short = run_premium_cable_sizing(**base_payload(
        cable_length_m=30,
        upstream_network_scc_min_mva=250,
        short_circuit_conductor_temperature_c=70,
    ))
    long = run_premium_cable_sizing(**base_payload(
        cable_length_m=100,
        upstream_network_scc_min_mva=250,
        short_circuit_conductor_temperature_c=70,
    ))
    cool = run_premium_cable_sizing(**base_payload(
        cable_length_m=70,
        upstream_network_scc_min_mva=250,
        short_circuit_conductor_temperature_c=20,
    ))
    hot = run_premium_cable_sizing(**base_payload(
        cable_length_m=70,
        upstream_network_scc_min_mva=250,
        short_circuit_conductor_temperature_c=90,
    ))

    assert short["icc_min_end_ka"] > long["icc_min_end_ka"]
    assert cool["icc_min_end_ka"] > hot["icc_min_end_ka"]


def test_h17b_non_compliant_without_selected_cable_keeps_min_not_calculated() -> None:
    result = run_premium_cable_sizing(**base_payload(
        power_kw=500,
        cable_length_m=40,
        transformer_kva=1600,
        transformer_uk_percent=6,
        transformer_copper_losses_w=18000,
        upstream_cable_section_mm2=240,
        upstream_parallel_count=4,
        parallel_cables=1,
        upstream_network_scc_min_mva=250,
        short_circuit_conductor_temperature_c=90,
    ))

    assert result["selected_cable"] is None
    assert result["icc_min_end_ka"] is None
    assert result["icc_min_end_calculation"]["status"] == "NOT_CALCULATED"
    assert result["icc_min_end_calculation"]["a50_used_as_minimum"] is False


def test_h17b_manual_min_is_preserved_exactly() -> None:
    result = run_premium_cable_sizing(**base_payload(
        icc_source_mode="manual",
        icc_min_source_mode="manual",
        fault_current_ka=18.5,
        fault_current_min_ka=2.4,
        transformer_kva=None,
        transformer_uk_percent=None,
        transformer_voltage_v=None,
        transformer_copper_losses_w=None,
        upstream_network_scc_mva=None,
        upstream_network_scc_min_mva=None,
        upstream_cable_length_m=0,
    ))

    assert result["effective_icc_amont_ka"] == 18.5
    assert result["icc_min_end_ka"] == 2.4
    assert result["icc_min_end_calculation"]["status"] == "MANUAL_DECLARED"
    assert result["icc_min_end_calculation"]["a50_used_as_minimum"] is False


def test_h17b_a50_remains_downstream_maximum_not_minimum() -> None:
    result = run_premium_cable_sizing(**base_payload(
        upstream_network_scc_min_mva=250,
        short_circuit_conductor_temperature_c=90,
    ))

    a50 = result["short_circuit_schneider_a50"]
    minimum = result["icc_min_end_calculation"]

    assert a50["is_minimum_fault_current"] is False
    assert a50["role"] == "DOWNSTREAM_PROSPECTIVE_MAXIMUM_SCREENING"
    assert minimum["a50_used_as_minimum"] is False
    assert minimum["value_ka"] != a50["icc_aval_ka"]
