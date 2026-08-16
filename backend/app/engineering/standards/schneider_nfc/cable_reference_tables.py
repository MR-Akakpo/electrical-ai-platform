def normalize(value):
    return str(value or "").strip().lower()


"""
Schneider / NF C 15-100 cable sizing reference tables.

Source model:
- Non-buried circuits: K = K1 x K2 x K3 x Kn x Ks
- Buried circuits:     K = K4 x K5 x K6 x K7 x Kn x Ks
- Section selection: choose the first ampacity >= Iz / K

This module is added as a verified reference layer.
It does not replace the existing cable engine yet.
"""

from math import inf


STANDARD_SECTIONS_CU = [
    1.5, 2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95,
    120, 150, 185, 240, 300, 400, 500, 630
]

STANDARD_SECTIONS_AL = [
    2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95,
    120, 150, 185, 240, 300, 400, 500, 630
]


# =========================================================
# SELECTION LETTERS
# =========================================================

SELECTION_LETTERS = {
    "conduit": "B",
    "trunking": "B",
    "embedded_conduit": "B",
    "false_ceiling": "B",
    "building_void": "B",
    "moulding": "B",

    "wall": "C",
    "ceiling": "C",
    "non_perforated_tray": "C",

    "perforated_tray_multicore": "E",
    "ladder_multicore": "E",
    "brackets_multicore": "E",
    "free_air_multicore": "E",
    "suspended_multicore": "E",

    "perforated_tray_single_core": "F",
    "ladder_single_core": "F",
    "brackets_single_core": "F",
    "free_air_single_core": "F",
    "suspended_single_core": "F",

    "buried": "D",
    "underground": "D",
    "direct_buried": "D",
    "buried_duct": "D",
}


# =========================================================
# K1 - NON-BURIED INSTALLATION FACTOR
# =========================================================

K1_INSTALLATION = {
    "insulated_material_direct_embedded": 0.70,
    "insulated_material_conduit_embedded": 0.77,
    "multicore_cable": 0.90,
    "building_void_or_duct": 0.95,
    "under_ceiling": 0.95,
    "other": 1.00,
}


# =========================================================
# K2 - NON-BURIED GROUPING FACTOR
# =========================================================

K2_GROUPING = {
    "embedded_or_enclosed_B_C_F": {
        1: 1.00, 2: 0.80, 3: 0.70, 4: 0.65, 5: 0.60,
        6: 0.55, 7: 0.55, 8: 0.50, 9: 0.50,
        12: 0.45, 16: 0.40, 20: 0.40,
    },
    "single_layer_wall_floor_C": {
        1: 1.00, 2: 0.85, 3: 0.79, 4: 0.75, 5: 0.73,
        6: 0.72, 7: 0.72, 8: 0.71, 9: 0.70,
    },
    "single_layer_ceiling_C": {
        1: 1.00, 2: 0.85, 3: 0.76, 4: 0.72, 5: 0.69,
        6: 0.67, 7: 0.66, 8: 0.65, 9: 0.64,
    },
    "perforated_tray_E_F": {
        1: 1.00, 2: 0.88, 3: 0.82, 4: 0.77, 5: 0.76,
        6: 0.73, 7: 0.73, 8: 0.72, 9: 0.72,
    },
    "ladder_brackets_E_F": {
        1: 1.00, 2: 0.88, 3: 0.82, 4: 0.80, 5: 0.80,
        6: 0.79, 7: 0.79, 8: 0.78, 9: 0.78,
    },
}

MULTILAYER_FACTOR = {
    1: 1.00,
    2: 0.80,
    3: 0.73,
    4: 0.70,
    5: 0.70,
}


# =========================================================
# K3 - AIR TEMPERATURE FACTOR
# =========================================================

K3_TEMPERATURE_AIR = {
    "elastomer": {
        10: 1.29, 15: 1.22, 20: 1.15, 25: 1.07, 30: 1.00,
        35: 0.93, 40: 0.82, 45: 0.71, 50: 0.58,
    },
    "pvc": {
        10: 1.22, 15: 1.17, 20: 1.12, 25: 1.06, 30: 1.00,
        35: 0.94, 40: 0.87, 45: 0.79, 50: 0.71,
        55: 0.61, 60: 0.50,
    },
    "pr": {
        10: 1.15, 15: 1.12, 20: 1.08, 25: 1.04, 30: 1.00,
        35: 0.96, 40: 0.91, 45: 0.87, 50: 0.82,
        55: 0.76, 60: 0.71,
    },
}


# =========================================================
# AMPACITY TABLES - NON-BURIED
# Values indexed as: letter -> material -> insulation/conductors
# =========================================================

AMPACITY_NON_BURIED = {
    "B": {
        "copper": {
            "PVC3": {1.5: 15.5, 2.5: 21, 4: 28, 6: 36, 10: 50, 16: 68, 25: 89, 35: 110, 50: 134, 70: 171, 95: 207, 120: 239, 150: 299, 185: 341, 240: 403, 300: 464},
            "PVC2": {1.5: 17.5, 2.5: 24, 4: 32, 6: 41, 10: 57, 16: 76, 25: 96, 35: 119, 50: 144, 70: 184, 95: 223, 120: 259, 150: 319, 185: 364, 240: 430, 300: 497},
            "PR3":  {1.5: 18.5, 2.5: 25, 4: 34, 6: 43, 10: 60, 16: 80, 25: 101, 35: 126, 50: 153, 70: 196, 95: 238, 120: 276, 150: 344, 185: 392, 240: 461, 300: 530},
            "PR2":  {1.5: 19.5, 2.5: 27, 4: 36, 6: 48, 10: 63, 16: 85, 25: 112, 35: 138, 50: 168, 70: 213, 95: 258, 120: 299, 150: 371, 185: 424, 240: 500, 300: 576},
        }
    },
    "C": {
        "copper": {
            "PVC3": {1.5: 22, 2.5: 30, 4: 40, 6: 51, 10: 70, 16: 94, 25: 119, 35: 147, 50: 179, 70: 229, 95: 278, 120: 322, 150: 395, 185: 450, 240: 538, 300: 621},
            "PVC2": {1.5: 23, 2.5: 31, 4: 42, 6: 54, 10: 75, 16: 100, 25: 127, 35: 158, 50: 192, 70: 246, 95: 298, 120: 346, 150: 441, 185: 506, 240: 599, 300: 693},
            "PR3":  {1.5: 24, 2.5: 33, 4: 45, 6: 58, 10: 80, 16: 107, 25: 138, 35: 169, 50: 207, 70: 268, 95: 328, 120: 382, 150: 473, 185: 542, 240: 641, 300: 741},
            "PR2":  {1.5: 26, 2.5: 36, 4: 49, 6: 63, 10: 86, 16: 115, 25: 149, 35: 185, 50: 225, 70: 289, 95: 352, 120: 410, 150: 504, 185: 575, 240: 679, 300: 783},
        }
    },
    "E": "same_as_C",
    "F": "same_as_C",
}


# =========================================================
# K4/K5/K6/K7 - BURIED CIRCUITS
# =========================================================

K6_SOIL = {
    "very_wet": 1.21,
    "wet": 1.13,
    "normal": 1.05,
    "dry": 1.00,
    "very_dry": 0.86,
}

