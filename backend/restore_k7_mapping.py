from pathlib import Path
import shutil
import re

p = Path("app/engineering/standards/schneider_nfc/cable_reference_tables.py")
backup = Path("app/engineering/standards/schneider_nfc/cable_reference_tables.backup_before_restore_k7_mapping.py")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

has_k7_mapping = re.search(r"(?m)^K7_INSULATION_MAPPING\s*=", s) is not None

if not has_k7_mapping:
    marker = "def k7_from_soil_temperature"

    k7_block = '''
K7_INSULATION_MAPPING = {
    "pvc": "pvc",
    "polyvinyl": "pvc",
    "xlpe": "pr_epr",
    "pr": "pr_epr",
    "epr": "pr_epr",
    "hepr": "pr_epr",
}

'''

    if marker not in s:
        raise SystemExit("MARKER_K7_FUNCTION_NOT_FOUND")

    s = s.replace(marker, k7_block + marker, 1)

p.write_text(s, encoding="utf-8")

print("K7_INSULATION_MAPPING_RESTORED_OK")
print("Backup:", backup)
