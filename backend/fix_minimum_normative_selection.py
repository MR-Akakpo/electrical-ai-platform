from pathlib import Path
import shutil

p = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py")
backup = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.backup_before_minimum_normative_selection.py")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

old = '''    compliant_options = sorted(
        compliant_options,
        key=lambda item: (
            item.get("optimization_score", 999999),
            item.get("parallel_count", 99),
            item.get("equivalent_section_mm2", 999999),
            item.get("section_mm2", 999999),
        )
    )'''

new = '''    # Sélection normative principale :
    # retenir la plus petite section conforme aux critères IEC/Schneider.
    # Les options supérieures restent disponibles en alternatives terrain.
    compliant_options = sorted(
        compliant_options,
        key=lambda item: (
            item.get("equivalent_section_mm2", 999999),
            item.get("parallel_count", 99),
            item.get("section_mm2", 999999),
            item.get("optimization_score", 999999),
        )
    )'''

if old not in s:
    raise SystemExit("SORT_BLOCK_NOT_FOUND")

s = s.replace(old, new, 1)

p.write_text(s, encoding="utf-8")

print("MINIMUM_NORMATIVE_SELECTION_OK")
print("Backup:", backup)
