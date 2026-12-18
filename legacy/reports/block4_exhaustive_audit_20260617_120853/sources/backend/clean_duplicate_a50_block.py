from pathlib import Path

p = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py")
s = p.read_text(encoding="utf-8")

block = '''            thermal_fault_current_ka = fault_current_ka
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

'''

count = s.count(block)

if count < 2:
    print("Aucun doublon exact trouve ou deja nettoye:", count)
else:
    first = s.find(block)
    second = s.find(block, first + len(block))
    s = s[:second] + s[second + len(block):]
    p.write_text(s, encoding="utf-8")
    print("DOUBLON_A50_SUPPRIME_OK")
