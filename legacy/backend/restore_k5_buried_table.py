from pathlib import Path
import shutil

p = Path("app/engineering/standards/schneider_nfc/cable_reference_tables.py")
backup = Path("app/engineering/standards/schneider_nfc/cable_reference_tables.backup_before_restore_k5_table.py")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

if "K5_BURIED_GROUPING" not in s:
    marker = "# =========================================================\n# SCHNEIDER / NF C 15-100 - K6"

    k5_block = '''
# =========================================================
# SCHNEIDER / NF C 15-100 - K5
# Influence mutuelle des circuits enterrés
# Exemple Schneider : 2 circuits -> K5 = 0.71
# =========================================================

K5_BURIED_GROUPING = {
    1: 1.00,
    2: 0.71,
    3: 0.58,
    4: 0.50,
    5: 0.45,
    6: 0.41,
}

K5_MULTILAYER_FACTOR = {
    1: 1.00,
    2: 0.80,
    3: 0.73,
    4: 0.70,
    5: 0.70,
    6: 0.68,
    7: 0.68,
    8: 0.66,
}

'''

    if marker not in s:
        raise SystemExit("MARKER_K6_NOT_FOUND")

    s = s.replace(marker, k5_block + marker, 1)

p.write_text(s, encoding="utf-8")

print("K5_BURIED_TABLE_RESTORED_OK")
print("Backup:", backup)