K7_SOIL_TEMPERATURE = {
    "pvc": {
        10: 1.10, 15: 1.05, 20: 1.00, 25: 0.95, 30: 0.89,
        35: 0.84, 40: 0.77, 45: 0.71, 50: 0.63, 55: 0.55, 60: 0.45,
    },
    "pr_epr": {
        10: 1.07, 15: 1.04, 20: 1.00, 25: 0.96, 30: 0.93,
        35: 0.89, 40: 0.85, 45: 0.80, 50: 0.76, 55: 0.71, 60: 0.65,
    },
}

AMPACITY_BURIED = {
    "copper": {
        "PVC3": {1.5: 26, 2.5: 34, 4: 44, 6: 56, 10: 74, 16: 96, 25: 123, 35: 147, 50: 174, 70: 216, 95: 256, 120: 290, 150: 328, 185: 367, 240: 424, 300: 480},
        "PVC2": {1.5: 32, 2.5: 42, 4: 54, 6: 67, 10: 90, 16: 116, 25: 148, 35: 178, 50: 211, 70: 261, 95: 308, 120: 351, 150: 397, 185: 445, 240: 514, 300: 581},
        "PR3":  {1.5: 31, 2.5: 41, 4: 53, 6: 66, 10: 87, 16: 113, 25: 144, 35: 174, 50: 206, 70: 254, 95: 301, 120: 343, 150: 387, 185: 434, 240: 501, 300: 565},
        "PR2":  {1.5: 37, 2.5: 48, 4: 63, 6: 80, 10: 104, 16: 136, 25: 173, 35: 208, 50: 247, 70: 304, 95: 360, 120: 410, 150: 463, 185: 518, 240: 598, 300: 677},
    },
    "aluminium": {
        "PVC3": {10: 57, 16: 74, 25: 94, 35: 114, 50: 134, 70: 167, 95: 197, 120: 224, 150: 254, 185: 285, 240: 328, 300: 371},
        "PVC2": {10: 68, 16: 88, 25: 114, 35: 137, 50: 161, 70: 200, 95: 237, 120: 270, 150: 304, 185: 343, 240: 396, 300: 447},
        "PR3":  {10: 67, 16: 87, 25: 111, 35: 134, 50: 160, 70: 197, 95: 234, 120: 266, 150: 300, 185: 337, 240: 388, 300: 440},
        "PR2":  {10: 80, 16: 104, 25: 133, 35: 160, 50: 188, 70: 233, 95: 275, 120: 314, 150: 359, 185: 398, 240: 458, 300: 520},
    },
}


# =========================================================
# NEUTRAL / HARMONICS AND PARALLEL SYMMETRY
# =========================================================

def neutral_factor(thdi_percent=None):
    if thdi_percent is None:
        return 0.84

    thdi = float(thdi_percent)

    if thdi < 15:
        return 1.00

    if thdi <= 33:
        return 0.84

    return 0.84 / 1.45


def parallel_symmetry_factor(parallel_count=1, symmetry_respected=True):
    p = int(parallel_count or 1)

    if p <= 1:
        return 1.00

    if symmetry_respected and p in [2, 4]:
        return 1.00

    if p in [2, 3, 4]:
        return 0.80

    return 0.80


# =========================================================
# HELPERS
# =========================================================

def nearest_factor(table, value):
    keys = sorted(table.keys())
    selected = keys[0]
    for key in keys:
        if value >= key:
            selected = key
    return table[selected]


def get_insulation_key(
    insulation,
    loaded_conductors=3,
):
    insulation_value = _strict_insulation(
        insulation
    )

    loaded = _strict_loaded_conductors(
        loaded_conductors
    )

    base = (
        "PR"
        if insulation_value == "xlpe"
        else "PVC"
    )

    return f"{base}{loaded}"



def ampacity_non_buried(
    letter,
    material,
    insulation,
    loaded_conductors=3,
):
    """
    Return an exact Schneider A39 non-buried table.

    Fail-closed rules:
    - unsupported inputs raise ValueError;
    - aluminium never falls back to copper;
    - E/F never fall back to C;
    - only exact verified columns are returned.
    """
    letter_key = _strict_selection_letter(
        letter
    )

    material_key = _strict_material(
        material
    )

    insulation_key = _strict_insulation(
        insulation
    )

    loaded = _strict_loaded_conductors(
        loaded_conductors
    )

    column_error = None

    try:
        column = _a39_column(
            letter=letter_key,
            insulation_type=insulation_key,
            loaded_conductors=loaded,
        )

    except ValueError as exc:
        column_error = exc

    else:
        rows = (
            SCHNEIDER_A39_AL_ROWS
            if material_key == "aluminum"
            else SCHNEIDER_A39_CU_ROWS
        )

        index = SCHNEIDER_A39_COLUMNS.index(
            column
        )

        table = {
            float(section): float(values[index])
            for section, values in rows.items()
            if values[index] is not None
        }

        if table:
            return dict(sorted(table.items()))

        column_error = ValueError(
            "EMPTY_SCHNEIDER_A39_TABLE: "
            f"{letter_key}_{material_key}_"
            f"{insulation_key}_{loaded}"
        )

    # Legacy values are accepted only for exact
    # B/C copper combinations. No cross-material
    # or cross-installation fallback is permitted.
    if (
        letter_key in {"B", "C"}
        and material_key == "copper"
    ):
        legacy_letter = AMPACITY_NON_BURIED.get(
            letter_key
        )

        if isinstance(legacy_letter, dict):
            legacy_material = legacy_letter.get(
                "copper"
            )

            insulation_code = (
                "PR"
                if insulation_key == "xlpe"
                else "PVC"
            )

            key = (
                f"{insulation_code}{loaded}"
            )

            if isinstance(
                legacy_material,
                dict,
            ):
                table = legacy_material.get(
                    key
                )

                if table:
                    return {
                        float(section): float(ampacity)
                        for section, ampacity
                        in sorted(table.items())
                    }

    raise ValueError(
        "UNSUPPORTED_SCHNEIDER_NON_BURIED_"
        "AMPACITY_COMBINATION: "
        f"letter={letter_key}, "
        f"material={material_key}, "
        f"insulation={insulation_key}, "
        f"loaded_conductors={loaded}. "
        "No exact verified table exists."
    ) from column_error



def ampacity_buried(material, insulation, loaded_conductors=3):
    material = str(material).lower()
    key = get_insulation_key(insulation, loaded_conductors)
    return AMPACITY_BURIED[material][key]


def select_section_from_table(ampacity_table, iz_equivalent):
    for section in sorted(ampacity_table.keys()):
        if ampacity_table[section] >= iz_equivalent:
            return section, ampacity_table[section]
    return None, None


def validate_non_buried_example():
    """
    Document example:
    PR cable, 58 A, perforated tray, 5 grouped circuits,
    air 40°C, neutral loaded.
    K = 1 x 0.76 x 0.91 x 0.84 = 0.58
    Iz equivalent = 63 / 0.580944 = 108.445 A
    Expected copper section = 25 mm2 for E/PR3 table.
    """
    iz = 63
    k = 1.00 * 0.76 * 0.91 * 0.84
    iz_equiv = iz / k
    table = ampacity_non_buried("E", "copper", "xlpe", 3)
    section, ampacity = select_section_from_table(table, iz_equiv)

    return {
        "case": "SCHNEIDER_NON_BURIED_EXAMPLE",
        "k": round(k, 3),
        "iz_equivalent_a": round(iz_equiv, 1),
        "selected_section_mm2": section,
        "selected_ampacity_a": ampacity,
        "expected_section_mm2": 25,
        "passed": section == 25,
    }


