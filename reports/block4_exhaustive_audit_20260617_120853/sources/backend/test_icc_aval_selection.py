from app.engineering.cable_sizing_premium.cable_sizing_premium_engine import run_premium_cable_sizing
import json

result = run_premium_cable_sizing(
    input_mode="current_a",
    current_a=10,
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
    fault_current_ka=36,
    fault_duration_s=1,
    future_margin_percent=0,
)

selected = result.get("selected_cable", {})

print("=" * 80)
print("TEST MOTEUR APRES VALIDATION SCHNEIDER")
print("=" * 80)

print(json.dumps({
    "solution": selected.get("solution_label"),
    "section_mm2": selected.get("section_mm2"),
    "parallel_count": selected.get("parallel_count"),
    "icc_amont_ka": selected.get("fault_current_ka"),
    "icc_aval_utilise_ka": selected.get("thermal_fault_current_ka"),
    "short_circuit_withstand_ka": selected.get("short_circuit_withstand_ka"),
    "dominant_constraint": selected.get("dominant_constraint"),
    "voltage_drop_percent": selected.get("voltage_drop_percent"),
}, indent=2))
