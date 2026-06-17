from app.engineering.short_circuit.schneider_icc_engine import estimate_icc_aval_a50
import json

tests = [
    # CUIVRE - exacts
    ("Cu_2.5_24m_40kA", 40, "copper", 2.5, 24),
    ("Cu_10_24m_40kA", 40, "copper", 10, 24),
    ("Cu_25_43m_25kA", 25, "copper", 25, 43),
    ("Cu_70_60m_20kA", 20, "copper", 70, 60),
    ("Cu_150_79m_30kA", 30, "copper", 150, 79),
    ("Cu_240_116m_50kA", 50, "copper", 240, 116),

    # ALUMINIUM - exacts
    ("Al_10_23m_40kA", 40, "aluminum", 10, 23),
    ("Al_25_27m_30kA", 30, "aluminum", 25, 27),
    ("Al_50_26m_25kA", 25, "aluminum", 50, 26),
    ("Al_95_26m_40kA", 40, "aluminum", 95, 26),
    ("Al_185_42m_20kA", 20, "aluminum", 185, 42),
    ("Al_240_73m_15kA", 15, "aluminum", 240, 73),

    # Valeurs intermédiaires
    ("Cu_section_33_to_35", 30, "copper", 33, 14.4),
    ("Cu_icc_22_to_25", 22, "copper", 50, 14),
    ("Al_section_88_to_95", 36, "aluminum", 88, 25.2),
    ("Al_length_25.2_to_26", 40, "aluminum", 95, 25.2),
]

print("=" * 90)
print("DERNIERE VERIFICATION FIABILITE A50")
print("=" * 90)

for name, icc, mat, sec, length in tests:
    r = estimate_icc_aval_a50(icc, mat, sec, length)
    print(json.dumps({
        "case": name,
        "material": r["material"],
        "section_saisie": sec,
        "section_retenue": r["section_selected"],
        "longueur_saisie": length,
        "longueur_retenue": r["length_selected_m"],
        "icc_amont_saisi": icc,
        "icc_amont_retenu": r["icc_amont_selected_ka"],
        "icc_aval_ka": r["icc_aval_ka"],
        "col": r["column_index"],
    }, ensure_ascii=False))