def validate_buried_example():
    """
    Document example:
    PR cable, 58 A, buried duct at 25 cm from another circuit,
    wet soil, soil temperature 25°C.
    K = 0.74 x 0.71 x 1.13 x 0.96 = 0.57
    Iz equivalent = 63 / 0.57 = 110.5 A
    Expected copper section = 16 mm2 for buried PR3 table.
    """
    iz = 63
    k = 0.74 * 0.71 * 1.13 * 0.96
    iz_equiv = iz / k
    table = ampacity_buried("copper", "xlpe", 3)
    section, ampacity = select_section_from_table(table, iz_equiv)

    return {
        "case": "SCHNEIDER_BURIED_EXAMPLE",
        "k": round(k, 3),
        "iz_equivalent_a": round(iz_equiv, 1),
        "selected_section_mm2": section,
        "selected_ampacity_a": ampacity,
        "expected_section_mm2": 16,
        "passed": section == 16,
    }

# =========================================================
# SCHNEIDER / NF C 15-100 - SELECTION LETTER + K1
# Source: Guide Schneider A38
# =========================================================

SELECTION_LETTER_RULES = {
    "multicore_conduit_trunking_visible_or_embedded": "B",
    "multicore_building_void_false_ceiling": "B",
    "multicore_duct_moulding_skirting_architrave": "B",

    "multicore_on_wall_or_ceiling": "C",
    "multicore_non_perforated_tray": "C",

    "multicore_ladder_perforated_tray": "E",
    "multicore_spaced_from_wall": "E",
    "multicore_suspended": "E",

    "singlecore_ladder_perforated_tray": "F",
    "singlecore_spaced_from_wall": "F",
    "singlecore_suspended": "F",
}

INSTALLATION_METHOD_TO_SELECTION_CASE = {
    "conduit": "multicore_conduit_trunking_visible_or_embedded",
    "trunking": "multicore_conduit_trunking_visible_or_embedded",
    "building_void": "multicore_building_void_false_ceiling",
    "false_ceiling": "multicore_building_void_false_ceiling",
    "duct": "multicore_duct_moulding_skirting_architrave",
    "moulding": "multicore_duct_moulding_skirting_architrave",
    "skirting": "multicore_duct_moulding_skirting_architrave",

    "wall": "multicore_on_wall_or_ceiling",
    "ceiling": "multicore_on_wall_or_ceiling",
    "non_perforated_tray": "multicore_non_perforated_tray",

    "perforated_tray": "multicore_ladder_perforated_tray",
    "ladder": "multicore_ladder_perforated_tray",
    "cable_tray": "multicore_ladder_perforated_tray",
    "spaced_from_wall": "multicore_spaced_from_wall",
    "suspended": "multicore_suspended",
}

K1_INSTALLATION_EXACT = {
    "b_thermal_insulating_material_direct": 0.70,
    "b_conduit_in_thermal_insulating_material": 0.77,
    "b_multicore_cables": 0.90,
    "b_building_void_or_duct": 0.95,
    "c_under_ceiling": 0.95,
    "other_cases": 1.00,
}

INSTALLATION_METHOD_TO_K1_CASE = {
    "thermal_insulating_material_direct": "b_thermal_insulating_material_direct",
    "insulating_wall_direct": "b_thermal_insulating_material_direct",

    "conduit_in_thermal_insulation": "b_conduit_in_thermal_insulating_material",
    "embedded_conduit_insulation": "b_conduit_in_thermal_insulating_material",

    "multicore_cable": "b_multicore_cables",

    "building_void": "b_building_void_or_duct",
    "duct": "b_building_void_or_duct",
    "caniveau": "b_building_void_or_duct",

    "under_ceiling": "c_under_ceiling",
    "ceiling": "c_under_ceiling",

    "conduit": "other_cases",
    "trunking": "other_cases",
    "wall": "other_cases",
    "perforated_tray": "other_cases",
    "ladder": "other_cases",
    "cable_tray": "other_cases",
    "free_air": "other_cases",
}


def selection_letter_from_installation(
    installation_method,
    cable_family="multicore",
):
    method = normalize(installation_method)

    if method in ["buried", "underground", "direct_buried", "d"]:
        return "D"

    if normalize(cable_family) in ["singlecore", "single_core", "monocore"]:
        if method in ["perforated_tray", "ladder", "cable_tray"]:
            return "F"
        if method in ["spaced_from_wall", "suspended"]:
            return "F"

    selection_case = INSTALLATION_METHOD_TO_SELECTION_CASE.get(method)

    if selection_case:
        return SELECTION_LETTER_RULES[selection_case]

    return "C"


def k1_from_installation(installation_method):
    method = normalize(installation_method)
    case = INSTALLATION_METHOD_TO_K1_CASE.get(method, "other_cases")

    return {
        "factor": K1_INSTALLATION_EXACT[case],
        "case": case,
        "source": "Schneider Guide BT/HTA 2009 A38 - facteur K1",
    }


def schneider_non_buried_selection_and_k1(
    installation_method,
    cable_family="multicore",
):
    letter = selection_letter_from_installation(
        installation_method=installation_method,
        cable_family=cable_family,
    )

    k1 = k1_from_installation(installation_method)

    return {
        "selection_letter": letter,
        "K1": k1["factor"],
        "K1_case": k1["case"],
        "source": k1["source"],
    }


# =========================================================
# SCHNEIDER / NF C 15-100 - K2 GROUPING FACTOR
# Source: Guide Schneider BT/HTA 2009 A38
# K final non enterré = K1 x K2 x K3 x Kn x Ks
# =========================================================

K2_GROUPING_EXACT = {
    "embedded_or_buried_in_walls": {
        1: 1.00, 2: 0.80, 3: 0.70, 4: 0.65, 5: 0.60,
        6: 0.55, 7: 0.55, 8: 0.50, 9: 0.50,
        12: 0.45, 16: 0.40, 20: 0.40,
    },
    "single_layer_wall_floor_non_perforated": {
        1: 1.00, 2: 0.85, 3: 0.79, 4: 0.75, 5: 0.73,
        6: 0.72, 7: 0.72, 8: 0.71, 9: 0.70,
    },
    "single_layer_ceiling": {
        1: 1.00, 2: 0.85, 3: 0.76, 4: 0.72, 5: 0.69,
        6: 0.67, 7: 0.66, 8: 0.65, 9: 0.64,
    },
    "perforated_horizontal_or_vertical_tray": {
        1: 1.00, 2: 0.88, 3: 0.82, 4: 0.77, 5: 0.76,
        6: 0.73, 7: 0.73, 8: 0.72, 9: 0.72, 12: 0.72,
    },
    "ladder_supports_cleats": {
        1: 1.00, 2: 0.88, 3: 0.82, 4: 0.80, 5: 0.80,
        6: 0.79, 7: 0.79, 8: 0.78, 9: 0.78,
    },
}

K2_MULTILAYER_FACTOR_EXACT = {
    1: 1.00,
    2: 0.80,
    3: 0.73,
    4: 0.70,
    5: 0.70,
}

