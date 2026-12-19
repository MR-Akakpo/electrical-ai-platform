from app.engineering.short_circuit.schneider_icc_engine import estimate_icc_aval_a50
from app.engineering.cable_sizing_premium.cable_sizing_premium_engine import run_premium_cable_sizing
import json, math

def close(a, b, tol):
    return a is not None and abs(float(a) - float(b)) <= tol

tests = []

# A50 Schneider — valeurs exactes déjà vérifiées sur doc
tests += [
    {
        "name": "A50_CU_35_15m_30kA",
        "type": "a50",
        "input": ("copper", 35, 15, 30),
        "expected": {"icc_aval_ka": 15.5, "section_selected": 35, "length_selected_m": 15.0, "icc_amont_selected_ka": 30.0}
    },
    {
        "name": "A50_CU_50_14m_28kA",
        "type": "a50",
        "input": ("copper", 50, 14, 28),
        "expected": {"icc_aval_ka": 18.0, "section_selected": 50, "length_selected_m": 14.0, "icc_amont_selected_ka": 30.0}
    },
    {
        "name": "A50_ALU_95_26m_40kA",
        "type": "a50",
        "input": ("aluminum", 95, 26, 40),
        "expected": {"icc_aval_ka": 17.8, "section_selected": 95, "length_selected_m": 26.0, "icc_amont_selected_ka": 40.0}
    },
]

# Plateforme — résultats attendus après nos corrections actuelles
tests += [
    {
        "name": "PLATFORM_10A_CU_20m_Icc36",
        "type": "platform",
        "input": dict(input_mode="current_a", current_a=10, voltage_v=400, system_type="three_phase", current_type="AC",
                      conductor_material="copper", insulation_type="xlpe", installation_method="perforated_tray",
                      ambient_temperature_c=30, grouped_circuits=1, cable_length_m=20, max_voltage_drop_percent=5,
                      fault_current_ka=36, fault_duration_s=1, future_margin_percent=0),
        "expected": {"section_mm2": 1.5, "parallel_count": 1, "voltage_drop_percent": 1.269, "icc_aval_ka": 14.5}
    },
    {
        "name": "PLATFORM_100A_CU_50m_A48_1600kVA",
        "type": "platform",
        "input": dict(input_mode="current_a", current_a=100, voltage_v=400, system_type="three_phase", current_type="AC",
                      conductor_material="copper", insulation_type="xlpe", installation_method="perforated_tray",
                      ambient_temperature_c=30, grouped_circuits=1, cable_length_m=50, max_voltage_drop_percent=5,
                      fault_current_ka=10, fault_duration_s=1, future_margin_percent=0,
                      transformer_kva=1600, transformer_uk_percent=6, upstream_network_scc_mva=500),
        "expected": {"section_mm2": 25, "parallel_count": 1, "effective_icc_amont_ka": 40.089, "icc_aval_ka": 9.2}
    },
    {
        "name": "PLATFORM_63A_CU_80m_A48_630kVA",
        "type": "platform",
        "input": dict(input_mode="current_a", current_a=63, voltage_v=400, system_type="three_phase", current_type="AC",
                      conductor_material="copper", insulation_type="xlpe", installation_method="perforated_tray",
                      ambient_temperature_c=30, grouped_circuits=1, cable_length_m=80, max_voltage_drop_percent=5,
                      fault_current_ka=10, fault_duration_s=1, future_margin_percent=0,
                      transformer_kva=630, transformer_uk_percent=4, upstream_network_scc_mva=500),
        "expected": {"section_mm2": 16, "parallel_count": 1, "effective_icc_amont_ka": 24.226, "icc_aval_ka": 4.6}
    },
]

report = []

for t in tests:
    if t["type"] == "a50":
        mat, section, length, icc = t["input"]
        r = estimate_icc_aval_a50(icc, mat, section, length)
        got = {
            "icc_aval_ka": r["icc_aval_ka"],
            "section_selected": r["section_selected"],
            "length_selected_m": r["length_selected_m"],
            "icc_amont_selected_ka": r["icc_amont_selected_ka"],
        }
    else:
        r = run_premium_cable_sizing(**t["input"])
        selected = r.get("selected_cable") or {}
        got = {
            "section_mm2": selected.get("section_mm2"),
            "parallel_count": selected.get("parallel_count"),
            "voltage_drop_percent": selected.get("voltage_drop_percent"),
            "effective_icc_amont_ka": r.get("effective_icc_amont_ka"),
            "icc_aval_ka": (r.get("short_circuit_schneider_a50") or {}).get("icc_aval_ka"),
        }

    expected = t["expected"]
    checks = {}
    for k, exp in expected.items():
        tol = 0.02 if isinstance(exp, float) else 0
        checks[k] = {
            "expected": exp,
            "got": got.get(k),
            "pass": close(got.get(k), exp, tol) if isinstance(exp, float) else got.get(k) == exp
        }

    report.append({
        "test": t["name"],
        "status": "PASS" if all(v["pass"] for v in checks.values()) else "FAIL",
        "checks": checks
    })

print(json.dumps(report, indent=2, ensure_ascii=False))

failed = [r for r in report if r["status"] != "PASS"]
if failed:
    raise SystemExit("VALIDATION_FAILED")
else:
    print("\nALL_REFERENCE_TESTS_PASS")
