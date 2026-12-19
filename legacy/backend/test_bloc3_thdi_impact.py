from app.engineering.cable_sizing_premium.cable_sizing_premium_engine import run_premium_cable_sizing
import json

base = dict(
    input_mode="current_a",
    current_a=100,
    voltage_v=400,
    system_type="three_phase",
    current_type="AC",
    power_factor=0.9,
    conductor_material="copper",
    insulation_type="xlpe",
    installation_method="perforated_tray",
    ambient_temperature_c=30,
    grouped_circuits=1,
    cable_length_m=30,
    max_voltage_drop_percent=5,
    fault_current_ka=10,
    future_margin_percent=0,
    parallel_cables=1,
)

report = []
for thdi in [0, 5, 15, 25, 40, 60]:
    p = dict(base, thdi_percent=thdi)
    out = run_premium_cable_sizing(**p)
    sel = out.get("selected_cable") or {}
    f = out.get("correction_factors") or {}
    report.append({
        "THDi": thdi,
        "section": sel.get("solution_label"),
        "K_final": out.get("global_correction_factor"),
        "Kn": f.get("Kn"),
        "Iz": sel.get("corrected_ampacity_total_a"),
        "status": out.get("status")
    })

print(json.dumps(report, indent=2, ensure_ascii=False))
