from pathlib import Path

files = [
    Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py"),
    Path("app/schemas/premium_cable_sizing_schema.py"),
]

for p in files:
    print("\n" + "="*100)
    print(p)
    print("="*100)
    s = p.read_text(encoding="utf-8", errors="ignore").splitlines()
    for i, line in enumerate(s, 1):
        if any(k in line for k in [
            "fault_current_ka",
            "icc_amont",
            "automatic_schneider_a48",
            "transformer_kva",
            "transformer_uk_percent",
            "upstream_network_scc_mva",
            "calculate_icc",
        ]):
            print(f"{i}: {line}")
