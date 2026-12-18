from pathlib import Path
import shutil
import re

p = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py")
backup = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.backup_before_field_priority_selection.py")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

# Remplace le tri des solutions conformes par une logique terrain
old = '''compliant_options = sorted(
        compliant_options,
        key=lambda item: (
            item["parallel_count"],
            item["optimization_score"],
            item["section_mm2"],
        )
    )'''

new = '''def field_priority(option):
        pc = int(option.get("parallel_count") or 1)
        sec = float(option.get("section_mm2") or 0)
        eq = float(option.get("equivalent_section_mm2") or sec * pc)
        vd = float(option.get("voltage_drop_percent") or 999)

        # Classe terrain :
        # 1 câble : bon jusqu'à 300 mm², puis moins pratique
        # 2 câbles : très bon pour fortes puissances
        # 3 câbles : acceptable
        # 4 câbles : dernier recours
        if pc == 1 and sec <= 300:
            field_class = 1
        elif pc == 2 and 70 <= sec <= 300:
            field_class = 2
        elif pc == 1 and sec > 300:
            field_class = 3
        elif pc == 3 and sec >= 70:
            field_class = 4
        elif pc == 4 and sec >= 95:
            field_class = 5
        else:
            field_class = 9

        # Éviter les petites sections en parallèle en puissance
        if pc > 1 and sec < 70:
            field_class += 5

        return (
            field_class,
            eq,
            vd,
            pc,
            sec,
        )

    compliant_options = sorted(compliant_options, key=field_priority)'''

if old not in s:
    raise SystemExit("TRI_COMPLIANT_OPTIONS_NON_TROUVE")

s = s.replace(old, new, 1)

# Ajoute des alternatives terrain dans le return si absent
if '"field_ranked_alternatives"' not in s:
    s = s.replace(
        '"compliant_options": compliant_options[:20],',
        '''"compliant_options": compliant_options[:20],
        "field_ranked_alternatives": compliant_options[:8],'''
    )

p.write_text(s, encoding="utf-8")
print("FIELD_PRIORITY_SELECTION_OK")
print("Backup:", backup)