INSTALLATION_METHOD_TO_K2_CASE = {
    "conduit": "embedded_or_buried_in_walls",
    "trunking": "embedded_or_buried_in_walls",
    "embedded": "embedded_or_buried_in_walls",
    "buried_in_wall": "embedded_or_buried_in_walls",

    "wall": "single_layer_wall_floor_non_perforated",
    "floor": "single_layer_wall_floor_non_perforated",
    "non_perforated_tray": "single_layer_wall_floor_non_perforated",

    "ceiling": "single_layer_ceiling",
    "under_ceiling": "single_layer_ceiling",

    "perforated_tray": "perforated_horizontal_or_vertical_tray",
    "vertical_tray": "perforated_horizontal_or_vertical_tray",

    "ladder": "ladder_supports_cleats",
    "cable_tray": "ladder_supports_cleats",
    "cleats": "ladder_supports_cleats",
    "supports": "ladder_supports_cleats",
}


def nearest_k2_circuit_count(table, circuits):
    c = int(circuits or 1)

    if c in table:
        return c

    available = sorted(table.keys())

    for value in available:
        if c <= value:
            return value

    return available[-1]


def k2_from_grouping(
    installation_method,
    grouped_circuits=1,
    layers=1,
):
    method = normalize(installation_method)

    case = INSTALLATION_METHOD_TO_K2_CASE.get(
        method,
        "embedded_or_buried_in_walls",
    )

    table = K2_GROUPING_EXACT[case]
    selected_circuit_count = nearest_k2_circuit_count(table, grouped_circuits)

    base_k2 = table[selected_circuit_count]

    layer_count = int(layers or 1)
    if layer_count > 5:
        layer_count = 5

    layer_factor = K2_MULTILAYER_FACTOR_EXACT.get(layer_count, 1.00)

    final_k2 = round(base_k2 * layer_factor, 3)

    return {
        "factor": final_k2,
        "base_K2": base_k2,
        "layer_factor": layer_factor,
        "case": case,
        "requested_circuit_count": int(grouped_circuits or 1),
        "selected_circuit_count": selected_circuit_count,
        "layers": layer_count,
        "source": "Schneider Guide BT/HTA 2009 A38 - facteur K2",
    }


def schneider_non_buried_k1_k2_partial(
    installation_method,
    cable_family="multicore",
    grouped_circuits=1,
    layers=1,
):
    base = schneider_non_buried_selection_and_k1(
        installation_method=installation_method,
        cable_family=cable_family,
    )

    k2 = k2_from_grouping(
        installation_method=installation_method,
        grouped_circuits=grouped_circuits,
        layers=layers,
    )

    k_partial = round(base["K1"] * k2["factor"], 3)

    return {
        **base,
        "K2": k2["factor"],
        "K2_base": k2["base_K2"],
        "K2_layer_factor": k2["layer_factor"],
        "K2_case": k2["case"],
        "K_partial_K1_K2": k_partial,
        "partial_formula": "K_partiel = K1 x K2",
        "final_formula": "K = K1 x K2 x K3 x Kn x Ks",
        "status": "PARTIAL_NOT_FINAL",
        "source": "Schneider Guide BT/HTA 2009 A38 - K1/K2",
    }


# =========================================================
# SCHNEIDER / NF C 15-100 - K3 AIR TEMPERATURE FACTOR
# Source: Guide Schneider - facteur K3
# K final non enterré = K1 x K2 x K3 x Kn x Ks
# =========================================================

K3_AIR_TEMPERATURE_EXACT = {
    "rubber": {
        10: 1.29, 15: 1.22, 20: 1.15, 25: 1.07, 30: 1.00,
        35: 0.93, 40: 0.82, 45: 0.71, 50: 0.58,
    },
    "pvc": {
        10: 1.22, 15: 1.17, 20: 1.12, 25: 1.06, 30: 1.00,
        35: 0.94, 40: 0.87, 45: 0.79, 50: 0.71,
        55: 0.61, 60: 0.50,
    },
    "pr_epr": {
        10: 1.15, 15: 1.12, 20: 1.08, 25: 1.04, 30: 1.00,
        35: 0.96, 40: 0.91, 45: 0.87, 50: 0.82,
        55: 0.76, 60: 0.71,
    },
}

INSULATION_TO_K3_FAMILY = {
    "rubber": "rubber",
    "caoutchouc": "rubber",
    "elastomer": "rubber",
    "elastomere": "rubber",

    "pvc": "pvc",
    "polyvinyl_chloride": "pvc",
    "polychlorure_de_vinyle": "pvc",
    "lszh": "pvc",

    "xlpe": "pr_epr",
    "pr": "pr_epr",
    "epr": "pr_epr",
    "hepr": "pr_epr",
    "polyethylene_reticule": "pr_epr",
}


def nearest_k3_temperature(table, ambient_temperature_c):
    temp = float(ambient_temperature_c or 30)
    available = sorted(table.keys())

    if temp in table:
        return int(temp)

    for value in available:
        if temp <= value:
            return value

    return available[-1]


def k3_from_air_temperature(
    ambient_temperature_c=30,
    insulation_type="xlpe",
):
    insulation = normalize(insulation_type)
    family = INSULATION_TO_K3_FAMILY.get(insulation, "pr_epr")

    table = K3_AIR_TEMPERATURE_EXACT[family]
    selected_temperature = nearest_k3_temperature(
        table,
        ambient_temperature_c,
    )

    return {
        "factor": table[selected_temperature],
        "insulation_family": family,
        "requested_temperature_c": float(ambient_temperature_c or 30),
        "selected_temperature_c": selected_temperature,
        "source": "Schneider Guide - facteur K3 temperature ambiante air",
    }


def schneider_non_buried_k1_k2_k3_partial(
    installation_method,
    cable_family="multicore",
    grouped_circuits=1,
    layers=1,
    ambient_temperature_c=30,
    insulation_type="xlpe",
):
    base = schneider_non_buried_k1_k2_partial(
        installation_method=installation_method,
        cable_family=cable_family,
        grouped_circuits=grouped_circuits,
        layers=layers,
    )

    k3 = k3_from_air_temperature(
        ambient_temperature_c=ambient_temperature_c,
        insulation_type=insulation_type,
    )

    k_partial = round(
        base["K_partial_K1_K2"] * k3["factor"],
        3,
    )

    return {
        **base,
        "K3": k3["factor"],
        "K3_insulation_family": k3["insulation_family"],
        "K3_requested_temperature_c": k3["requested_temperature_c"],
        "K3_selected_temperature_c": k3["selected_temperature_c"],
        "K_partial_K1_K2_K3": k_partial,
        "partial_formula": "K_partiel = K1 x K2 x K3",
        "final_formula": "K = K1 x K2 x K3 x Kn x Ks",
        "status": "PARTIAL_NOT_FINAL",
        "source": "Schneider Guide - K1/K2/K3",
    }


# =========================================================
# SCHNEIDER / NF C 15-100 - Kn + Ks
# K final non enterre = K1 x K2 x K3 x Kn x Ks
# =========================================================

