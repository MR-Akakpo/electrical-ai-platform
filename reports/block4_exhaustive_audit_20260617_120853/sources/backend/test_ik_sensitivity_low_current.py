from app.engineering.cable_sizing_premium.cable_sizing_premium_engine import run_premium_cable_sizing
import json

results = []

for ik in [0.3, 0.5, 1, 1.5, 2, 3, 5, 10]:
    out = run_premium_cable_sizing(
        input_mode="current_a",
        current_a=5,
        voltage_v=400,
        system_type="three_phase",
        current_type="AC",
        conductor_material="copper",
        insulation_type="xlpe",
        installation_method="perforated_tray",
        ambient_temperature_c=30,
        grouped_circuits=1,
        cable_length_m=20,
        max_voltage_drop_percent=5,
        fault_current_ka=ik,
        fault_duration_s=1,
        future_margin_percent=0,
        parallel_cables=1,
    )

    selected = out.get("selected_cable") or {}
    protection = selected.get("protection") or {}

    results.append({
        "Ik_kA": ik,
        "solution": selected.get("solution_label"),
        "section_mm2": selected.get("section_mm2"),
        "Iz_A": selected.get("corrected_ampacity_total_a"),
        "voltage_drop_percent": selected.get("voltage_drop_percent"),
        "sc_withstand_ka": selected.get("short_circuit_withstand_ka"),
        "effective_fault_duration_s": selected.get("effective_fault_duration_s"),
        "protection": protection.get("protection_type"),
        "In_A": protection.get("rated_current_a"),
        "Icu_kA": protection.get("breaking_capacity_ka"),
        "dominant_constraint": selected.get("dominant_constraint"),
        "drivers": selected.get("functional_sizing_drivers"),
        "rejection_reasons": selected.get("rejection_reasons"),
    })

print(json.dumps(results, indent=2, ensure_ascii=False))
