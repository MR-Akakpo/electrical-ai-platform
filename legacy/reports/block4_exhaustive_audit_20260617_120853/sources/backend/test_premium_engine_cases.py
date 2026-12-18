from app.engineering.cable_sizing_premium.cable_sizing_premium_engine import (
    run_premium_cable_sizing,
    calculate_design_current,
)
import math
import json

def approx(a, b, tol=0.5):
    return abs(float(a) - float(b)) <= tol

cases = []

# CAS 1 : 300 kVA triphasé 400 V
cases.append({
    "name": "300_kVA_400V_tri",
    "input": {
        "input_mode": "kva",
        "power_kva": 300,
        "power_factor": 0.85,
        "voltage_v": 400,
        "system_type": "three_phase",
        "current_type": "AC",
        "cable_length_m": 120,
        "fault_current_ka": 36,
        "future_margin_percent": 20,
        "ambient_temperature_c": 40,
        "grouped_circuits": 3,
    },
    "expected_ib": 300000 / (math.sqrt(3) * 400),
})

# CAS 2 : 250 kW triphasé 400 V cosphi 0.85
cases.append({
    "name": "250_kW_400V_tri_pf085",
    "input": {
        "input_mode": "kw",
        "power_kw": 250,
        "power_factor": 0.85,
        "voltage_v": 400,
        "system_type": "three_phase",
        "current_type": "AC",
        "cable_length_m": 120,
        "fault_current_ka": 36,
        "future_margin_percent": 20,
    },
    "expected_ib": 250000 / (math.sqrt(3) * 400 * 0.85),
})

# CAS 3 : courant direct 500 A
cases.append({
    "name": "current_500A",
    "input": {
        "input_mode": "current_a",
        "current_a": 500,
        "voltage_v": 400,
        "system_type": "three_phase",
        "current_type": "AC",
        "cable_length_m": 80,
        "fault_current_ka": 25,
        "future_margin_percent": 20,
    },
    "expected_ib": 500,
})

# CAS 4 : DC 100 kW 48 V
cases.append({
    "name": "dc_100kW_48V",
    "input": {
        "input_mode": "kw",
        "power_kw": 100,
        "voltage_v": 48,
        "system_type": "dc",
        "current_type": "DC",
        "cable_length_m": 20,
        "fault_current_ka": 10,
        "future_margin_percent": 20,
    },
    "expected_ib": 100000 / 48,
})

results = []

for case in cases:
    try:
        output = run_premium_cable_sizing(**case["input"])
        ib = output.get("design_current_a")
        selected = output.get("selected_cable") or {}
        icc = output.get("short_circuit_schneider_a50") or {}
        breaking = output.get("breaking_capacity_schneider_check") or {}
        alerts = output.get("engineering_alerts", [])

        item = {
            "case": case["name"],
            "expected_ib": round(case["expected_ib"], 2),
            "actual_ib": ib,
            "ib_ok": approx(ib, case["expected_ib"]),
            "status": output.get("status"),
            "selected_solution": selected.get("solution_label"),
            "selected_section_mm2": selected.get("section_mm2"),
            "parallel_count": selected.get("parallel_count"),
            "voltage_drop_percent": selected.get("voltage_drop_percent"),
            "short_circuit_withstand_ka": selected.get("short_circuit_withstand_ka"),
            "input_summary": output.get("input_summary"),
            "apparent_power_kva": output.get("apparent_power_kva"),
            "derived_power_kw": output.get("derived_power_kw"),
            "icc_amont_input_ka": case["input"].get("fault_current_ka"),
            "icc_aval_schneider_ka": icc.get("icc_aval_ka"),
            "icu_ka": breaking.get("breaking_capacity_ka"),
            "breaking_status": breaking.get("status"),
            "engineering_alerts": alerts,
        }
    except Exception as e:
        item = {
            "case": case["name"],
            "error": str(e),
        }

    results.append(item)

print(json.dumps(results, indent=2, ensure_ascii=False))
