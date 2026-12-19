from pathlib import Path
import json
import re

print("="*100)
print("AUDIT_BLOC4_INSTALLATION_CABLE")
print("="*100)

keywords = [
    "Conditions d'installation",
    "IEC INSTALLATION ENGINEERING",
    "Mode de pose",
    "Matériau conducteur",
    "Isolation",
    "Température ambiante",
    "Circuits groupés",
    "Longueur câble",
    "Régime de neutre",
    "Environnement",
    "Marge future",
    "installation_method",
    "conductor_material",
    "insulation_type",
    "ambient_temperature_c",
    "grouped_circuits",
    "cable_length_m",
    "earthing_system",
    "environment",
    "future_margin_percent",
    "buried_spacing",
    "soil_nature",
    "soil_temperature_c",
]

# FRONTEND
targets = []
for p in Path("frontend").rglob("*.tsx"):
    s = p.read_text(encoding="utf-8", errors="ignore")
    if any(k in s for k in keywords):
        targets.append(p)

print("\nFRONTEND_FILES:")
print(json.dumps([str(p) for p in targets], indent=2, ensure_ascii=False))

for p in targets:
    s = p.read_text(encoding="utf-8", errors="ignore")
    print("\n" + "="*100)
    print(f"FILE: {p}")
    print("="*100)

    fields = sorted(set(re.findall(r'formData\.([a-zA-Z0-9_]+)', s)))
    options = re.findall(r'<option\s+value=["\']([^"\']+)["\']', s)

    print("FORMDATA_FIELDS:", fields)
    print("OPTIONS_VALUES:", options)

    print("\nIMPORTANT_LINES:")
    for i, line in enumerate(s.splitlines(), start=1):
        if any(k in line for k in keywords):
            print(f"{i}: {line.strip()}")

# SCHEMA
print("\n" + "="*100)
print("BACKEND_SCHEMA")
print("="*100)

for p in Path("backend/app/schemas").rglob("*.py"):
    s = p.read_text(encoding="utf-8", errors="ignore")
    if any(k in s for k in keywords):
        print(f"\nFILE: {p}")
        for i, line in enumerate(s.splitlines(), start=1):
            if any(k in line for k in keywords):
                print(f"{i}: {line.strip()}")

# ENGINE
print("\n" + "="*100)
print("ENGINE_USAGE")
print("="*100)

engine = Path("backend/app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py")
s = engine.read_text(encoding="utf-8", errors="ignore")
lines = s.splitlines()

for i, line in enumerate(lines, start=1):
    if any(k in line for k in keywords):
        print("\n" + "-"*100)
        print(f"Ligne {i}: {line.strip()}")
        for j in range(max(1, i-4), min(len(lines), i+8)+1):
            print(f"{j}: {lines[j-1]}")

print("\nAUDIT_BLOC4_DONE")
