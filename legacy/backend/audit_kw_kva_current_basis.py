from pathlib import Path

p = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py")
lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()

keywords = [
    "def calculate_design_current",
    "input_mode",
    "power_kw",
    "power_kva",
    "efficiency",
    "power_factor",
    "apparent_power_kva",
    "derived_power_kw",
]

for i, line in enumerate(lines, 1):
    if any(k in line for k in keywords):
        start = max(1, i - 5)
        end = min(len(lines), i + 20)
        print("\n" + "="*90)
        for j in range(start, end + 1):
            print(f"{j}: {lines[j-1]}")
