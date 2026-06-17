from pathlib import Path
import shutil

p = Path("app/engineering/standards/schneider_nfc/cable_reference_tables.py")
backup = Path("app/engineering/standards/schneider_nfc/cable_reference_tables.backup_before_k4_k5_fix.py")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

# 1) Ajouter nearest_k5_circuit_count si absent
if "def nearest_k5_circuit_count" not in s:
    marker = "def k5_from_buried_grouping"
    helper = '''
def nearest_k5_circuit_count(requested, available):
    requested = int(requested or 1)
    available = sorted(available)
    return min(available, key=lambda x: abs(x - requested))


'''
    s = s.replace(marker, helper + marker, 1)

# 2) Corriger K4 fourreaux enterrés : K4 = 0.80 x facteur espacement
old = '''"factor": K4_BURIED_EXACT[installation_case][spacing][selected],'''

new = '''"factor": round(
            (0.80 if installation_case == "in_conduits" else 1.00)
            * K4_BURIED_EXACT[installation_case][spacing][selected],
            3
        ),'''

if old not in s:
    raise SystemExit("K4_FACTOR_LINE_NOT_FOUND")

s = s.replace(old, new, 1)

p.write_text(s, encoding="utf-8")

print("SCHNEIDER_K4_K5_FIXED_OK")
print("Backup:", backup)
