from app.engineering.short_circuit.schneider_icc_tables import ICC_DATA
from app.engineering.short_circuit.schneider_icc_engine import estimate_icc_aval_a50

table = ICC_DATA["icc_amont_aval_lookup"]

print("=" * 80)
print("STRUCTURE TABLE ICC A50")
print("=" * 80)

print("Icc amont values:")
print(table["icc_amont_values"])

print("\nNombre lignes Icc aval:")
print(len(table["icc_aval_values"]))

print("\nPremiere ligne Icc aval:")
print(table["icc_aval_values"][0])

print("\nDerniere ligne Icc aval:")
print(table["icc_aval_values"][-1])


print("\n" + "=" * 80)
print("TESTS EXACTS A50 PDF SCHNEIDER")
print("=" * 80)

tests = [
    # Exemple officiel page A49/A50 :
    # Icc amont 28 kA -> ligne 30 kA, Cu 50 mm2, 14 m => Icc aval 18 kA
    {
        "label": "Exemple Schneider A49: 28kA, Cu 50mm2, 14m",
        "icc_amont_ka": 28,
        "material": "copper",
        "section": 50,
        "length_m": 14,
        "expected": 18.0,
    },

    # Points visibles du tableau A50 cuivre 400 V
    {
        "label": "A50 Cu 2.5mm2 20m, amont 36kA",
        "icc_amont_ka": 36,
        "material": "copper",
        "section": 2.5,
        "length_m": 20,
        "expected": 11.4,
    },
    {
        "label": "A50 Cu 10mm2 20m, amont 36kA",
        "icc_amont_ka": 36,
        "material": "copper",
        "section": 10,
        "length_m": 20,
        "expected": 14.5,
    },
    {
        "label": "A50 Cu 95mm2 20m, amont 36kA",
        "icc_amont_ka": 36,
        "material": "copper",
        "section": 95,
        "length_m": 20,
        "expected": 21.2,
    },
]

errors = 0

for t in tests:
    result = estimate_icc_aval_a50(
        icc_amont_ka=t["icc_amont_ka"],
        material=t["material"],
        section=t["section"],
        length_m=t["length_m"],
        network_type="three_phase_400v",
    )

    actual = result["icc_aval_ka"]
    ok = actual == t["expected"]

    print("\n" + t["label"])
    print("  attendu :", t["expected"])
    print("  obtenu  :", actual)
    print("  statut  :", "OK" if ok else "ERREUR")
    print("  details :", result)

    if not ok:
        errors += 1


print("\n" + "=" * 80)
print("VERDICT ICC A50")
print("=" * 80)

if errors == 0:
    print("TABLE ICC A50 OK : les points critiques correspondent au PDF Schneider.")
else:
    print(f"TABLE ICC A50 NON CONFORME : {errors} ecart(s).")
