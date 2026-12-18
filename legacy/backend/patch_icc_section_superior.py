from pathlib import Path

p = Path("app/engineering/short_circuit/schneider_icc_engine.py")
s = p.read_text(encoding="utf-8")

old = '''    if sec not in mapping:
        raise ValueError(f"Unsupported ICC section for {mat}: {section}")

    effective_length = float(length_m)
'''

new = '''    if sec not in mapping:
        available_sections = sorted(
            [v for v in mapping.keys() if isinstance(v, (int, float))]
        )
        superior_sections = [v for v in available_sections if float(v) >= float(sec)]
        sec = superior_sections[0] if superior_sections else available_sections[-1]

    effective_length = float(length_m)
'''

if old not in s:
    raise SystemExit("BLOC_SECTION_NON_TROUVE")

s = s.replace(old, new, 1)

p.write_text(s, encoding="utf-8")
print("ICC_A50_SECTION_SUPERIOR_PATCH_OK")
