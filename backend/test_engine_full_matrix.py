from app.engineering.cable_sizing_premium.cable_sizing_premium_engine import run_premium_cable_sizing
import json

BASE = {
    "input_mode": "kva",
    "power_kva": 300,
    "power_factor": 0.85,
    "voltage_v": 400,
    "system_type": "three_phase",
    "current_type": "AC",
    "conductor_material": "copper",
    "insulation_type": "xlpe",
    "installation_method": "perforated_tray",
    "ambient_temperature_c": 30,
    "grouped_circuits": 1,
    "cable_length_m": 50,
    "max_voltage_drop_percent": 5,
    "fault_current_ka": 25,
    "fault_duration_s": 1,
    "future_margin_percent": 20,
}

TEST_MATRIX = {
    "power_kva": [100, 300, 630, 1000],
    "voltage_v": [230, 400, 690],
    "power_factor": [0.7, 0.85, 0.95, 1],
    "system_type": ["single_phase", "three_phase"],
    "current_type": ["AC", "DC"],
    "conductor_material": ["copper", "aluminum"],
    "insulation_type": ["pvc", "xlpe"],
    "installation_method": ["perforated_tray", "conduit", "buried"],
    "ambient_temperature_c": [30, 40, 50],
    "grouped_circuits": [1, 3, 6],
    "cable_length_m": [20, 50, 120, 250],
    "fault_current_ka": [10, 25, 36, 50],
    "fault_duration_s": [0.2, 1, 3],
    "future_margin_percent": [0, 20, 30],
}

def summarize(name, value, output):
    selected = output.get("selected_cable") or {}
    protection = selected.get("protection") or {}
    icc = output.get("short_circuit_schneider_a50") or {}
    alerts = output.get("engineering_alerts") or []

    return {
        "parameter": name,
        "value": value,
        "status": output.get("status"),
        "Ib_A": output.get("design_current_a"),
        "required_A": output.get("required_current_with_margin_a"),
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
        "Icc_aval_schneider_kA": icc.get("icc_aval_ka"),
        "global_K": output.get("global_correction_factor"),
        "alerts": alerts,
        "issues": detect_issues(output),
    }

def detect_issues(output):
    issues = []
    selected = output.get("selected_cable") or {}
    protection = selected.get("protection") or {}
    input_summary = output.get("input_summary") or {}

    if output.get("status") == "COMPLIANT" and not selected:
        issues.append("STATUS_COMPLIANT_BUT_NO_SELECTED_CABLE")

    if selected:
        ib = output.get("required_current_with_margin_a")
        iz = selected.get("corrected_ampacity_total_a")
        vd = selected.get("voltage_drop_percent")
        vdmax = input_summary.get("max_voltage_drop_percent")
        sc = selected.get("short_circuit_withstand_ka")
        ik = selected.get("fault_current_ka")

        if iz is not None and ib is not None and iz < ib:
            issues.append("AMPACITY_FALSE_COMPLIANCE")

        if vd is not None and vdmax is not None and vd > vdmax:
            issues.append("VOLTAGE_DROP_FALSE_COMPLIANCE")

        if sc is not None and ik is not None and sc < ik:
            issues.append("SHORT_CIRCUIT_FALSE_COMPLIANCE")

        if protection:
            In = protection.get("rated_current_a")
            Icu = protection.get("breaking_capacity_ka")

            if In is not None and ib is not None and In < ib:
                issues.append("BREAKER_IN_LOWER_THAN_IB")

            if In is not None and iz is not None and In > iz:
                issues.append("BREAKER_IN_HIGHER_THAN_IZ")

            if Icu is not None and ik is not None and Icu < ik:
                issues.append("ICU_LOWER_THAN_FAULT_CURRENT")

    if input_summary.get("current_type") == "DC" and output.get("short_circuit_schneider_a50"):
        issues.append("SCHNEIDER_A50_USED_FOR_DC")

    return issues

results = []

for param, values in TEST_MATRIX.items():
    for value in values:
        case = dict(BASE)
        case[param] = value

        if param == "current_type" and value == "DC":
            case["system_type"] = "dc"
            case["voltage_v"] = 48
            case["input_mode"] = "kw"
            case["power_kw"] = 50
            case.pop("power_kva", None)
            case["power_factor"] = None

        try:
            output = run_premium_cable_sizing(**case)
            results.append(summarize(param, value, output))
        except Exception as e:
            results.append({
                "parameter": param,
                "value": value,
                "error": str(e),
            })

print(json.dumps(results, indent=2, ensure_ascii=False))
