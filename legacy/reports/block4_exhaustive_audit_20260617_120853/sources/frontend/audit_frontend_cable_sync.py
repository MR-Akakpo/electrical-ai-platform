from pathlib import Path
import json

files = [
    Path("services/api/premium-cable-sizing.ts"),
    Path("components/engineering/forms/premium-cable-sizing-form.tsx"),
    Path("components/engineering/cable-sizing/result-summary.tsx"),
]

print("="*80)
print("AUDIT FRONTEND CABLE PLATFORM")
print("="*80)

patterns = [
    "selected_cable",
    "optimized_cable",
    "comparative_analysis",
    "recommended_solution",
    "effective_icc_amont_ka",
    "icc_amont_calculation",
    "thermal_fault_current_ka",
    "short_circuit_schneider_a50",
    "section_mm2",
    "solution_label",
]

for f in files:
    print("\n" + "="*80)
    print(f)
    print("="*80)

    if not f.exists():
        print("FICHIER INTROUVABLE")
        continue

    lines = f.read_text(encoding="utf-8", errors="ignore").splitlines()

    for i, line in enumerate(lines, start=1):
        if any(p in line for p in patterns):
            print(f"{i}: {line[:220]}")
