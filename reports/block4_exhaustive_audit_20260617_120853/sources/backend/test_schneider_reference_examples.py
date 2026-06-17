from app.engineering.standards.schneider_nfc.cable_reference_tables import (
    schneider_non_buried_k_final,
    schneider_buried_k_final,
    schneider_ampacity_table,
    select_section_from_table,
)
import json

def close(a, b, tol=0.02):
    return abs(float(a) - float(b)) <= tol

report = []

# ============================================================
# TEST 1 — Schneider NF C 15-100 §523.7 non enterré
# ============================================================
# PR triphasé + neutre, chemin perforé, 5 groupements,
# air 40°C, neutre chargé, Ib=58 A, In=63 A
# K = 1 x 0.75 x 0.91 x 0.84 = 0.5733 ≈ 0.57
# Iz' = 63 / 0.57 = 110.5 A
# Cu PR3 E : 127 A -> 25 mm²
# Al PR3 E : 120 A -> 35 mm²

k1 = schneider_non_buried_k_final(
    installation_method="perforated_tray",
    grouped_circuits=5,
    ambient_temperature_c=40,
    insulation_type="xlpe",
    third_harmonic_percent=20,
    cables_per_phase=1,
    symmetry_respected=True,
)

iz_equiv_1 = round(63 / k1["K_final"], 2)

cu_table_1 = schneider_ampacity_table(
    is_buried=False,
    selection_letter=k1["selection_letter"],
    conductor_material="copper",
    insulation_type="xlpe",
    loaded_conductors=3,
)

al_table_1 = schneider_ampacity_table(
    is_buried=False,
    selection_letter=k1["selection_letter"],
    conductor_material="aluminum",
    insulation_type="xlpe",
    loaded_conductors=3,
)

cu_sec_1, cu_amp_1 = select_section_from_table(cu_table_1, iz_equiv_1)
al_sec_1, al_amp_1 = select_section_from_table(al_table_1, iz_equiv_1)

checks_1 = {
    "selection_letter_E": k1["selection_letter"] == "E",
    "K1": close(k1["K1"], 1.00),
    "K2": close(k1["K2"], 0.75),
    "K3": close(k1["K3"], 0.91),
    "Kn": close(k1["Kn"], 0.84),
    "K_final": close(k1["K_final"], 0.573, 0.01),
    "Iz_equiv": close(iz_equiv_1, 110.5, 1.0),
    "cu_section": cu_sec_1 == 25,
    "cu_ampacity": cu_amp_1 == 127,
    "al_section": al_sec_1 == 35,
    "al_ampacity": al_amp_1 == 120,
}

report.append({
    "test": "SCHNEIDER_5237_NON_BURIED_NEUTRAL_LOADED",
    "status": "PASS" if all(checks_1.values()) else "FAIL",
    "expected": {
        "K": 0.57,
        "Iz_equiv_A": 110.5,
        "Cu": "25 mm2 / 127 A",
        "Al": "35 mm2 / 120 A",
    },
    "got": {
        "K_details": k1,
        "Iz_equiv_A": iz_equiv_1,
        "Cu": f"{cu_sec_1} mm2 / {cu_amp_1} A",
        "Al": f"{al_sec_1} mm2 / {al_amp_1} A",
    },
    "checks": checks_1,
})

# ============================================================
# TEST 2 — Schneider NF C 15-100 §52GK enterré
# ============================================================
# PR triphasé + neutre, fourreaux enterrés, 25 cm d'un autre circuit,
# sol humide, sol 25°C, neutre non chargé, Ib=58 A, In=63 A
# K4 = 0.80 x 0.93 = 0.74
# K5 = 0.71
# K6 = 1.13
# K7 = 0.96
# K = 0.57
# Iz' = 63 / 0.57 = 110.5 A
# Cu : 113 A -> 16 mm²
# Al : 111 A -> 25 mm²

k2 = schneider_buried_k_final(
    installation_method="in_conduits",
    buried_spacing="0.25m",
    buried_circuits=2,
    buried_layers=1,
    soil_nature="humid",
    soil_temperature_c=25,
    insulation_type="xlpe",
    third_harmonic_percent=0,
    cables_per_phase=1,
    symmetry_respected=True,
)

iz_equiv_2 = round(63 / k2["K_final"], 2)

cu_table_2 = schneider_ampacity_table(
    is_buried=True,
    selection_letter=k2["selection_letter"],
    conductor_material="copper",
    insulation_type="xlpe",
    loaded_conductors=3,
)

