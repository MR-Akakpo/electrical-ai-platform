from pathlib import Path
import json
import re

root = Path(".")
targets = []

# 1) Chercher le composant frontend du bloc Charges / Équipements
for p in Path("frontend").rglob("*.tsx"):
    try:
        s = p.read_text(encoding="utf-8", errors="ignore")
    except:
        continue

    if any(x in s for x in [
        "Charges et équipements",
        "LOAD ENGINEERING",
        "Type d'équipement",
        "Nature de charge",
        "Courant d'appel",
        "THDi",
        "Redondance",
        "Criticité",
        "Mode de fonctionnement",
    ]):
        targets.append(str(p))

print("="*100)
print("FRONTEND_FILES_BLOC3")
print("="*100)
print(json.dumps(targets, indent=2, ensure_ascii=False))

# 2) Extraire les champs/formData utilisés dans ces fichiers
for file in targets:
    p = Path(file)
    s = p.read_text(encoding="utf-8", errors="ignore")

    print("\n" + "="*100)
    print(f"FILE: {file}")
    print("="*100)

    fields = sorted(set(re.findall(r'formData\.([a-zA-Z0-9_]+)', s)))
    setters = sorted(set(re.findall(r'updateField\(["\']([a-zA-Z0-9_]+)["\']', s)))
    options = re.findall(r'<option\s+value=["\']([^"\']+)["\']', s)

    print("FORMDATA_FIELDS:", fields)
    print("UPDATE_FIELDS:", setters)
    print("OPTIONS_VALUES:", options)

    print("\nLABELS / TITLES FOUND:")
    for i, line in enumerate(s.splitlines(), start=1):
        if any(x in line for x in [
            "Type d", "Nature", "Critic", "Mode", "Courant", "THDi", "Redondance",
            "equipment", "load", "inrush", "redundancy", "critical"
        ]):
            print(f"{i}: {line.strip()}")

# 3) Backend schema
print("\n" + "="*100)
print("BACKEND_SCHEMA_FIELDS")
print("="*100)

schema_files = list(Path("backend/app/schemas").rglob("*.py"))
for p in schema_files:
    s = p.read_text(encoding="utf-8", errors="ignore")
    if any(x in s for x in ["load_type", "thdi_percent", "redundancy", "inrush", "criticality", "equipment"]):
        print(f"\nFILE: {p}")
        for i, line in enumerate(s.splitlines(), start=1):
            if any(x in line for x in ["load_type", "thdi_percent", "redundancy", "inrush", "criticality", "equipment"]):
                print(f"{i}: {line.strip()}")

# 4) Backend engine usage
print("\n" + "="*100)
print("BACKEND_ENGINE_USAGE")
print("="*100)

engine = Path("backend/app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py")
s = engine.read_text(encoding="utf-8", errors="ignore")

keywords = [
    "load_type", "thdi_percent", "equipment", "criticality", "inrush",
    "redundancy", "operating", "harmonic", "mode_fonctionnement"
]

for i, line in enumerate(s.splitlines(), start=1):
    if any(k in line for k in keywords):
        start = max(1, i-3)
        end = min(len(s.splitlines()), i+5)
        print("\n" + "-"*100)
        print(f"Ligne {i}: {line.strip()}")
        for j in range(start, end+1):
            print(f"{j}: {s.splitlines()[j-1]}")

print("\nAUDIT_BLOC3_DONE")
