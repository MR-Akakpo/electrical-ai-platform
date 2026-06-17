from pathlib import Path
import re

path = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py")
text = path.read_text(encoding="utf-8")

# 1) Remplacer le vrai bloc sc_ka AVANT protection par protection AVANT sc_ka
pattern = re.compile(
r'''            sc_ka = short_circuit_withstand_ka\(
                section_mm2=section,
                parallel_count=parallel_count,
                material=conductor_material,
                insulation=insulation_type,
                fault_duration_s=fault_duration_s,
            \)

            protection = select_protection_device\(
                required_current_a=required_current,
                corrected_ampacity_total_a=corrected_total,
                fault_current_ka=fault_current_ka,
            \)
''')

replacement = '''            protection = select_protection_device(
                required_current_a=required_current,
                corrected_ampacity_total_a=corrected_total,
                fault_current_ka=fault_current_ka,
            )

            effective_fault_duration_s = estimate_fault_clearing_time_s(
                protection_type=protection.get("protection_type"),
                rated_current_a=protection.get("rated_current_a"),
                fault_current_ka=fault_current_ka,
                default_duration_s=fault_duration_s,
            )

            sc_ka = short_circuit_withstand_ka(
                section_mm2=section,
                parallel_count=parallel_count,
                material=conductor_material,
                insulation=insulation_type,
                fault_duration_s=effective_fault_duration_s,
            )
'''

text, n = pattern.subn(replacement, text)

# 2) Nettoyer les doublons effective_fault_duration_s
text = re.sub(
    r'\n\s*"effective_fault_duration_s": locals\(\)\.get\("effective_fault_duration_s",\s*fault_duration_s\),',
    '',
    text
)

# 3) Réinsérer une seule fois dans option après short_circuit_withstand_ka
text = text.replace(
    '"short_circuit_withstand_ka": sc_ka,\n                "fault_current_ka": fault_current_ka,',
    '"short_circuit_withstand_ka": sc_ka,\n                "effective_fault_duration_s": effective_fault_duration_s,\n                "fault_current_ka": fault_current_ka,'
)

path.write_text(text, encoding="utf-8")

print("PATCH_REPLACEMENTS =", n)