al_table_2 = schneider_ampacity_table(
    is_buried=True,
    selection_letter=k2["selection_letter"],
    conductor_material="aluminum",
    insulation_type="xlpe",
    loaded_conductors=3,
)

cu_sec_2, cu_amp_2 = select_section_from_table(cu_table_2, iz_equiv_2)
al_sec_2, al_amp_2 = select_section_from_table(al_table_2, iz_equiv_2)

checks_2 = {
    "selection_letter_D": k2["selection_letter"] == "D",
    "K4": close(k2["K4"], 0.74, 0.02),
    "K5": close(k2["K5"], 0.71, 0.02),
    "K6": close(k2["K6"], 1.13, 0.02),
    "K7": close(k2["K7"], 0.96, 0.02),
    "Kn": close(k2["Kn"], 1.00),
    "K_final": close(k2["K_final"], 0.57, 0.02),
    "Iz_equiv": close(iz_equiv_2, 110.5, 1.5),
    "cu_section": cu_sec_2 == 16,
    "cu_ampacity": cu_amp_2 == 113,
    "al_section": al_sec_2 == 25,
    "al_ampacity": al_amp_2 == 111,
}

report.append({
    "test": "SCHNEIDER_52GK_BURIED_NEUTRAL_NOT_LOADED",
    "status": "PASS" if all(checks_2.values()) else "FAIL",
    "expected": {
        "K": 0.57,
        "Iz_equiv_A": 110.5,
        "Cu": "16 mm2 / 113 A",
        "Al": "25 mm2 / 111 A",
    },
    "got": {
        "K_details": k2,
        "Iz_equiv_A": iz_equiv_2,
        "Cu": f"{cu_sec_2} mm2 / {cu_amp_2} A",
        "Al": f"{al_sec_2} mm2 / {al_amp_2} A",
    },
    "checks": checks_2,
})

# ============================================================
# TEST 3 — Harmoniques 15% à 33%
# ============================================================

k_h_15_33 = schneider_non_buried_k_final(
    installation_method="perforated_tray",
    grouped_circuits=1,
    ambient_temperature_c=30,
    insulation_type="xlpe",
    third_harmonic_percent=25,
    cables_per_phase=1,
    symmetry_respected=True,
)

checks_3 = {
    "Kn_0_84": close(k_h_15_33["Kn"], 0.84),
    "neutral_loaded": k_h_15_33["neutral_loaded"] is True,
    "neutral_rule": "0.84" in k_h_15_33["neutral_section_rule"],
    "K_final_0_84": close(k_h_15_33["K_final"], 0.84),
}

report.append({
    "test": "SCHNEIDER_HARMONICS_15_TO_33",
    "status": "PASS" if all(checks_3.values()) else "FAIL",
    "expected": {
        "Kn": 0.84,
        "rule": "Sn = Sph, derating 1/0.84",
    },
    "got": k_h_15_33,
    "checks": checks_3,
})

# ============================================================
# TEST 4 — Harmoniques >33%
# ============================================================

k_h_gt_33 = schneider_non_buried_k_final(
    installation_method="perforated_tray",
    grouped_circuits=1,
    ambient_temperature_c=30,
    insulation_type="xlpe",
    third_harmonic_percent=40,
    cables_per_phase=1,
    symmetry_respected=True,
)

expected_kn_gt33 = round(0.84 / 1.45, 3)
expected_multiplier = round(1.45 / 0.84, 3)

checks_4 = {
    "Kn_equivalent": close(k_h_gt_33["Kn"], expected_kn_gt33, 0.001),
    "neutral_loaded": k_h_gt_33["neutral_loaded"] is True,
    "oversizing_multiplier": close(k_h_gt_33["neutral_oversizing_multiplier"], expected_multiplier, 0.001),
    "K_final": close(k_h_gt_33["K_final"], expected_kn_gt33, 0.001),
    "rule_mentions_oversizing": "oversizing" in k_h_gt_33["neutral_section_rule"],
}

report.append({
    "test": "SCHNEIDER_HARMONICS_GT_33",
    "status": "PASS" if all(checks_4.values()) else "FAIL",
    "expected": {
        "Kn_equivalent": expected_kn_gt33,
        "neutral_oversizing_multiplier": expected_multiplier,
        "rule": "Sn/Sph according to multipolar/unipolar Schneider logic",
    },
    "got": k_h_gt_33,
    "checks": checks_4,
})

print(json.dumps(report, indent=2, ensure_ascii=False))

if any(r["status"] == "FAIL" for r in report):
    raise SystemExit("SCHNEIDER_REFERENCE_TESTS_FAILED")

print("\nALL_SCHNEIDER_REFERENCE_TESTS_PASS")
