from pathlib import Path
import re

p = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py")
lines = p.read_text(encoding="utf-8").splitlines()

print("=" * 80)
print("SIGNATURE FONCTION PRINCIPALE")
print("=" * 80)

for i, line in enumerate(lines, start=1):
    if line.startswith("def run_") or line.startswith("def run_premium"):
        for j in range(i, min(i + 45, len(lines) + 1)):
            print(f"{j}: {lines[j-1]}")
        break

print("\n" + "=" * 80)
print("OCCURRENCES fault_current_ka =")
print("=" * 80)

for i, line in enumerate(lines, start=1):
    if "fault_current_ka" in line:
        print(f"{i}: {line}")

print("\n" + "=" * 80)
print("IMPORTS ACTUELS")
print("=" * 80)

for i, line in enumerate(lines[:30], start=1):
    print(f"{i}: {line}")
