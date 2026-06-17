from pathlib import Path
import shutil

p = Path("app/engineering/standards/schneider_nfc/cable_reference_tables.py")
backup = Path("app/engineering/standards/schneider_nfc/cable_reference_tables.backup_before_kn_gt33_fix.py")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

old = '''    return {
        "factor": 1.45,
        "case": "h3_gt_33_neutral_heavily_loaded",
        "neutral_loaded": True,
        "neutral_section_rule": "neutral oversizing required",
        "neutral_oversizing_multiplier": round(1.45 / 0.84, 3),
        "source": "NF C 15-100 §523.5.2 - Kn",
    }'''

new = '''    return {
        # Pour ih3 > 33 %, Schneider indique un facteur de dimensionnement
        # global de 1.45 / 0.84. Dans la méthode Iz' = Iz / K,
        # le coefficient équivalent à appliquer dans K est donc 0.84 / 1.45.
        "factor": round(0.84 / 1.45, 3),
        "case": "h3_gt_33_neutral_heavily_loaded",
        "neutral_loaded": True,
        "neutral_section_rule": "neutral oversizing required",
        "neutral_oversizing_multiplier": round(1.45 / 0.84, 3),
        "source": "NF C 15-100 §523.5.2 - Kn",
    }'''

if old not in s:
    raise SystemExit("BLOC_KN_GT33_NON_TROUVE")

s = s.replace(old, new, 1)
p.write_text(s, encoding="utf-8")

print("SCHNEIDER_KN_GT33_FIXED_OK")
print("Backup:", backup)
