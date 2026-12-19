from pathlib import Path

files = [
    "components/engineering/forms/premium-cable-sizing-form.tsx",
    "components/engineering/cable-sizing/load-equipment-section.tsx",
]

for f in files:
    p = Path(f)
    s = p.read_text(encoding="utf-8", errors="ignore")
    print("\n" + "="*100)
    print(f)
    print("="*100)

    for key in [
        "thdi_mode",
        "estimateEngineeringThdi",
        "thdi_percent:",
        "field=\"thdi_percent\"",
        "Mode THDi",
    ]:
        print(f"{key}:", "OK" if key in s else "MISSING")

print("\nTHDI_FRONTEND_MAPPING_AUDIT_DONE")
