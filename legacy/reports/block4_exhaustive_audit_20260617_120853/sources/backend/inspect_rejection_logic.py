from pathlib import Path

p = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py")
lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()

for i, line in enumerate(lines, start=1):
    if "rejection_reasons" in line or "ampacity_comfort_ok" in line or "short_circuit_ok" in line or "protection_ok" in line:
        print("\n" + "="*80)
        print(f"Ligne {i}: {line}")
        print("="*80)
        for j in range(max(1, i-8), min(len(lines), i+12)+1):
            print(f"{j}: {lines[j-1]}")
