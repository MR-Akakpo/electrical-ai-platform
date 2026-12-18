from pathlib import Path

targets = [
    "components/engineering/forms/premium-cable-sizing-form.tsx",
    "components/engineering/cable-sizing/result-summary.tsx",
    "services/api/premium-cable-sizing.ts",
]

patterns = [
    "recommended_solution",
    "comparative_analysis",
    "selected_cable",
    "optimized_cable",
    "compliant_options",
    "section_mm2",
    "solution_label",
    "slice",
    "reverse",
    "sort",
]

for file in targets:
    p = Path(file)
    print("\n==============================")
    print(file)
    print("==============================")

    if not p.exists():
        print("MISSING")
        continue

    lines = p.read_text(encoding="utf-8", errors="replace").splitlines()

    for i, line in enumerate(lines, start=1):
        if any(pattern in line for pattern in patterns):
            print(f"{i}: {line}")