def kn_from_neutral_harmonics(third_harmonic_percent=0):
    h3 = float(third_harmonic_percent or 0)

    if h3 < 15:
        return {
            "factor": 1.00,
            "case": "h3_lt_15_neutral_not_loaded",
            "neutral_loaded": False,
            "neutral_section_rule": "Sn = Sph",
            "source": "NF C 15-100 §523.5.2 - Kn",
        }

    if h3 <= 33:
        return {
            "factor": 0.84,
            "case": "h3_15_to_33_neutral_loaded",
            "neutral_loaded": True,
            "neutral_section_rule": "apply Kn = 0.84",
            "source": "NF C 15-100 §523.5.2 - Kn",
        }

    return {
        # Pour ih3 > 33 %, Schneider indique un facteur de dimensionnement
        # global de 1.45 / 0.84. Dans la méthode Iz' = Iz / K,
        # le coefficient équivalent à appliquer dans K est donc 0.84 / 1.45.
        "factor": round(0.84 / 1.45, 3),
        "case": "h3_gt_33_neutral_heavily_loaded",
        "neutral_loaded": True,
        "neutral_section_rule": "neutral oversizing required",
        "neutral_oversizing_multiplier": round(1.45 / 0.84, 3),
        "source": "NF C 15-100 §523.5.2 - Kn",
    }


def ks_from_parallel_symmetry(cables_per_phase=1, symmetry_respected=True):
    n = int(cables_per_phase or 1)

    if n <= 1:
        return {
            "factor": 1.00,
            "case": "single_cable_per_phase",
            "source": "NF C 15-105 §B.5.2 - Ks",
        }

    if symmetry_respected and n in [2, 4]:
        return {
            "factor": 1.00,
            "case": "2_or_4_parallel_cables_symmetry_respected",
            "source": "NF C 15-105 §B.5.2 - Ks",
        }

    return {
        "factor": 0.80,
        "case": "parallel_cables_symmetry_not_respected",
        "source": "NF C 15-105 §B.5.2 - Ks",
    }


def schneider_non_buried_k_final(
    installation_method,
    cable_family="multicore",
    grouped_circuits=1,
    layers=1,
    ambient_temperature_c=30,
    insulation_type="xlpe",
    third_harmonic_percent=0,
    cables_per_phase=1,
    symmetry_respected=True,
):
    base = schneider_non_buried_k1_k2_k3_partial(
        installation_method=installation_method,
        cable_family=cable_family,
        grouped_circuits=grouped_circuits,
        layers=layers,
        ambient_temperature_c=ambient_temperature_c,
        insulation_type=insulation_type,
    )

    kn = kn_from_neutral_harmonics(third_harmonic_percent)
    ks = ks_from_parallel_symmetry(cables_per_phase, symmetry_respected)

    k_final = round(base["K_partial_K1_K2_K3"] * kn["factor"] * ks["factor"], 3)

    return {
        **base,
        "Kn": kn["factor"],
        "Kn_case": kn["case"],
        "neutral_loaded": kn["neutral_loaded"],
        "neutral_section_rule": kn["neutral_section_rule"],
        "neutral_oversizing_multiplier": kn.get("neutral_oversizing_multiplier"),
        "Ks": ks["factor"],
        "Ks_case": ks["case"],
        "K_final": k_final,
        "formula": "K = K1 x K2 x K3 x Kn x Ks",
        "status": "FINAL_NON_BURIED_K",
        "source": "Schneider / NF C 15-100 / NF C 15-105",
    }


# =========================================================
# SCHNEIDER / NF C 15-100 - K4 BURIED INSTALLATION FACTOR
# Lettre de selection D - cables enterres
# K enterre final = K4 x K5 x K6 x K7 x Kn x Ks
# =========================================================

K4_BURIED_EXACT = {
    "in_conduits": {
        "touching": {1: 1.00, 2: 0.87, 3: 0.77, 4: 0.72, 5: 0.68, 6: 0.65},
        "0.25m":   {1: 1.00, 2: 0.93, 3: 0.87, 4: 0.84, 5: 0.81, 6: 0.79},
        "0.5m":    {1: 1.00, 2: 0.95, 3: 0.91, 4: 0.89, 5: 0.87, 6: 0.86},
        "1m":      {1: 1.00, 2: 0.97, 3: 0.95, 4: 0.94, 5: 0.93, 6: 0.93},
    },
    "direct_buried": {
        "touching":  {1: 1.00, 2: 0.76, 3: 0.64, 4: 0.57, 5: 0.52, 6: 0.49},
        "1_diameter":{1: 1.00, 2: 0.79, 3: 0.67, 4: 0.61, 5: 0.56, 6: 0.53},
        "0.25m":     {1: 1.00, 2: 0.84, 3: 0.74, 4: 0.69, 5: 0.65, 6: 0.60},
        "0.5m":      {1: 1.00, 2: 0.88, 3: 0.79, 4: 0.75, 5: 0.71, 6: 0.69},
        "1m":        {1: 1.00, 2: 0.92, 3: 0.85, 4: 0.82, 5: 0.80, 6: 0.78},
    },
}

BURIED_INSTALLATION_METHOD_TO_K4_CASE = {
    "buried": "direct_buried",
    "underground": "direct_buried",
    "direct_buried": "direct_buried",
    "in_ground": "direct_buried",
    "soil": "direct_buried",

    "buried_conduit": "in_conduits",
    "underground_conduit": "in_conduits",
    "duct_bank": "in_conduits",
    "duct": "in_conduits",
    "conduit_buried": "in_conduits",
    "fourreau": "in_conduits",
}

BURIED_SPACING_TO_K4_KEY = {
    "touching": "touching",
    "jointif": "touching",
    "0": "touching",
    "0m": "touching",

    "1_diameter": "1_diameter",
    "one_diameter": "1_diameter",
    "1diameter": "1_diameter",

    "0.25": "0.25m",
    "0.25m": "0.25m",
    "25cm": "0.25m",

    "0.5": "0.5m",
    "0.5m": "0.5m",
    "50cm": "0.5m",

    "1": "1m",
    "1m": "1m",
    "100cm": "1m",
}


def nearest_k4_circuit_count(circuits):
    n = int(circuits or 1)
    if n < 1:
        n = 1
    if n > 6:
        n = 6
    return n


def normalize_buried_spacing(spacing, installation_case):
    s = normalize(spacing)

    if not s:
        return "touching"

    key = BURIED_SPACING_TO_K4_KEY.get(s, s)

    if installation_case == "in_conduits" and key == "1_diameter":
        return "touching"

    if key not in K4_BURIED_EXACT[installation_case]:
        return "touching"

    return key


def k4_from_buried_installation(
    installation_method="direct_buried",
    buried_spacing="touching",
    buried_circuits=1,
):
    method = str(installation_method or "direct_buried").lower().strip()
    spacing = str(buried_spacing or "touching").lower().strip()
    requested = int(buried_circuits or 1)

    conduit_aliases = {
        "in_conduits", "in_conduit", "conduit", "conduits",
        "duct", "ducts", "fourreau", "fourreaux",
        "buried_conduit", "buried_duct", "in_duct"
    }

    direct_aliases = {
        "direct_buried", "buried_direct", "direct", "buried",
        "directly_buried", "plein_sol"
    }

    if method in conduit_aliases:
        installation_case = "in_conduits"
    elif method in direct_aliases:
        installation_case = "direct_buried"
    else:
        installation_case = "direct_buried"

    if spacing not in K4_BURIED_EXACT[installation_case]:
        spacing = "touching"

    available = sorted(K4_BURIED_EXACT[installation_case][spacing].keys())
    selected = min(available, key=lambda x: abs(x - requested))

    return {
        "factor": round(
            (0.80 if installation_case == "in_conduits" else 1.00)
            * K4_BURIED_EXACT[installation_case][spacing][selected],
            3
        ),
        "installation_case": installation_case,
        "spacing": spacing,
        "requested_circuits": requested,
        "selected_circuits": selected,
        "formula_status": "PARTIAL_K4_ONLY",
        "final_formula": "K = K4 x K5 x K6 x K7 x Kn x Ks",
        "source": "Schneider / NF C 15-100 - lettre D - facteur K4",
    }




