from pathlib import Path
import json

FIELDS = [
    "equipment_type",
    "load_behavior",
    "criticality",
    "duty_mode",
    "inrush_current_multiplier",
    "thdi_percent",
    "redundancy",
    "load_type",
]

FILES = [
    "frontend/components/engineering/cable-sizing/load-equipment-section.tsx",
    "frontend/components/engineering/forms/premium-cable-sizing-form.tsx",
    "backend/app/schemas/premium_cable_sizing_schema.py",
    "backend/app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py",
]

print("="*100)
print("AUDIT_BLOC3_TRACEABILITY_FAST")
print("="*100)

for field in FIELDS:
    print("\n" + "="*100)
    print("FIELD:", field)
    print("="*100)

    found = False

    for f in FILES:
        p = Path(f)
        if not p.exists():
            print("MISSING:", f)
            continue

        lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()

        for i, line in enumerate(lines, start=1):
            if field in line:
                found = True
                print(f"{f}:{i}: {line.strip()}")

    if not found:
        print("AUCUNE OCCURRENCE")

print("\nAUDIT_BLOC3_TRACEABILITY_FAST_DONE")
