from pathlib import Path
import shutil
import re

p = Path("app/engineering/standards/schneider_nfc/cable_reference_tables.py")
backup = Path("app/engineering/standards/schneider_nfc/cable_reference_tables.backup_before_restore_nearest_k7.py")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

if "def nearest_k7_temperature" not in s:
    marker = "def k7_from_soil_temperature"

    helper = '''
def nearest_k7_temperature(requested_temperature_c):
    requested = float(requested_temperature_c or 20)

    # Tables K7 Schneider : choix de la température disponible la plus proche
    available = [10, 15, 20, 25, 30, 35, 40, 45, 50]
    return min(available, key=lambda x: abs(x - requested))


'''

    if marker not in s:
        raise SystemExit("MARKER_K7_FUNCTION_NOT_FOUND")

    s = s.replace(marker, helper + marker, 1)

p.write_text(s, encoding="utf-8")

print("NEAREST_K7_TEMPERATURE_RESTORED_OK")
print("Backup:", backup)
