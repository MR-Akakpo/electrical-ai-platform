from app.engineering.short_circuit.schneider_icc_engine import estimate_icc_aval_a50
import json

tests = [
    # Valeurs exactes déjà validées
    ("cu_exact", 30, "copper", 35, 15),
    ("alu_exact", 40, "aluminum", 95, 26),
    ("schneider_example", 28, "copper", 50, 14),

    # Valeurs NON présentes : doivent prendre immédiatement supérieur
    # 36 kA -> 40 kA
    ("icc_superior", 36, "copper", 35, 15),

    # 32 mm2 cuivre -> 35 mm2
    ("section_superior_cu", 30, "copper", 32, 15),

    # 90 mm2 alu -> 95 mm2
    ("section_superior_alu", 40, "aluminum", 90, 26),

    # 14.2 m sur Cu 35 -> 15 m
    ("length_superior_cu", 30, "copper", 35, 14.2),

    # 25.2 m sur Alu 95 -> 26 m
    ("length_superior_alu", 40, "aluminum", 95, 25.2),
]

for name, icc, mat, sec, length in tests:
    r = estimate_icc_aval_a50(icc, mat, sec, length)
    print("\n" + name)
    print(json.dumps({
        "icc_amont_saisi": icc,
        "icc_amont_retenu": r["icc_amont_selected_ka"],
        "section_saisie": sec,
        "section_retenue": r["section_selected"],
        "longueur_saisie": length,
        "longueur_retenue": r["length_selected_m"],
        "icc_aval_ka": r["icc_aval_ka"],
        "column_index": r["column_index"],
    }, indent=2))