# =========================================================
# SCHNEIDER / NF C 15-100 - K5
# Influence mutuelle des circuits enterrés
# Exemple Schneider : 2 circuits -> K5 = 0.71
# =========================================================

K5_BURIED_GROUPING = {
    1: 1.00,
    2: 0.71,
    3: 0.58,
    4: 0.50,
    5: 0.45,
    6: 0.41,
}

K5_MULTILAYER_FACTOR = {
    1: 1.00,
    2: 0.80,
    3: 0.73,
    4: 0.70,
    5: 0.70,
    6: 0.68,
    7: 0.68,
    8: 0.66,
}

def nearest_k5_circuit_count(requested, available=None):
    requested = int(requested or 1)

    if available is None:
        available = sorted(K5_BURIED_GROUPING.keys())
    else:
        available = sorted(available)

    return min(available, key=lambda x: abs(x - requested))


def k5_from_buried_grouping(
    buried_circuits=1,
    layers=1,
):
    selected = nearest_k5_circuit_count(
        buried_circuits
    )

    base_k5 = K5_BURIED_GROUPING[selected]

    layer_count = int(layers or 1)

    if layer_count >= 9:
        layer_factor = 0.66
    else:
        layer_factor = K5_MULTILAYER_FACTOR.get(
            layer_count,
            1.00,
        )

    final_k5 = round(
        base_k5 * layer_factor,
        3,
    )

    return {
        "factor": final_k5,
        "base_K5": base_k5,
        "layer_factor": layer_factor,
        "requested_circuits": int(buried_circuits or 1),
        "selected_circuits": selected,
        "layers": layer_count,
        "formula_status": "PARTIAL_K5_ONLY",
        "source": "Schneider / NF C 15-100 - facteur K5",
    }


# =========================================================
# SCHNEIDER / NF C 15-100 - K6
# Influence de la nature du sol
# =========================================================

K6_SOIL_NATURE = {
    "very_wet": 1.21,
    "wet": 1.13,
    "normal": 1.05,
    "dry": 1.00,
    "very_dry": 0.86,
}

SOIL_NATURE_MAPPING = {
    "very_wet": "very_wet",
    "tres_humide": "very_wet",
    "very_humid": "very_wet",

    "wet": "wet",
    "humide": "wet",

    "normal": "normal",

    "dry": "dry",
    "sec": "dry",

    "very_dry": "very_dry",
    "tres_sec": "very_dry",
}

def k6_from_soil_nature(soil_nature="normal"):
    soil = str(soil_nature or "normal").lower().strip()

    aliases = {
        "dry": "dry",
        "sec": "dry",

        "normal": "normal",
        "standard": "normal",

        "wet": "wet",
        "humid": "wet",
        "moist": "wet",
        "humide": "wet",
        "sol_humide": "wet",
    }

    selected = aliases.get(soil, "normal")

    table = {
        "dry": 1.00,
        "normal": 1.05,
        "wet": 1.13,
    }

    return {
        "factor": table[selected],
        "soil_nature": selected,
        "requested_soil_nature": soil,
        "source": "Schneider / NF C 15-100 - facteur K6 nature du sol",
    }



K7_INSULATION_MAPPING = {
    "pvc": "pvc",
    "polyvinyl": "pvc",
    "xlpe": "pr_epr",
    "pr": "pr_epr",
    "epr": "pr_epr",
    "hepr": "pr_epr",
}


def nearest_k7_temperature(requested_temperature_c):
    requested = float(requested_temperature_c or 20)

    # Tables K7 Schneider : choix de la température disponible la plus proche
    available = [10, 15, 20, 25, 30, 35, 40, 45, 50]
    return min(available, key=lambda x: abs(x - requested))


def k7_from_soil_temperature(soil_temperature_c=20, insulation_type="xlpe"):
    family = K7_INSULATION_MAPPING.get(
        normalize(insulation_type),
        "pr_epr"
    )

    selected_temp = nearest_k7_temperature(soil_temperature_c)
    factor = K7_SOIL_TEMPERATURE[family][selected_temp]

    return {
        "factor": factor,
        "insulation_family": family,
        "requested_temperature_c": float(soil_temperature_c or 20),
        "selected_temperature_c": selected_temp,
        "formula_status": "PARTIAL_K7_ONLY",
        "source": "Schneider / NF C 15-100 - facteur K7",
    }


# =========================================================
# SCHNEIDER / NF C 15-100 - FINAL BURIED K FACTOR
# K = K4 x K5 x K6 x K7 x Kn x Ks
# =========================================================

def schneider_buried_k_final(
    installation_method="direct_buried",
    buried_spacing="touching",
    buried_circuits=1,
    buried_layers=1,
    soil_nature="normal",
    soil_temperature_c=20,
    insulation_type="xlpe",
    third_harmonic_percent=0,
    cables_per_phase=1,
    symmetry_respected=True,
):
    k4 = k4_from_buried_installation(
        installation_method=installation_method,
        buried_spacing=buried_spacing,
        buried_circuits=buried_circuits,
    )

    k5 = k5_from_buried_grouping(
        buried_circuits=buried_circuits,
        layers=buried_layers,
    )

    k6 = k6_from_soil_nature(
        soil_nature=soil_nature,
    )

    k7 = k7_from_soil_temperature(
        soil_temperature_c=soil_temperature_c,
        insulation_type=insulation_type,
    )

    kn = kn_from_neutral_harmonics(
        third_harmonic_percent=third_harmonic_percent,
    )

    ks = ks_from_parallel_symmetry(
        cables_per_phase=cables_per_phase,
        symmetry_respected=symmetry_respected,
    )

    k_final = round(
        k4["factor"]
        * k5["factor"]
        * k6["factor"]
        * k7["factor"]
        * kn["factor"]
        * ks["factor"],
        3,
    )

    return {
        "selection_letter": "D",
        "K4": k4["factor"],
        "K4_case": k4["installation_case"],
        "K4_spacing": k4["spacing"],
        "K5": k5["factor"],
        "K5_base": k5["base_K5"],
        "K5_layer_factor": k5["layer_factor"],
        "K6": k6["factor"],
        "K6_soil_nature": k6["soil_nature"],
        "K7": k7["factor"],
        "K7_insulation_family": k7["insulation_family"],
        "K7_selected_temperature_c": k7["selected_temperature_c"],
        "Kn": kn["factor"],
        "Kn_case": kn["case"],
        "neutral_loaded": kn["neutral_loaded"],
        "neutral_section_rule": kn["neutral_section_rule"],
        "neutral_oversizing_multiplier": kn.get("neutral_oversizing_multiplier"),
        "Ks": ks["factor"],
        "Ks_case": ks["case"],
        "K_final": k_final,
        "formula": "K = K4 x K5 x K6 x K7 x Kn x Ks",
        "status": "FINAL_BURIED_K",
        "source": "Schneider / NF C 15-100 - buried cables letter D",
    }


# =========================================================
# SCHNEIDER A39 - NON-BURIED MINIMUM SECTION TABLES
# Source: Schneider Guide BT/HTA 2009 - page A39
# Method: Iz_equivalent = Iz / K, then first ampacity >= Iz_equivalent
# =========================================================

