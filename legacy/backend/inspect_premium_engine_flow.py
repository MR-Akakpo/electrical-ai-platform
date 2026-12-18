from inspect import signature
from pathlib import Path

from app.engineering.cable_sizing_premium.cable_sizing_premium_engine import run_premium_cable_sizing

print("=" * 100)
print("SIGNATURE run_premium_cable_sizing")
print("=" * 100)
print(signature(run_premium_cable_sizing))

print("\n" + "=" * 100)
print("PARAMETRES DISPONIBLES")
print("=" * 100)
for name, param in signature(run_premium_cable_sizing).parameters.items():
    print(f"- {name} = {param.default}")

print("\n" + "=" * 100)
print("APPELS SCHNEIDER DANS LE MOTEUR")
print("=" * 100)

p = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py")
s = p.read_text(encoding="utf-8", errors="ignore").splitlines()

keywords = [
    "schneider_non_buried_k_final",
    "schneider_buried_k_final",
    "is_buried_installation",
    "buried_methods",
    "soil_nature",
    "soil_temperature_c",
    "buried_spacing",
    "buried_circuits",
    "grouped_circuits",
    "third_harmonic_percent",
    "global_factor",
    "K_final",
]

for i, line in enumerate(s, start=1):
    if any(k in line for k in keywords):
        start = max(1, i - 3)
        end = min(len(s), i + 5)
        print("\n" + "-" * 100)
        print(f"Ligne {i}: {line}")
        print("-" * 100)
        for j in range(start, end + 1):
            print(f"{j}: {s[j-1]}")
