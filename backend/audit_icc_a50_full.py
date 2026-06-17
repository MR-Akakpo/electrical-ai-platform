from app.engineering.short_circuit.schneider_icc_tables import ICC_DATA
from app.engineering.short_circuit.schneider_icc_engine import estimate_icc_aval_a50
import json

data = ICC_DATA["icc_amont_aval_lookup"]

print("=" * 90)
print("AUDIT COMPLET TABLE ICC A50")
print("=" * 90)

print("\n1) VALEURS ICC AMONT DISPONIBLES")
print(data["icc_amont_values"])

print("\n2) DIMENSIONS MATRICE ICC AVAL")
rows = data["icc_aval_values"]
print("Nombre lignes :", len(rows))
print("Nombre colonnes par ligne :", [len(r) for r in rows])

print("\n3) CONTENU BRUT DES CLES")
for k, v in data.items():
    if k != "icc_aval_values":
        print(f"\n{k}:")
        print(json.dumps(v, indent=2, ensure_ascii=False))

print("\n4) VERIFICATION MONOTONIE DES ICC AMONT")
amont = data["icc_amont_values"]
for i in range(len(amont) - 1):
    if amont[i] <= amont[i + 1]:
        print("ERREUR ordre Icc amont :", amont[i], amont[i+1])

print("\n5) VERIFICATION MATRICE ICC AVAL")
expected_cols = len(rows[0])
errors = 0

for i, row in enumerate(rows):
    if len(row) != expected_cols:
        print(f"ERREUR ligne {i}: {len(row)} colonnes au lieu de {expected_cols}")
        errors += 1

    for j, val in enumerate(row):
        if val is None:
            print(f"ERREUR valeur None ligne {i}, colonne {j}")
            errors += 1
        elif not isinstance(val, (int, float)):
            print(f"ERREUR type ligne {i}, colonne {j}: {type(val)}")
            errors += 1
        elif val <= 0:
            print(f"ERREUR valeur <=0 ligne {i}, colonne {j}: {val}")
            errors += 1

print("\n6) TESTS DE COHERENCE PHYSIQUE")
print("Principe attendu : pour une meme colonne, Icc aval diminue quand Icc amont diminue.")
for col in range(expected_cols):
    previous = None
    for row_index, row in enumerate(rows):
        val = row[col]
        if previous is not None and val > previous:
            print(f"ALERTE monotonie colonne {col}: ligne {row_index}, {val} > {previous}")
            errors += 1
        previous = val

print("\n7) TESTS DE RECHERCHE SUR CAS CRITIQUES")
tests = [
    (50, "copper", 50, 14),
    (40, "copper", 2.5, 20),
    (40, "copper", 10, 20),
    (40, "copper", 35, 20),
    (40, "copper", 95, 20),
    (40, "aluminum", 10, 20),
    (40, "aluminum", 95, 20),
]

for icc, mat, sec, length in tests:
    try:
        r = estimate_icc_aval_a50(icc, mat, sec, length)
        print(f"{mat} | amont={icc} kA | S={sec} mm2 | L={length} m -> aval={r['icc_aval_ka']} kA | ligne={r['icc_amont_selected_ka']} | Ltable={r['length_selected_m']}")
    except Exception as e:
        print("ERREUR TEST:", icc, mat, sec, length, repr(e))
        errors += 1

print("\n8) VERDICT")
if errors == 0:
    print("TABLE ICC A50 BASE : STRUCTURE OK")
else:
    print(f"TABLE ICC A50 BASE : {errors} ERREUR(S)/ALERTE(S) A VERIFIER")
