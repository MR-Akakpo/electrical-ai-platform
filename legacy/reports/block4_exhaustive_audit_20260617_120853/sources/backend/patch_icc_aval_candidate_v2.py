from pathlib import Path

p = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py")
lines = p.read_text(encoding="utf-8").splitlines()

out = []
i = 0
patched = False

while i < len(lines):
    line = lines[i]

    if line.strip() == "protection = select_protection_device(" and not patched:
        indent = line[:len(line) - len(line.lstrip())]

        out.append(f'{indent}thermal_fault_current_ka = fault_current_ka')
        out.append(f'{indent}candidate_schneider_icc = None')
        out.append("")
        out.append(f'{indent}if normalize(current_type) != "dc":')
        out.append(f'{indent}    try:')
        out.append(f'{indent}        candidate_schneider_icc = estimate_icc_aval_a50(')
        out.append(f'{indent}            icc_amont_ka=fault_current_ka,')
        out.append(f'{indent}            material=conductor_material,')
        out.append(f'{indent}            section=section,')
        out.append(f'{indent}            length_m=cable_length_m,')
        out.append(f'{indent}            network_type="three_phase_400v",')
        out.append(f'{indent}        )')
        out.append(f'{indent}        thermal_fault_current_ka = candidate_schneider_icc.get("icc_aval_ka", fault_current_ka)')
        out.append(f'{indent}    except Exception:')
        out.append(f'{indent}        thermal_fault_current_ka = fault_current_ka')
        out.append("")

        patched = True

    out.append(line)
    i += 1

text = "\n".join(out) + "\n"

text = text.replace(
    "fault_current_ka=fault_current_ka,\n            )",
    "fault_current_ka=thermal_fault_current_ka,\n            )",
    1
)

text = text.replace(
    "fault_current_ka=fault_current_ka,\n                default_duration_s=fault_duration_s,",
    "fault_current_ka=thermal_fault_current_ka,\n                default_duration_s=fault_duration_s,"
)

text = text.replace(
    '"short_circuit_ok": sc_ka >= fault_current_ka,',
    '"short_circuit_ok": sc_ka >= thermal_fault_current_ka,'
)

text = text.replace(
    '"fault_current_ka": fault_current_ka,\n                "protection": protection,',
    '"fault_current_ka": fault_current_ka,\n                "thermal_fault_current_ka": thermal_fault_current_ka,\n                "candidate_schneider_icc": candidate_schneider_icc,\n                "protection": protection,'
)

text = text.replace(
    '"fault_current_ka": fault_current_ka,\n            })',
    '"fault_current_ka": thermal_fault_current_ka,\n            })',
    1
)

text = text.replace(
    '"fault_current_ka": fault_current_ka,\n                }),',
    '"fault_current_ka": thermal_fault_current_ka,\n                }),'
)

if not patched:
    raise SystemExit("PROTECTION_CALL_NOT_FOUND")

p.write_text(text, encoding="utf-8")
print("PATCH_ICC_AVAL_CANDIDATE_OK")
