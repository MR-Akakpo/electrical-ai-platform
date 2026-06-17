from app.engineering.cable_sizing_premium.cable_sizing_premium_engine import run_premium_cable_sizing
import json, math

cases = [
    ("MONO_KW_10kW_230V", dict(input_mode="kw", power_kw=10, voltage_v=230, power_factor=0.9, system_type="single_phase", current_type="AC")),
    ("MONO_USEFUL_15kW_230V", dict(input_mode="useful_kw", power_kw=15, voltage_v=230, power_factor=0.85, efficiency=0.92, system_type="single_phase", current_type="AC")),
    ("MONO_KVA_25kVA_230V", dict(input_mode="kva", power_kva=25, voltage_v=230, power_factor=0.9, system_type="single_phase", current_type="AC")),
    ("MONO_CURRENT_63A_230V", dict(input_mode="current_a", current_a=63, voltage_v=230, power_factor=0.9, system_type="single_phase", current_type="AC")),
]

report = []

for name, payload in cases:
    base = dict(
        conductor_material="copper",
        insulation_type="xlpe",
        installation_method="perforated_tray",
        ambient_temperature_c=30,
        grouped_circuits=1,
        cable_length_m=20,
        max_voltage_drop_percent=5,
        fault_current_ka=10,
        future_margin_percent=0,
        parallel_cables=2,
    )
    base.update(payload)
    out = run_premium_cable_sizing(**base)
    selected = out.get("selected_cable") or {}

    report.append({
        "case": name,
        "Ib_A": out.get("design_current_a"),
        "S_kVA": out.get("apparent_power_kva"),
        "Pabs_kW": out.get("derived_power_kw"),
        "section": selected.get("solution_label"),
        "voltage_drop_percent": selected.get("voltage_drop_percent"),
        "status": out.get("status"),
        "alerts": out.get("engineering_alerts"),
    })

print(json.dumps(report, indent=2, ensure_ascii=False))
