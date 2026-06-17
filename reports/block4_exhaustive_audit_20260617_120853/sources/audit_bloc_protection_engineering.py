from pathlib import Path
import re
import json

keywords = [
    "Coordination des protections",
    "PROTECTION ENGINEERING",
    "Type de protection",
    "Courbe de déclenchement",
    "Courant de court-circuit",
    "Durée du défaut",
    "Sélectivité",
    "Sensibilité protection",
    "Type de charge",
    "ARC FLASH",
    "protection_type",
    "breaker_curve",
    "fault_current_ka",
    "fault_duration_s",
    "selectivity",
    "protection_sensitivity",
    "load_type",
    "arc_flash",
]

print("="*100)
print("AUDIT_BLOC_PROTECTION_ENGINEERING")
print("="*100)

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

print("\n" + "="*100)
print("BACKEND_SCHEMA_USAGE")
print("="*100)

for p in Path("backend/app/schemas").rglob("*.py"):
    s = p.read_text(encoding="utf-8", errors="ignore")
    if any(k in s for k in keywords):
        print(f"\nFILE: {p}")
        for i, line in enumerate(s.splitlines(), start=1):
            if any(k in line for k in keywords):
                print(f"{i}: {line.strip()}")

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
        for j in range(max(1, i-5), min(len(lines), i+8)+1):
            print(f"{j}: {lines[j-1]}")

print("\nAUDIT_BLOC_PROTECTION_DONE")
