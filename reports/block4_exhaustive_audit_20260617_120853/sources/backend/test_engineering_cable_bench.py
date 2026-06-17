import json
import sys

sys.stdout.reconfigure(encoding="utf-8")

from app.engineering.cable_sizing_premium.cable_sizing_premium_engine import (
    run_premium_cable_sizing,
)

TEST_CASES = [
    {
        "case": "LV_STANDARD_FEEDER",
        "objective": "Validation depart BT standard",
        "input": {
            "input_mode": "kw",
            "power_kw": 45,
            "voltage_v": 400,
            "power_factor": 0.9,
            "efficiency": 0.96,
            "system_type": "three_phase",
            "current_type": "AC",
            "conductor_material": "copper",
            "insulation_type": "xlpe",
            "installation_method": "perforated_tray",
            "ambient_temperature_c": 30,
            "grouped_circuits": 1,
            "cable_length_m": 40,
            "max_voltage_drop_percent": 5,
            "fault_current_ka": 15,
            "fault_duration_s": 0.2,
            "future_margin_percent": 10,
            "thdi_percent": 0,
        },
    },
    {
        "case": "LONG_FEEDER_VOLTAGE_DROP",
        "objective": "Validation chute de tension longue distance",
        "input": {
            "input_mode": "kw",
            "power_kw": 100,
            "voltage_v": 400,
            "power_factor": 0.9,
            "efficiency": 0.96,
            "system_type": "three_phase",
            "current_type": "AC",
            "conductor_material": "copper",
            "insulation_type": "xlpe",
            "installation_method": "conduit",
            "ambient_temperature_c": 35,
            "grouped_circuits": 2,
            "cable_length_m": 250,
            "max_voltage_drop_percent": 3,
            "fault_current_ka": 20,
            "fault_duration_s": 0.5,
            "future_margin_percent": 20,
            "thdi_percent": 10,
        },
    },
    {
        "case": "DATACENTER_MAIN_FEEDER",
        "objective": "Validation gros depart en environnement critique",
        "input": {
            "input_mode": "kw",
            "power_kw": 250,
            "voltage_v": 400,
            "power_factor": 0.9,
            "efficiency": 0.96,
            "system_type": "three_phase",
            "current_type": "AC",
            "conductor_material": "copper",
            "insulation_type": "xlpe",
            "installation_method": "perforated_tray",
            "ambient_temperature_c": 40,
            "grouped_circuits": 3,
            "cable_length_m": 120,
            "max_voltage_drop_percent": 3,
            "fault_current_ka": 36,
            "fault_duration_s": 1,
            "future_margin_percent": 20,
            "thdi_percent": 5,
        },
    },
    {
        "case": "HIGH_FAULT_LEVEL",
        "objective": "Validation tenue thermique court-circuit elevee",
        "input": {
            "input_mode": "kw",
            "power_kw": 160,
            "voltage_v": 400,
            "power_factor": 0.9,
            "efficiency": 0.96,
            "system_type": "three_phase",
            "current_type": "AC",
            "conductor_material": "copper",
            "insulation_type": "xlpe",
            "installation_method": "perforated_tray",
            "ambient_temperature_c": 35,
            "grouped_circuits": 2,
            "cable_length_m": 80,
            "max_voltage_drop_percent": 5,
            "fault_current_ka": 50,
            "fault_duration_s": 1,
            "future_margin_percent": 15,
            "thdi_percent": 0,
        },
    },
    {
        "case": "BURIED_FEEDER",
        "objective": "Validation methode enterree V1",
        "input": {
            "input_mode": "kw",
            "power_kw": 90,
            "voltage_v": 400,
            "power_factor": 0.88,
            "efficiency": 0.95,
            "system_type": "three_phase",
            "current_type": "AC",
            "conductor_material": "copper",
            "insulation_type": "xlpe",
            "installation_method": "buried",
            "ambient_temperature_c": 30,
            "grouped_circuits": 1,
            "cable_length_m": 180,
            "max_voltage_drop_percent": 5,
            "fault_current_ka": 25,
            "fault_duration_s": 0.5,
            "future_margin_percent": 15,
            "thdi_percent": 0,
        },
    },
]

summary = []

for item in TEST_CASES:
    result = run_premium_cable_sizing(**item["input"])
    selected = result.get("selected_cable") or {}

    summary.append({
        "case": item["case"],
        "objective": item["objective"],
        "status": result.get("status"),
        "ib_a": result.get("current"),
        "design_current_a": result.get("required_current_with_margin_a"),
        "selected_solution": selected.get("solution_label"),
        "parallel_count": selected.get("parallel_count"),
        "section_mm2": selected.get("section_mm2"),
        "iz_total_a": selected.get("corrected_ampacity_total_a"),
        "voltage_drop_percent": selected.get("voltage_drop_percent"),
        "short_circuit_withstand_ka": selected.get("short_circuit_withstand_ka"),

        "protection_type": (
            selected.get("protection", {}).get("protection_type")
        ),

        "breaker_rating_a": (
            selected.get("protection", {}).get("rated_current_a")
        ),

        "breaking_capacity_ka": (
            selected.get("protection", {}).get("breaking_capacity_ka")
        ),
        "dominant_constraint": selected.get("dominant_constraint"),
        "constraint_margins": selected.get("constraint_margins"),
        "functional_sizing_drivers": selected.get("functional_sizing_drivers"),
        "compliant_options_count": result.get("optimized_cable", {}).get("compliant_options_count"),
    })

print(json.dumps(summary, indent=2, ensure_ascii=False))





