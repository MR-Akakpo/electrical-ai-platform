from app.engineering.short_circuit.schneider_icc_engine import estimate_icc_aval_a50
from app.engineering.cable_sizing_premium.cable_sizing_premium_engine import run_premium_cable_sizing
import json

print("="*80)
print("TESTS A50 CUIVRE / ALUMINIUM")
print("="*80)

tests_a50 = [
    ("Cu", "copper", 35, 15, 30),
    ("Cu", "copper", 50, 14, 28),
    ("Cu", "copper", 10, 24, 40),
    ("Cu", "copper", 95, 20, 40),
    ("Alu", "aluminum", 95, 26, 40),
    ("Alu", "aluminum", 50, 13, 30),
    ("Alu", "aluminum", 120, 23, 40),
    ("Alu", "aluminum", 240, 26, 40),
]

for label, mat, sec, length, icc in tests_a50:
    r = estimate_icc_aval_a50(
        icc_amont_ka=icc,
        material=mat,
        section=sec,
        length_m=length,
        network_type="three_phase_400v",
    )
    print(f"{label} | S={sec} mm2 | L={length} m | Icc amont={icc} kA -> Icc aval={r['icc_aval_ka']} kA | col={r['column_index']} | Ltab={r['length_selected_m']}")

print("\n" + "="*80)
print("TESTS MOTEUR CABLE AVEC ICC AVAL")
print("="*80)

motor_tests = [
    ("10A_Cu_20m_36kA", 10, "copper", 20, 36),
    ("32A_Cu_20m_36kA", 32, "copper", 20, 36),
    ("63A_Cu_50m_25kA", 63, "copper", 50, 25),
    ("100A_Cu_120m_36kA", 100, "copper", 120, 36),
    ("10A_Alu_20m_36kA", 10, "aluminum", 20, 36),
    ("63A_Alu_50m_25kA", 63, "aluminum", 50, 25),
]

summary = []

for name, current, mat, length, icc in motor_tests:
    out = run_premium_cable_sizing(
        input_mode="current_a",
        current_a=current,
        voltage_v=400,
        system_type="three_phase",
        current_type="AC",
        conductor_material=mat,
        insulation_type="xlpe",
        installation_method="perforated_tray",
        ambient_temperature_c=30,
        grouped_circuits=1,
        cable_length_m=length,
        max_voltage_drop_percent=5,
        fault_current_ka=icc,
        fault_duration_s=1,
        future_margin_percent=0,
    )

    sel = out.get("selected_cable", {})
    summary.append({
        "case": name,
        "solution": sel.get("solution_label"),
        "section_mm2": sel.get("section_mm2"),
        "mat": mat,
        "Ib_A": current,
        "L_m": length,
        "Icc_amont_ka": sel.get("fault_current_ka"),
        "Icc_aval_utilise_ka": sel.get("thermal_fault_current_ka"),
        "Icc_cable_admissible_ka": sel.get("short_circuit_withstand_ka"),
        "voltage_drop_percent": sel.get("voltage_drop_percent"),
        "dominant_constraint": sel.get("dominant_constraint"),
        "protection": sel.get("protection"),
    })

print(json.dumps(summary, indent=2, ensure_ascii=False))
