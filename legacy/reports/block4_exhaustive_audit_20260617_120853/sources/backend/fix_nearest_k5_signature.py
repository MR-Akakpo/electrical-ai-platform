from pathlib import Path
import re
import shutil

p = Path("app/engineering/standards/schneider_nfc/cable_reference_tables.py")
backup = Path("app/engineering/standards/schneider_nfc/cable_reference_tables.backup_before_nearest_k5_signature_fix.py")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

s = re.sub(
r'''def nearest_k5_circuit_count\([\s\S]*?\n\n(?=def k5_from_buried_grouping)''',
r'''def nearest_k5_circuit_count(requested, available=None):
    requested = int(requested or 1)

    if available is None:
        available = sorted(K5_BURIED_GROUPING.keys())
    else:
        available = sorted(available)

    return min(available, key=lambda x: abs(x - requested))


''',
s,
count=1
)

p.write_text(s, encoding="utf-8")

print("NEAREST_K5_SIGNATURE_FIXED_OK")
print("Backup:", backup)
