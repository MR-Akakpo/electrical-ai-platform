from app.engineering.cable_sizing_premium.cable_sizing_premium_engine import run_premium_cable_sizing
import json

cases = [
    {
        "case": "DC_POWER_48V_10kW",
        "payload": dict(
            input_mode="kw",
            power_kw=10,
            voltage_v=48,
            current_type="DC",
            system_type="dc",
            conductor_material="copper",
            insulation_type="xlpe",
            installation_method="perforated_tray",
            cable_length_m=10,
            max_voltage_drop_percent=3,
            fault_current_ka=5,
            future_margin_percent=0,
            parallel_cables=4,
        ),
        "expected_ib": 208.33
    },
    {
        "case": "DC_CURRENT_48V_200A",
        "payload": dict(
            input_mode="current_a",
            current_a=200,
            voltage_v=48,
            current_type="DC",
            system_type="dc",
            conductor_material="copper",
            insulation_type="xlpe",
            installation_method="perforated_tray",
            cable_length_m=10,
            max_voltage_drop_percent=3,
            fault_current_ka=5,
            future_margin_percent=0,
            parallel_cables=4,
        ),
        "expected_ib": 200
    },
    {
        "case": "DC_POWER_220V_50kW",
        "payload": dict(
            input_mode="kw",
            power_kw=50,
            voltage_v=220,
            current_type="DC",
            system_type="dc",
            conductor_material="copper",
            insulation_type="xlpe",
            installation_method="perforated_tray",
            cable_length_m=30,
            max_voltage_drop_percent=3,
            fault_current_ka=10,
            future_margin_percent=0,
            parallel_cables=4,
        ),
        "expected_ib": 227.27
    }
]

report = []

for c in cases:
    out = run_premium_cable_sizing(**c["payload"])
    selected = out.get("selected_cable") or {}
    ib = out.get("design_current_a")
    expected = c["expected_ib"]

    report.append({
        "case": c["case"],
        "status": "PASS" if abs(ib - expected) <= 0.2 else "FAIL",
        "expected_Ib_A": expected,
        "got_Ib_A": ib,
        "solution": selected.get("solution_label"),
        "voltage_drop_percent": selected.get("voltage_drop_percent"),
        "short_circuit_schneider_a50": out.get("short_circuit_schneider_a50"),
        "alerts": out.get("engineering_alerts"),
    })

print(json.dumps(report, indent=2, ensure_ascii=False))

if any(r["status"] == "FAIL" for r in report):
    raise SystemExit("DC_CALCULATION_FAILED")

print("\nALL_DC_BASIC_CALCULATIONS_PASS")
