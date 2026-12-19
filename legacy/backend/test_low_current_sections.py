from app.engineering.cable_sizing_premium.cable_sizing_premium_engine import run_premium_cable_sizing
import json

cases = []

for current in [5, 10, 16, 20, 25, 32, 40, 63, 80, 100, 125]:
    cases.append({
        "name": f"{current}A_short_20m_ik3ka",
        "input": {
            "input_mode": "current_a",
            "current_a": current,
            "voltage_v": 400,
            "system_type": "three_phase",
            "current_type": "AC",
            "conductor_material": "copper",
            "insulation_type": "xlpe",
            "installation_method": "perforated_tray",
            "ambient_temperature_c": 30,
            "grouped_circuits": 1,
            "cable_length_m": 20,
            "max_voltage_drop_percent": 5,
            "fault_current_ka": 3,
            "fault_duration_s": 1,
            "future_margin_percent": 0,
            "parallel_cables": 1,
        }
    })

for current in [5, 10, 16, 20, 25, 32, 40, 63, 80, 100, 125]:
    cases.append({
        "name": f"{current}A_long_150m_ik3ka",
        "input": {
            "input_mode": "current_a",
            "current_a": current,
            "voltage_v": 400,
            "system_type": "three_phase",
            "current_type": "AC",
            "conductor_material": "copper",
            "insulation_type": "xlpe",
            "installation_method": "perforated_tray",
            "ambient_temperature_c": 30,
            "grouped_circuits": 1,
            "cable_length_m": 150,
            "max_voltage_drop_percent": 5,
            "fault_current_ka": 3,
            "fault_duration_s": 1,
            "future_margin_percent": 0,
            "parallel_cables": 1,
        }
    })

results = []

for case in cases:
    out = run_premium_cable_sizing(**case["input"])
    selected = out.get("selected_cable") or {}
    protection = selected.get("protection") or {}

    results.append({
        "case": case["name"],
        "Ib_A": out.get("design_current_a"),
        "required_A": out.get("required_current_with_margin_a"),
        "status": out.get("status"),
        "solution": selected.get("solution_label"),
        "section_mm2": selected.get("section_mm2"),
        "parallel": selected.get("parallel_count"),
        "Iz_total_A": selected.get("corrected_ampacity_total_a"),
        "voltage_drop_percent": selected.get("voltage_drop_percent"),
        "sc_withstand_ka": selected.get("short_circuit_withstand_ka"),
        "fault_current_ka": selected.get("fault_current_ka"),
        "protection": protection.get("protection_type"),
        "In_A": protection.get("rated_current_a"),
        "Icu_kA": protection.get("breaking_capacity_ka"),
        "dominant_constraint": selected.get("dominant_constraint"),
        "drivers": selected.get("functional_sizing_drivers"),
        "rejection_reasons": selected.get("rejection_reasons"),
    })

print(json.dumps(results, indent=2, ensure_ascii=False))
