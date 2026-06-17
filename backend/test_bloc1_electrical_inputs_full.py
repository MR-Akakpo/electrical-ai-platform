from app.engineering.cable_sizing_premium.cable_sizing_premium_engine import run_premium_cable_sizing
import json
import math

cases = [
    # AC - puissance absorbée
    ("AC_KW_250_TRIPHASE", dict(input_mode="kw", power_kw=250, voltage_v=400, power_factor=0.9, system_type="three_phase", current_type="AC", efficiency=0.96)),
    ("AC_KW_10_MONO", dict(input_mode="kw", power_kw=10, voltage_v=230, power_factor=0.9, system_type="single_phase", current_type="AC", efficiency=0.96)),

    # AC - puissance utile moteur
    ("AC_USEFUL_250_TRIPHASE", dict(input_mode="useful_kw", power_kw=250, voltage_v=400, power_factor=0.9, efficiency=0.96, system_type="three_phase", current_type="AC")),
    ("AC_USEFUL_15_MONO", dict(input_mode="useful_kw", power_kw=15, voltage_v=230, power_factor=0.85, efficiency=0.92, system_type="single_phase", current_type="AC")),

    # AC - kVA
    ("AC_KVA_300_TRIPHASE", dict(input_mode="kva", power_kva=300, voltage_v=400, power_factor=0.85, system_type="three_phase", current_type="AC")),
    ("AC_KVA_25_MONO", dict(input_mode="kva", power_kva=25, voltage_v=230, power_factor=0.9, system_type="single_phase", current_type="AC")),

    # AC - courant connu
    ("AC_CURRENT_450_TRIPHASE", dict(input_mode="current_a", current_a=450, voltage_v=400, power_factor=0.9, system_type="three_phase", current_type="AC")),
    ("AC_CURRENT_63_MONO", dict(input_mode="current_a", current_a=63, voltage_v=230, power_factor=0.9, system_type="single_phase", current_type="AC")),

    # DC - puissance
    ("DC_KW_10_48V", dict(input_mode="kw", power_kw=10, voltage_v=48, current_type="DC", system_type="dc")),
    ("DC_KW_50_220V", dict(input_mode="kw", power_kw=50, voltage_v=220, current_type="DC", system_type="dc")),

    # DC - courant connu
    ("DC_CURRENT_200_48V", dict(input_mode="current_a", current_a=200, voltage_v=48, current_type="DC", system_type="dc")),
]

def expected_current(p):
    mode = p["input_mode"]
    u = p["voltage_v"]
    ct = p["current_type"]
    st = p["system_type"]
    pf = p.get("power_factor") or 1
    eta = p.get("efficiency") or 1

    if mode == "current_a":
        return p["current_a"]

    if ct == "DC":
        if mode == "kw":
            return p["power_kw"] * 1000 / u
        return p.get("current_a")

    if mode == "kva":
        s = p["power_kva"] * 1000
        return s / (math.sqrt(3) * u) if st == "three_phase" else s / u

    if mode == "kw":
        pabs = p["power_kw"] * 1000
        return pabs / (math.sqrt(3) * u * pf) if st == "three_phase" else pabs / (u * pf)

    if mode == "useful_kw":
        pabs = (p["power_kw"] / eta) * 1000
        return pabs / (math.sqrt(3) * u * pf) if st == "three_phase" else pabs / (u * pf)

    return None

report = []

for name, payload in cases:
    base = dict(
        conductor_material="copper",
        insulation_type="xlpe",
        installation_method="perforated_tray",
        ambient_temperature_c=30,
        grouped_circuits=1,
        cable_length_m=20,
        max_voltage_drop_percent=5 if payload.get("current_type") == "AC" else 3,
        fault_current_ka=10,
        future_margin_percent=0,
        parallel_cables=4,
    )
    base.update(payload)

    out = run_premium_cable_sizing(**base)
    expected = expected_current(base)
    got = out.get("design_current_a")

    ok_current = expected is not None and abs(got - expected) <= max(0.5, expected * 0.002)

    selected = out.get("selected_cable") or {}
    is_dc = base.get("current_type") == "DC"

    ok_modes = True
    reasons = []

    if not ok_current:
        ok_modes = False
        reasons.append("Ib incorrect")

    if is_dc and out.get("short_circuit_schneider_a50") is not None:
        ok_modes = False
        reasons.append("A50 AC appliquee en DC")

    if base["input_mode"] == "kva":
        alerts = " ".join(out.get("engineering_alerts") or [])
        if "cosphi" not in alerts.lower() and "cosφ" not in alerts.lower():
            reasons.append("Info kVA/cosφ non visible")
            ok_modes = False

    if base["input_mode"] == "useful_kw":
        derived = out.get("derived_power_kw")
        expected_pabs = round(base["power_kw"] / base["efficiency"], 2)
        if derived is None or abs(derived - expected_pabs) > 0.05:
            ok_modes = False
            reasons.append("Pabs derivee incorrecte en useful_kw")

    report.append({
        "case": name,
        "status": "PASS" if ok_current and ok_modes else "FAIL",
        "expected_Ib_A": round(expected, 2) if expected is not None else None,
        "got_Ib_A": got,
        "input_mode": base["input_mode"],
        "current_type": base["current_type"],
        "system_type": base["system_type"],
        "derived_power_kw": out.get("derived_power_kw"),
        "apparent_power_kva": out.get("apparent_power_kva"),
        "selected_solution": selected.get("solution_label"),
        "A50": out.get("short_circuit_schneider_a50"),
        "alerts": out.get("engineering_alerts"),
        "reasons": reasons,
    })

print(json.dumps(report, indent=2, ensure_ascii=False))

if any(r["status"] == "FAIL" for r in report):
    raise SystemExit("BLOC1_ELECTRICAL_INPUT_TESTS_FAILED")

print("\nALL_BLOC1_ELECTRICAL_INPUT_TESTS_PASS")