SCHNEIDER_A39_COLUMNS = [
    "B_PVC3", "B_PVC2",
    "C_PVC3", "C_PVC2",
    "E_PVC3", "E_PR3", "E_PR2",
    "F_PR3", "F_PR2",
]

SCHNEIDER_A39_CU_ROWS = {
    1.5:  [15.5, 17.5, 18.5, 19.5, 22, 23, 24, 26, None],
    2.5:  [21, 24, 25, 27, 30, 31, 33, 36, None],
    4:    [28, 32, 34, 36, 40, 42, 45, 49, None],
    6:    [36, 41, 43, 48, 51, 54, 58, 63, None],
    10:   [50, 57, 60, 63, 70, 75, 80, 86, None],
    16:   [68, 76, 80, 85, 94, 100, 107, 115, None],
    25:   [89, 96, 101, 112, 119, 127, 138, 149, 161],
    35:   [110, 119, 126, 138, 147, 158, 169, 185, 200],
    50:   [134, 144, 153, 168, 179, 192, 207, 225, 242],
    70:   [171, 184, 196, 213, 229, 246, 268, 289, 310],
    95:   [207, 223, 238, 258, 278, 298, 328, 352, 377],
    120:  [239, 259, 276, 299, 322, 346, 382, 410, 437],
    150:  [None, None, 299, 319, 344, 371, 395, 441, 504],
    185:  [None, None, 341, 364, 392, 424, 450, 506, 575],
    240:  [None, None, 403, 430, 461, 500, 538, 599, 679],
    300:  [None, None, 464, 497, 530, 576, 621, 693, 783],
    400:  [None, None, None, None, None, 656, 754, 825, 940],
    500:  [None, None, None, None, None, 749, 868, 946, 1083],
    630:  [None, None, None, None, None, 855, 1005, 1088, 1254],
}

SCHNEIDER_A39_AL_ROWS = {
    2.5:  [16.5, 18.5, 19.5, 21, 23, 25, 26, 28, None],
    4:    [22, 25, 26, 28, 31, 33, 35, 38, None],
    6:    [28, 32, 33, 36, 39, 43, 45, 49, None],
    10:   [39, 44, 46, 49, 54, 58, 62, 67, None],
    16:   [53, 59, 61, 66, 73, 77, 84, 91, None],
    25:   [70, 73, 78, 83, 90, 97, 101, 108, 121],
    35:   [86, 90, 96, 103, 112, 120, 126, 135, 150],
    50:   [104, 110, 117, 125, 136, 146, 154, 164, 184],
    70:   [133, 140, 150, 160, 174, 187, 198, 211, 237],
    95:   [161, 170, 183, 195, 211, 227, 241, 257, 289],
    120:  [186, 197, 212, 226, 245, 263, 280, 300, 337],
    150:  [None, None, 227, 245, 261, 283, 304, 324, 389],
    185:  [None, None, 259, 280, 298, 323, 347, 371, 447],
    240:  [None, None, 305, 330, 352, 382, 409, 439, 530],
    300:  [None, None, 351, 381, 406, 440, 471, 508, 613],
    400:  [None, None, None, None, None, 526, 600, 663, 740],
    500:  [None, None, None, None, None, 610, 694, 770, 856],
    630:  [None, None, None, None, None, 711, 808, 899, 996],
}


def _strict_material(material):
    value = normalize(material)

    if value in {"cu", "cuivre", "copper"}:
        return "copper"

    if value in {
        "al",
        "alu",
        "aluminum",
        "aluminium",
    }:
        return "aluminum"

    raise ValueError(
        "UNSUPPORTED_CONDUCTOR_MATERIAL: "
        f"{material!r}. "
        "Supported values: copper, cuivre, cu, "
        "aluminium, aluminum, al, alu."
    )


def _strict_insulation(insulation):
    value = normalize(insulation)

    if value in {
        "xlpe",
        "pr",
        "epr",
        "hepr",
    }:
        return "xlpe"

    if value in {
        "pvc",
        "lszh",
    }:
        return "pvc"

    raise ValueError(
        "UNSUPPORTED_INSULATION_TYPE: "
        f"{insulation!r}. "
        "Supported values: xlpe, pr, epr, hepr, "
        "pvc, lszh."
    )


def _strict_loaded_conductors(
    loaded_conductors,
):
    try:
        value = int(loaded_conductors)
    except (
        TypeError,
        ValueError,
    ) as exc:
        raise ValueError(
            "INVALID_LOADED_CONDUCTORS: "
            f"{loaded_conductors!r}"
        ) from exc

    if value not in {2, 3}:
        raise ValueError(
            "UNSUPPORTED_LOADED_CONDUCTORS: "
            f"{value}. Schneider tables support "
            "only 2 or 3 loaded conductors."
        )

    return value


def _strict_selection_letter(letter):
    value = normalize(letter).upper()

    if value not in {
        "B",
        "C",
        "E",
        "F",
    }:
        raise ValueError(
            "UNSUPPORTED_SELECTION_LETTER: "
            f"{letter!r}. "
            "Supported non-buried letters: B, C, E, F."
        )

    return value


def _strict_is_buried(value):
    if isinstance(value, bool):
        return value

    if isinstance(value, int) and value in {0, 1}:
        return bool(value)

    normalized = normalize(value)

    if normalized in {
        "true",
        "yes",
        "1",
        "buried",
        "underground",
    }:
        return True

    if normalized in {
        "false",
        "no",
        "0",
        "non_buried",
        "non-buried",
        "air",
    }:
        return False

    raise ValueError(
        "INVALID_IS_BURIED_VALUE: "
        f"{value!r}"
    )

def _a39_column(
    letter,
    insulation_type,
    loaded_conductors,
):
    letter_value = _strict_selection_letter(
        letter
    )

    insulation_value = _strict_insulation(
        insulation_type
    )

    loaded = _strict_loaded_conductors(
        loaded_conductors
    )

    insulation_code = (
        "PR"
        if insulation_value == "xlpe"
        else "PVC"
    )

    column = (
        f"{letter_value}_"
        f"{insulation_code}{loaded}"
    )

    if column not in SCHNEIDER_A39_COLUMNS:
        raise ValueError(
            "UNSUPPORTED_SCHNEIDER_A39_COLUMN: "
            f"{column}. "
            "No verified Schneider A39 column is "
            "available for this exact combination."
        )

    return column



def select_schneider_a39_section(
    selection_letter,
    conductor_material,
    insulation_type,
    loaded_conductors,
    iz_equivalent_a,
):
    material = _strict_material(
        conductor_material
    )

    table_rows = (
        SCHNEIDER_A39_AL_ROWS
        if material == "aluminum"
        else SCHNEIDER_A39_CU_ROWS
    )

    column = _a39_column(
        selection_letter,
        insulation_type,
        loaded_conductors,
    )

    column_index = SCHNEIDER_A39_COLUMNS.index(column)
    iz_required = float(iz_equivalent_a)

    for section, row in table_rows.items():
        ampacity = row[column_index]

        if ampacity is None:
            continue

        if ampacity >= iz_required:
            return {
                "method": "SCHNEIDER_A39_NON_BURIED",
                "selection_letter": str(selection_letter).upper(),
                "column": column,
                "conductor_material": "aluminium" if table_rows is SCHNEIDER_A39_AL_ROWS else "copper",
                "insulation_type": insulation_type,
                "loaded_conductors": int(loaded_conductors or 3),
                "iz_equivalent_a": round(iz_required, 3),
                "section_mm2": section,
                "ampacity_a": ampacity,
                "source": "Schneider Guide BT/HTA 2009 - A39",
            }

    return {
        "method": "SCHNEIDER_A39_NON_BURIED",
        "selection_letter": str(selection_letter).upper(),
        "column": column,
        "status": "NO_SECTION_FOUND",
        "iz_equivalent_a": round(iz_required, 3),
        "source": "Schneider Guide BT/HTA 2009 - A39",
    }


