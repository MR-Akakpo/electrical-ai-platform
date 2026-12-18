
from __future__ import annotations

import inspect

from app.engineering.cable_sizing_premium.cable_sizing_premium_engine import (
    run_premium_cable_sizing,
)
from app.engineering.protection_engineering import (
    build_protection_engineering_result,
)
from app.schemas.premium_cable_sizing_schema import PremiumCableSizingRequest


def request_payload() -> dict:
    return {
        "input_mode": "kw",
        "power_kw": 15.0,
        "power_kva": None,
        "current_a": None,
        "voltage_v": 400.0,
        "frequency_hz": 50.0,
        "power_factor": 0.9,
        "system_type": "three_phase",
        "current_type": "AC",
        "conductor_material": "copper",
        "insulation_type": "xlpe",
        "installation_method": "perforated_tray",
        "ambient_temperature_c": 30.0,
        "grouped_circuits": 1,
        "buried_spacing": "touching",
        "buried_layers": 1,
        "soil_nature": "normal",
        "soil_temperature_c": 20.0,
        "cable_length_m": 25.0,
        "max_voltage_drop_percent": 5.0,
        "icc_source_mode": "manual",
        "source_type": "transformer",
        "fault_current_ka": 10.0,
        "transformer_kva": None,
        "transformer_uk_percent": None,
        "transformer_voltage_v": None,
        "transformer_copper_losses_w": None,
        "upstream_network_scc_mva": None,
        "upstream_cable_length_m": 0.0,
        "upstream_cable_section_mm2": 240.0,
        "upstream_cable_material": "copper",
        "upstream_parallel_count": 1,
        "fault_current_min_ka": None,
        "fault_duration_s": 1.0,
        "inrush_current_multiplier": 2.0,
        "inrush_duration_ms": 5.0,
        "motor_starting_method": None,
        "external_overload_protection": None,
        "earthing_system": "not_specified",
        "load_type": "standard",
        "environment": "not_specified",
        "criticality": "standard",
        "duty_mode": "continuous",
        "redundancy": "none",
        "arc_flash_risk": "not_specified",
        "thdi_percent": 0.0,
        "neutral_present": None,
        "neutral_oversizing_percent": 0.0,
        "dc_time_constant_ms": None,
        "dc_poles_in_series": None,
        "dc_grounding": "not_specified",
        "earth_electrode_resistance_ohm": None,
        "manufacturer_product_reference": None,
        "trip_unit_settings_complete": None,
        "upstream_protection_reference": None,
        "upstream_protection_settings_complete": None,
        "future_margin_percent": 20.0,
        "efficiency": None,
        "parallel_cables": 1,
    }


model = PremiumCableSizingRequest(**request_payload())
payload = model.model_dump()
parameters = inspect.signature(run_premium_cable_sizing).parameters

unexpected = sorted(set(payload) - set(parameters))
assert not unexpected, unexpected
assert model.icc_source_mode == "manual"
assert model.earthing_system == "not_specified"
assert model.environment == "not_specified"

result = run_premium_cable_sizing(**payload)

assert result["legacy_cable_status"] in {"COMPLIANT", "NON_COMPLIANT"}
assert result["status"] != "COMPLIANT"
assert result["decision_summary"]["contract_version"] == "BLOCK4_PROTECTION_CONTRACT_V1"
assert result["input_summary"]["icc_source_mode"] == "manual"
assert result["icc_amont_calculation"]["fallback_used"] is False

if result["selected_cable"] is not None:
    engineering = result["protection_engineering"]
    assert engineering["decision"]["status"] == result["protection_status"]
    assert engineering["traceability"]["contract_version"] == "BLOCK4_PROTECTION_CONTRACT_V1"
    assert engineering["traceability"]["input_origins"]["fault_current_max_ka"] == "manual"

automatic = request_payload()
automatic.update(
    {
        "icc_source_mode": "auto",
        "fault_current_ka": 1.0,
        "transformer_kva": 630.0,
        "transformer_uk_percent": 4.0,
        "transformer_voltage_v": 400.0,
        "transformer_copper_losses_w": 0.0,
        "upstream_network_scc_mva": 500.0,
    }
)
automatic_model = PremiumCableSizingRequest(**automatic)
automatic_result = run_premium_cable_sizing(**automatic_model.model_dump())

automatic_calculation = automatic_result["icc_amont_calculation"]
assert automatic_calculation["fallback_used"] is False
assert automatic_calculation["status"] == "CALCULATED"
assert automatic_calculation["mode"] == "automatic_schneider_a48"
assert automatic_result["icc_amont_input_ka"] == 1.0
assert automatic_result["effective_icc_amont_ka"] != 1.0
assert automatic_result["status"] != "VERIFIED"

direct = build_protection_engineering_result(
    current_type="AC",
    load_type="standard",
    selected_protection={
        "protection_type": "MCB",
        "rated_current_a": 32,
        "breaking_capacity_ka": 10,
        "icu_ge_ik": True,
        "compliant": True,
    },
    design_current_a=24,
    corrected_ampacity_a=40,
    fault_current_max_ka=6,
    fault_current_min_ka=0.5,
    design_fault_duration_s=0.1,
    inrush_current_multiplier=4,
    inrush_duration_ms=5,
    motor_starting_method=None,
    external_overload_protection=None,
    voltage_v=400,
    system_type="three_phase",
    frequency_hz=50,
    earthing_system="TN-S",
    environment="industrial",
    source_type="transformer",
    criticality="standard",
    duty_mode="continuous",
    redundancy="none",
    thdi_percent=5,
    neutral_present=True,
    neutral_oversizing_percent=0,
    arc_flash_risk="low",
    fault_current_max_source="manual",
    fault_current_min_source="USER_INPUT",
)

assert direct["decision"]["status"] != "VERIFIED"
assert direct["decision"]["is_final"] is False
assert direct["traceability"]["input_origins"]["fault_current_max_ka"] == "manual"
assert direct["coverage_summary"]["applicable_count"] >= direct["coverage_summary"]["verified_count"]
assert "not_applicable_count" in direct["coverage_summary"]

print("BLOCK4_PHASE1_CONTRACT_STATUS_TRACEABILITY_OK")
