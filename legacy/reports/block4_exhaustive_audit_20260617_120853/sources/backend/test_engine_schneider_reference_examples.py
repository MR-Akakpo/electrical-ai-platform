from app.engineering.cable_sizing_premium.cable_sizing_premium_engine import run_premium_cable_sizing
import json

cases = [
    {
        "test": "ENGINE_SCHNEIDER_5237_NON_BURIED_CU",
        "payload": dict(
            input_mode="current_a",
            current_a=58,
            voltage_v=400,
            current_type="AC",
            system_type="three_phase",
            conductor_material="copper",
            insulation_type="xlpe",
            installation_method="perforated_tray",
            ambient_temperature_c=40,
            grouped_circuits=5,
            thdi_percent=20,
            cable_length_m=1,
            max_voltage_drop_percent=100,
            fault_current_ka=10,
            future_margin_percent=0,
            parallel_cables=1,
        ),
        "expected": {"section": 25, "K": 0.573}
    },
    {
        "test": "ENGINE_SCHNEIDER_5237_NON_BURIED_AL",
        "payload": dict(
            input_mode="current_a",
            current_a=58,
            voltage_v=400,
            current_type="AC",
            system_type="three_phase",
            conductor_material="aluminum",
            insulation_type="xlpe",
            installation_method="perforated_tray",
            ambient_temperature_c=40,
            grouped_circuits=5,
            thdi_percent=20,
            cable_length_m=1,
            max_voltage_drop_percent=100,
            fault_current_ka=10,
            future_margin_percent=0,
            parallel_cables=1,
        ),
        "expected": {"section": 35, "K": 0.573}
    },
    {
        "test": "ENGINE_SCHNEIDER_52GK_BURIED_CU",
        "payload": dict(
            input_mode="current_a",
            current_a=58,
            voltage_v=400,
            current_type="AC",
            system_type="three_phase",
            conductor_material="copper",
            insulation_type="xlpe",
            installation_method="in_conduits",
            buried_spacing="0.25m",
            grouped_circuits=2,
            soil_nature="humid",
            soil_temperature_c=25,
            ambient_temperature_c=30,
            thdi_percent=0,
            cable_length_m=1,
            max_voltage_drop_percent=100,
            fault_current_ka=10,
            future_margin_percent=0,
            parallel_cables=1,
        ),
        "expected": {"section": 16, "K": 0.573}
    },
    {
        "test": "ENGINE_SCHNEIDER_52GK_BURIED_AL",
        "payload": dict(
            input_mode="current_a",
            current_a=58,
            voltage_v=400,
            current_type="AC",
            system_type="three_phase",
            conductor_material="aluminum",
            insulation_type="xlpe",
            installation_method="in_conduits",
            buried_spacing="0.25m",
            grouped_circuits=2,
            soil_nature="humid",
            soil_temperature_c=25,
            ambient_temperature_c=30,
            thdi_percent=0,
            cable_length_m=1,
            max_voltage_drop_percent=100,
            fault_current_ka=10,
            future_margin_percent=0,
            parallel_cables=1,
        ),
        "expected": {"section": 25, "K": 0.573}
    }
]

report = []

for c in cases:
    out = run_premium_cable_sizing(**c["payload"])
    sel = out.get("selected_cable") or {}

    section = sel.get("section_mm2")
    k = out.get("global_correction_factor")

    checks = {
        "section": section == c["expected"]["section"],
        "K": abs(float(k) - c["expected"]["K"]) <= 0.01,
    }

    report.append({
        "test": c["test"],
        "status": "PASS" if all(checks.values()) else "FAIL",
        "expected": c["expected"],
        "got": {
            "section": section,
            "solution": sel.get("solution_label"),
            "K": k,
            "Iz_total_A": sel.get("corrected_ampacity_total_a"),
            "voltage_drop_percent": sel.get("voltage_drop_percent"),
            "status": out.get("status"),
            "correction_factors": out.get("correction_factors"),
        },
        "checks": checks
    })

print(json.dumps(report, indent=2, ensure_ascii=False))

if any(r["status"] == "FAIL" for r in report):
    raise SystemExit("ENGINE_SCHNEIDER_REFERENCE_TESTS_FAILED")

print("\nALL_ENGINE_SCHNEIDER_REFERENCE_TESTS_PASS")
