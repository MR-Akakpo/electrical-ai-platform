from app.engineering.cable_sizing_premium.cable_sizing_premium_engine import run_premium_cable_sizing
import json

cases = [
    ("10A_CU_20m", dict(input_mode="current_a", current_a=10, voltage_v=400, system_type="three_phase", current_type="AC", conductor_material="copper", insulation_type="xlpe", installation_method="perforated_tray", ambient_temperature_c=30, grouped_circuits=1, cable_length_m=20, max_voltage_drop_percent=5, fault_current_ka=36, future_margin_percent=0)),
    ("32A_CU_40m", dict(input_mode="current_a", current_a=32, voltage_v=400, system_type="three_phase", current_type="AC", conductor_material="copper", insulation_type="xlpe", installation_method="perforated_tray", ambient_temperature_c=30, grouped_circuits=1, cable_length_m=40, max_voltage_drop_percent=5, fault_current_ka=25, future_margin_percent=0)),
    ("63A_CU_80m", dict(input_mode="current_a", current_a=63, voltage_v=400, system_type="three_phase", current_type="AC", conductor_material="copper", insulation_type="xlpe", installation_method="perforated_tray", ambient_temperature_c=30, grouped_circuits=1, cable_length_m=80, max_voltage_drop_percent=5, fault_current_ka=25, future_margin_percent=0)),
    ("100A_CU_50m", dict(input_mode="current_a", current_a=100, voltage_v=400, system_type="three_phase", current_type="AC", conductor_material="copper", insulation_type="xlpe", installation_method="perforated_tray", ambient_temperature_c=30, grouped_circuits=1, cable_length_m=50, max_voltage_drop_percent=5, fault_current_ka=36, future_margin_percent=0)),
    ("250A_CU_80m", dict(input_mode="current_a", current_a=250, voltage_v=400, system_type="three_phase", current_type="AC", conductor_material="copper", insulation_type="xlpe", installation_method="perforated_tray", ambient_temperature_c=30, grouped_circuits=1, cable_length_m=80, max_voltage_drop_percent=5, fault_current_ka=36, future_margin_percent=0)),
    ("300kVA_CU_120m", dict(input_mode="kva", power_kva=300, voltage_v=400, power_factor=0.85, system_type="three_phase", current_type="AC", conductor_material="copper", insulation_type="xlpe", installation_method="perforated_tray", ambient_temperature_c=40, grouped_circuits=3, cable_length_m=120, max_voltage_drop_percent=5, fault_current_ka=36, future_margin_percent=20)),
]

for name, payload in cases:
    out = run_premium_cable_sizing(**payload)
    selected = out.get("selected_cable") or {}
    options = out.get("evaluated_options") or out.get("all_options") or out.get("candidate_options") or []

    print("\n" + "="*100)
    print(name)
    print("="*100)
    print("SELECTED:", json.dumps({
        "solution": selected.get("solution_label"),
        "section": selected.get("section_mm2"),
        "parallel": selected.get("parallel_count"),
        "Iz_total": selected.get("corrected_ampacity_total_a"),
        "Ib": selected.get("required_current_a"),
        "dU": selected.get("voltage_drop_percent"),
        "K": out.get("global_correction_factor"),
        "factors": out.get("correction_factors"),
        "checks": selected.get("checks"),
        "reasons": selected.get("rejection_reasons"),
    }, indent=2, ensure_ascii=False))

    if options:
        compact = []
        for o in options[:80]:
            compact.append({
                "solution": o.get("solution_label"),
                "section": o.get("section_mm2"),
                "parallel": o.get("parallel_count"),
                "Iz": o.get("corrected_ampacity_total_a"),
                "dU": o.get("voltage_drop_percent"),
                "compliant": o.get("compliant"),
                "checks": o.get("checks"),
                "reasons": o.get("rejection_reasons"),
                "score": o.get("optimization_score"),
            })
        print("OPTIONS:", json.dumps(compact, indent=2, ensure_ascii=False))
    else:
        print("ATTENTION: le moteur ne retourne pas encore la liste des options évaluées.")
