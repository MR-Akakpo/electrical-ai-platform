from app.engineering.cable_sizing_premium.cable_sizing_premium_engine import run_premium_cable_sizing
import json

cases = [
    {
        "name": "K_BASE_30C_1CIRCUIT_TRAY",
        "input": dict(current_a=100, input_mode="current_a", voltage_v=400,
                      conductor_material="copper", insulation_type="xlpe",
                      installation_method="perforated_tray",
                      ambient_temperature_c=30, grouped_circuits=1,
                      cable_length_m=50, fault_current_ka=36,
                      future_margin_percent=0)
    },
    {
        "name": "K_TEMP_40C",
        "input": dict(current_a=100, input_mode="current_a", voltage_v=400,
                      conductor_material="copper", insulation_type="xlpe",
                      installation_method="perforated_tray",
                      ambient_temperature_c=40, grouped_circuits=1,
                      cable_length_m=50, fault_current_ka=36,
                      future_margin_percent=0)
    },
    {
        "name": "K_GROUP_3_CIRCUITS",
        "input": dict(current_a=100, input_mode="current_a", voltage_v=400,
                      conductor_material="copper", insulation_type="xlpe",
                      installation_method="perforated_tray",
                      ambient_temperature_c=30, grouped_circuits=3,
                      cable_length_m=50, fault_current_ka=36,
                      future_margin_percent=0)
    },
    {
        "name": "K_TEMP40_GROUP3",
        "input": dict(current_a=100, input_mode="current_a", voltage_v=400,
                      conductor_material="copper", insulation_type="xlpe",
                      installation_method="perforated_tray",
                      ambient_temperature_c=40, grouped_circuits=3,
                      cable_length_m=50, fault_current_ka=36,
                      future_margin_percent=0)
    },
]

report = []

for c in cases:
    out = run_premium_cable_sizing(**c["input"])
    sel = out.get("selected_cable") or {}
    report.append({
        "case": c["name"],
        "section": sel.get("solution_label"),
        "base_ampacity_a": sel.get("base_ampacity_a"),
        "corrected_ampacity_one_cable_a": sel.get("corrected_ampacity_one_cable_a"),
        "corrected_ampacity_total_a": sel.get("corrected_ampacity_total_a"),
        "correction_factors": out.get("correction_factors"),
        "checks": sel.get("checks"),
    })

print(json.dumps(report, indent=2, ensure_ascii=False))
