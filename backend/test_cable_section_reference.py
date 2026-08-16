# BLOCK4_H1_8S_V2_ALIGNED_SECTION_POLICY_TEST
from app.engineering.cable_sizing_premium.cable_sizing_premium_engine import run_premium_cable_sizing
import json

cases = [
    ("SMALL_FEEDER", dict(input_mode="current_a", current_a=10, voltage_v=400, system_type="three_phase", current_type="AC", conductor_material="copper", insulation_type="xlpe", installation_method="perforated_tray", ambient_temperature_c=30, grouped_circuits=1, cable_length_m=20, max_voltage_drop_percent=5, fault_current_ka=10, future_margin_percent=0, parallel_cables=1)),
    ("MEDIUM_FEEDER", dict(input_mode="current_a", current_a=100, voltage_v=400, system_type="three_phase", current_type="AC", conductor_material="copper", insulation_type="xlpe", installation_method="perforated_tray", ambient_temperature_c=30, grouped_circuits=1, cable_length_m=50, max_voltage_drop_percent=5, fault_current_ka=36, future_margin_percent=0, parallel_cables=2)),
    ("POWER_FEEDER", dict(input_mode="kva", power_kva=300, voltage_v=400, power_factor=0.85, system_type="three_phase", current_type="AC", conductor_material="copper", insulation_type="xlpe", installation_method="perforated_tray", ambient_temperature_c=40, grouped_circuits=3, cable_length_m=120, max_voltage_drop_percent=5, fault_current_ka=36, future_margin_percent=20, parallel_cables=4)),
    ("HIGH_CURRENT", dict(input_mode="current_a", current_a=800, voltage_v=400, system_type="three_phase", current_type="AC", conductor_material="copper", insulation_type="xlpe", installation_method="perforated_tray", ambient_temperature_c=40, grouped_circuits=3, cable_length_m=80, max_voltage_drop_percent=5, fault_current_ka=50, future_margin_percent=10, parallel_cables=4)),
]

def false_core_checks(checks):
    return [key for key, value in (checks or {}).items() if key != "protection_verified" and value is False]

report = []

for name, payload in cases:
    out = run_premium_cable_sizing(**payload)
    selected = out.get("selected_cable") or {}
    checks = selected.get("checks") or {}

    ib = selected.get("required_current_a")
    iz = selected.get("corrected_ampacity_total_a")
    sec = selected.get("section_mm2")
    pc = selected.get("parallel_count")
    du = selected.get("voltage_drop_percent")
    margin = ((iz - ib) / ib) if ib and iz else None

    ok = True
    reasons = []

    if out.get("status") not in {"COMPLIANT", "ENGINEERING_REVIEW_REQUIRED"}:
        ok = False
        reasons.append("Statut moteur non acceptable")

    core_false = false_core_checks(checks)
    if core_false:
        ok = False
        reasons.append("Contraintes câble fausses: " + ", ".join(core_false))

    if checks.get("protection_verified") is False:
        reasons.append("Protection non vérifiée: revue ingénierie requise, pas non-conformité câble")

    if pc and sec:
        if pc > 1 and sec < 70:
            ok = False
            reasons.append("Petites sections en parallèle non cohérentes terrain")
        if pc >= 4 and sec < 95 and ib and ib > 250:
            ok = False
            reasons.append("Trop de petits câbles en parallèle pour forte puissance")
        if pc == 1 and sec >= 500 and ib and ib < 700:
            ok = False
            reasons.append("Grosse section seule évitable")

    if margin is not None:
        if margin < 0.05:
            ok = False
            reasons.append("Marge thermique trop faible")
        if margin > 1.8 and ib and ib > 125:
            ok = False
            reasons.append("Surdimensionnement thermique excessif")

    if du is not None and du > payload.get("max_voltage_drop_percent", 5):
        ok = False
        reasons.append("Chute de tension excessive")

    report.append({
        "test": name,
        "status": "PASS" if ok else "FAIL",
        "engine_status": out.get("status"),
        "cable_status": out.get("cable_status"),
        "protection_status": out.get("protection_status"),
        "policy_adjusted": out.get("engineering_policy_adjusted", False),
        "original_solution": out.get("engineering_policy_original_solution"),
        "solution": selected.get("solution_label"),
        "section_mm2": sec,
        "parallel_count": pc,
        "Ib_A": ib,
        "Iz_A": iz,
        "thermal_margin_percent": round(margin * 100, 2) if margin is not None else None,
        "voltage_drop_percent": du,
        "K": out.get("global_correction_factor"),
        "reasons": reasons,
    })

print(json.dumps(report, indent=2, ensure_ascii=False))

if any(r["status"] == "FAIL" for r in report):
    raise SystemExit("ENGINEERING_SECTION_POLICY_FAILED")

print("\nALL_ENGINEERING_SECTION_POLICY_TESTS_PASS")
