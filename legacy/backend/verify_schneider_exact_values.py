from app.engineering.standards.schneider_nfc.cable_reference_tables import (
    SCHNEIDER_A39_CU_ROWS,
    SCHNEIDER_A39_COLUMNS,
    SCHNEIDER_A41_CU_ROWS,
    SCHNEIDER_A41_COLUMNS,
    K3_AIR_TEMPERATURE_EXACT,
    K2_GROUPING_EXACT,
)
from app.engineering.short_circuit.schneider_icc_engine import estimate_icc_aval_a50

def check(label, actual, expected):
    ok = actual == expected
    print(f"{'OK' if ok else 'ERREUR'} | {label} | code={actual} | pdf={expected}")
    return ok

errors = 0

print("\n=== A39 NON ENTERRE CUIVRE ===")
idx = SCHNEIDER_A39_COLUMNS.index("E_PR3")

tests_a39 = {
    1.5: 23,
    2.5: 31,
    4: 42,
    6: 54,
    10: 75,
    16: 100,
    25: 127,
    35: 158,
    50: 192,
    70: 246,
    95: 298,
    120: 346,
    150: 395,
    185: 450,
    240: 538,
    300: 621,
}

for section, expected in tests_a39.items():
    actual = SCHNEIDER_A39_CU_ROWS[section][idx]
    if not check(f"A39 Cu PR3 {section} mm2", actual, expected):
        errors += 1

print("\n=== K3 AIR XLPE/PR ===")
tests_k3 = {
    30: 1.00,
    35: 0.96,
    40: 0.91,
    45: 0.87,
    50: 0.82,
}

for temp, expected in tests_k3.items():
    actual = K3_AIR_TEMPERATURE_EXACT["pr_epr"][temp]
    if not check(f"K3 PR/EPR {temp} degC", actual, expected):
        errors += 1

print("\n=== A50 ICC AVAL ===")
tests_icc = [
    # Exemple Schneider A49/A50 : Icc amont 28 kA, Cu 50 mm2, 14 m => 18 kA
    (28, "copper", 50, 14, 18.0),
    (36, "copper", 2.5, 20, 11.4),
    (36, "copper", 10, 20, 14.5),
    (36, "copper", 95, 20, 21.2),
]

for icc, mat, sec, length, expected in tests_icc:
    actual = estimate_icc_aval_a50(
        icc_amont_ka=icc,
        material=mat,
        section=sec,
        length_m=length,
        network_type="three_phase_400v",
    )["icc_aval_ka"]

    if not check(f"A50 Icc {icc}kA {sec}mm2 {length}m", actual, expected):
        errors += 1

print("\n=== VERDICT ===")
if errors == 0:
    print("BASE SCHNEIDER OK : les valeurs principales du PDF correspondent au backend.")
else:
    print(f"BASE SCHNEIDER NON CONFORME : {errors} ecarts trouves.")

