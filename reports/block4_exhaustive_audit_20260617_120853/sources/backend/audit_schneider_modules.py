from pathlib import Path
import importlib.util
import inspect

print("=" * 80)
print("AUDIT MODULES SCHNEIDER / NFC")
print("=" * 80)

paths = [
    "app/engineering/standards/schneider_nfc",
    "app/engineering/short_circuit",
    "app/engineering/iec_ampacity",
]

for folder in paths:
    p = Path(folder)
    print(f"\nDOSSIER: {folder}")
    if not p.exists():
        print("  MANQUANT")
        continue

    for f in sorted(p.rglob("*.py")):
        print(f"  - {f}")

print("\n" + "=" * 80)
print("RECHERCHE TABLES / FONCTIONS CLES")
print("=" * 80)

keywords = [
    "A38", "A39", "A40", "A41", "A42", "A44", "A48", "A49", "A50", "A51",
    "icc", "Icc", "ampacity", "schneider", "voltage", "k_final",
    "K1", "K2", "K3", "K4", "K5", "K6", "K7", "Kn", "Ks",
]

for root in paths:
    p = Path(root)
    if not p.exists():
        continue

    for f in sorted(p.rglob("*.py")):
        text = f.read_text(encoding="utf-8", errors="replace")
        hits = [kw for kw in keywords if kw in text]
        if hits:
            print(f"\n{f}")
            print("  mots clés:", ", ".join(hits))

            for i, line in enumerate(text.splitlines(), start=1):
                if any(kw in line for kw in keywords):
                    print(f"  L{i}: {line[:160]}")

print("\n" + "=" * 80)
print("TEST FONCTION ICC AVAL A50")
print("=" * 80)

try:
    from app.engineering.short_circuit.schneider_icc_engine import estimate_icc_aval_a50

    tests = [
        {"icc_amont_ka": 28, "material": "copper", "section": 50, "length_m": 14},
        {"icc_amont_ka": 36, "material": "copper", "section": 2.5, "length_m": 20},
        {"icc_amont_ka": 36, "material": "copper", "section": 10, "length_m": 20},
        {"icc_amont_ka": 36, "material": "copper", "section": 95, "length_m": 20},
    ]

    for t in tests:
        r = estimate_icc_aval_a50(**t, network_type="three_phase_400v")
        print("\nINPUT:", t)
        print("OUTPUT:", r)

except Exception as e:
    print("ERREUR TEST ICC AVAL:", repr(e))

print("\n" + "=" * 80)
print("AUDIT TERMINE")
print("=" * 80)