# =========================================================
# SCHNEIDER A41 - BURIED MINIMUM SECTION TABLES
# Source: Schneider Guide BT/HTA 2009 - page A41
# Letter D - buried cables
# =========================================================

SCHNEIDER_A41_COLUMNS = ["PVC3", "PVC2", "PR3", "PR2"]

SCHNEIDER_A41_CU_ROWS = {
    1.5:  [26, 32, 31, 37],
    2.5:  [34, 42, 41, 48],
    4:    [44, 54, 53, 63],
    6:    [56, 67, 66, 80],
    10:   [74, 90, 87, 104],
    16:   [96, 116, 113, 136],
    25:   [123, 148, 144, 173],
    35:   [147, 178, 174, 208],
    50:   [174, 211, 206, 247],
    70:   [216, 261, 254, 304],
    95:   [256, 308, 301, 360],
    120:  [290, 351, 343, 410],
    150:  [328, 397, 387, 463],
    185:  [367, 445, 434, 518],
    240:  [424, 514, 501, 598],
    300:  [480, 581, 565, 677],
}

SCHNEIDER_A41_AL_ROWS = {
    10:   [57, 68, 67, 80],
    16:   [74, 88, 87, 104],
    25:   [94, 114, 111, 133],
    35:   [114, 137, 134, 160],
    50:   [134, 161, 160, 188],
    70:   [167, 200, 197, 233],
    95:   [197, 237, 234, 275],
    120:  [224, 270, 266, 314],
    150:  [254, 304, 300, 359],
    185:  [285, 343, 337, 398],
    240:  [328, 396, 388, 458],
    300:  [371, 447, 440, 520],
}


def _a41_column(
    insulation_type,
    loaded_conductors,
):
    insulation_value = _strict_insulation(
        insulation_type
    )

    loaded = _strict_loaded_conductors(
        loaded_conductors
    )

    insulation_code = (
        "PR"
        if insulation_value == "xlpe"
        else "PVC"
    )

    column = (
        f"{insulation_code}{loaded}"
    )

    if column not in SCHNEIDER_A41_COLUMNS:
        raise ValueError(
            "UNSUPPORTED_SCHNEIDER_A41_COLUMN: "
            f"{column}."
        )

    return column



def select_schneider_a41_section(
    conductor_material,
    insulation_type,
    loaded_conductors,
    iz_equivalent_a,
):
    material = _strict_material(
        conductor_material
    )

    table_rows = (
        SCHNEIDER_A41_AL_ROWS
        if material == "aluminum"
        else SCHNEIDER_A41_CU_ROWS
    )

    column = _a41_column(
        insulation_type=insulation_type,
        loaded_conductors=loaded_conductors,
    )

    column_index = SCHNEIDER_A41_COLUMNS.index(column)
    iz_required = float(iz_equivalent_a)

    for section, row in table_rows.items():
        ampacity = row[column_index]

        if ampacity >= iz_required:
            return {
                "method": "SCHNEIDER_A41_BURIED",
                "selection_letter": "D",
                "column": column,
                "conductor_material": "aluminium" if table_rows is SCHNEIDER_A41_AL_ROWS else "copper",
                "insulation_type": insulation_type,
                "loaded_conductors": int(loaded_conductors or 3),
                "iz_equivalent_a": round(iz_required, 3),
                "section_mm2": section,
                "ampacity_a": ampacity,
                "source": "Schneider Guide BT/HTA 2009 - A41",
            }

    return {
        "method": "SCHNEIDER_A41_BURIED",
        "selection_letter": "D",
        "column": column,
        "status": "NO_SECTION_FOUND",
        "iz_equivalent_a": round(iz_required, 3),
        "source": "Schneider Guide BT/HTA 2009 - A41",
    }


# =========================================================
# SCHNEIDER SECTION ROUTER - A39 / A41
# A39: non-buried B/C/E/F
# A41: buried D
# =========================================================

def ampacity_buried(
    material,
    insulation,
    loaded_conductors=3,
):
    """
    Return an exact Schneider A41 buried table.

    Unsupported materials, insulation families or
    conductor counts are rejected explicitly.
    """
    material_key = _strict_material(
        material
    )

    insulation_key = _strict_insulation(
        insulation
    )

    loaded = _strict_loaded_conductors(
        loaded_conductors
    )

    rows = (
        SCHNEIDER_A41_AL_ROWS
        if material_key == "aluminum"
        else SCHNEIDER_A41_CU_ROWS
    )

    column = _a41_column(
        insulation_type=insulation_key,
        loaded_conductors=loaded,
    )

    index = SCHNEIDER_A41_COLUMNS.index(
        column
    )

    table = {
        float(section): float(values[index])
        for section, values in rows.items()
        if values[index] is not None
    }

    if not table:
        raise ValueError(
            "EMPTY_SCHNEIDER_A41_TABLE: "
            f"material={material_key}, "
            f"insulation={insulation_key}, "
            f"loaded_conductors={loaded}"
        )

    return dict(sorted(table.items()))



def schneider_ampacity_table(
    is_buried,
    selection_letter,
    conductor_material,
    insulation_type,
    loaded_conductors=3,
):
    """
    Return the exact Schneider ampacity table.

    This function is fail-closed. It never changes
    material, insulation, installation letter or
    conductor count silently.
    """
    buried = _strict_is_buried(
        is_buried
    )

    if buried:
        provided_letter = normalize(
            selection_letter
        ).upper()

        if provided_letter not in {
            "",
            "D",
        }:
            raise ValueError(
                "BURIED_INSTALLATION_REQUIRES_"
                "SELECTION_LETTER_D: "
                f"{selection_letter!r}"
            )

        return ampacity_buried(
            material=conductor_material,
            insulation=insulation_type,
            loaded_conductors=loaded_conductors,
        )

    return ampacity_non_buried(
        letter=selection_letter,
        material=conductor_material,
        insulation=insulation_type,
        loaded_conductors=loaded_conductors,
    )



def select_schneider_section(
    is_buried,
    selection_letter,
    conductor_material,
    insulation_type,
    loaded_conductors,
    iz_equivalent_a,
):
    """
    Official Schneider section selector.
    Uses A39 for non-buried and A41 for buried circuits.
    """
    if bool(is_buried):
        return select_schneider_a41_section(
            conductor_material=conductor_material,
            insulation_type=insulation_type,
            loaded_conductors=loaded_conductors,
            iz_equivalent_a=iz_equivalent_a,
        )

    return select_schneider_a39_section(
        selection_letter=selection_letter,
        conductor_material=conductor_material,
        insulation_type=insulation_type,
        loaded_conductors=loaded_conductors,
        iz_equivalent_a=iz_equivalent_a,
    )
