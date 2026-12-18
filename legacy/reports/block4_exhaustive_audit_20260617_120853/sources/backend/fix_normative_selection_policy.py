from pathlib import Path
import shutil
import re

p = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py")
backup = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.backup_before_normative_selection_policy.py")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

# Remplacer la sélection finale par une sélection normative minimale :
# section équivalente minimale, puis moins de parallèles.
pattern = r'compliant_options\.sort\([\s\S]*?\)\s*\n\s*selected\s*=\s*compliant_options\[0\]\s*if\s*compliant_options\s*else\s*None'

replacement = '''compliant_options.sort(
        key=lambda x: (
            float(x.get("equivalent_section_mm2") or x.get("section_mm2") or 999999),
            int(x.get("parallel_count") or 1),
            float(x.get("section_mm2") or 999999),
        )
    )
    selected = compliant_options[0] if compliant_options else None'''

if not re.search(pattern, s):
    raise SystemExit("SELECTION_SORT_PATTERN_NOT_FOUND")

s = re.sub(pattern, replacement, s, count=1)

p.write_text(s, encoding="utf-8")

print("NORMATIVE_MINIMUM_SELECTION_POLICY_OK")
print("Backup:", backup)
