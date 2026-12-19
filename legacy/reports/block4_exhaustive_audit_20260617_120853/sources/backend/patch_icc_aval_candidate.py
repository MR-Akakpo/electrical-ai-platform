from pathlib import Path
import re

p = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py")
s = p.read_text(encoding="utf-8")

# 1) Injecter Icc aval candidat AVANT protection / court-circuit
old = '''            protection = select_protection_device(
                required_current_a=required_current,
                corrected_ampacity_total_a=corrected_total,
                fault_current_ka=fault_current_ka,
            )
'''

new = '''            thermal_fault_current_ka = fault_current_ka
            candidate_schneider_icc = None

            if normalize(current_type) != "dc":
                try:
                    candidate_schneider_icc = estimate_icc_aval_a50(
                        icc_amont_ka=fault_current_ka,
                        material=conductor_material,
                        section=section,
                        length_m=cable_length_m,
                        network_type="three_phase_400v",
                    )
                    thermal_fault_current_ka = candidate_schneider_icc.get("icc_aval_ka", fault_current_ka)
                except Exception:
                    thermal_fault_current_ka = fault_current_ka

            protection = select_protection_device(
                required_current_a=required_current,
                corrected_ampacity_total_a=corrected_total,
                fault_current_ka=thermal_fault_current_ka,
            )
'''

if old not in s:
    raise SystemExit("BLOC_PROTECTION_NON_TROUVE")

s = s.replace(old, new, 1)

# 2) Remplacer les usages thermiques/protection dans la boucle candidate
s = s.replace(
    "fault_current_ka=fault_current_ka,\n                default_duration_s=fault_duration_s,",
    "fault_current_ka=thermal_fault_current_ka,\n                default_duration_s=fault_duration_s,"
)

s = s.replace(
    '"short_circuit_ok": sc_ka >= fault_current_ka,',
    '"short_circuit_ok": sc_ka >= thermal_fault_current_ka,'
)

s = s.replace(
    '"fault_current_ka": fault_current_ka,\n            })',
    '"fault_current_ka": thermal_fault_current_ka,\n            })',
    1
)

s = s.replace(
    '"fault_current_ka": fault_current_ka,\n                "protection": protection,',
    '"fault_current_ka": fault_current_ka,\n                "thermal_fault_current_ka": thermal_fault_current_ka,\n                "candidate_schneider_icc": candidate_schneider_icc,\n                "protection": protection,'
)

s = s.replace(
    '"fault_current_ka": fault_current_ka,\n                }),',
    '"fault_current_ka": thermal_fault_current_ka,\n                }),'
)

p.write_text(s, encoding="utf-8")
print("PATCH_ICC_AVAL_CANDIDATE_OK")
