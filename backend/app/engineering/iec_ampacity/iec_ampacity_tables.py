# =========================================================
# IEC AMPACITY DATABASE V1
# CONTROLLED ENGINEERING DEFAULTS
# =========================================================

IEC_AMPACITY_TABLES = {

    # =====================================================
    # COPPER XLPE - MULTICORE
    # =====================================================

    "copper_xlpe_multicore": {

        # ---------------------------------------------
        # IEC METHOD C
        # Clipped direct / perforated tray / free air
        # ---------------------------------------------

        "method_c": {
            1.5: 19,
            2.5: 26,
            4: 35,
            6: 45,
            10: 63,
            16: 85,
            25: 112,
            35: 138,
            50: 168,
            70: 213,
            95: 258,
            120: 299,
            150: 344,
            185: 392,
            240: 461,
            300: 530,
            400: 634,
            500: 729,
            630: 843,
            800: 950,
            1000: 1080,
        },

        # ---------------------------------------------
        # IEC METHOD B
        # Conduit / trunking
        # ---------------------------------------------

        "method_b": {
            1.5: 17,
            2.5: 23,
            4: 31,
            6: 39,
            10: 54,
            16: 73,
            25: 95,
            35: 117,
            50: 141,
            70: 179,
            95: 216,
            120: 250,
            150: 287,
            185: 328,
            240: 386,
            300: 443,
            400: 530,
            500: 610,
            630: 705,
            800: 795,
            1000: 905,
        },

        # ---------------------------------------------
        # IEC METHOD D
        # Buried
        # ---------------------------------------------

        "method_d": {
            1.5: 24,
            2.5: 33,
            4: 43,
            6: 54,
            10: 74,
            16: 99,
            25: 131,
            35: 162,
            50: 195,
            70: 245,
            95: 294,
            120: 338,
            150: 387,
            185: 441,
            240: 514,
            300: 590,
            400: 699,
            500: 800,
            630: 920,
            800: 1040,
            1000: 1180,
        },
    }
}


INSTALLATION_METHOD_MAPPING = {

    "free_air": "method_c",
    "perforated_tray": "method_c",
    "ladder": "method_c",
    "cable_tray": "method_c",

    "conduit": "method_b",
    "trunking": "method_b",

    "buried": "method_d",
    "underground": "method_d",
    "direct_buried": "method_d",

    "a": "method_b",
    "b": "method_b",
    "c": "method_c",
    "d": "method_d",
}


def normalize(value):
    return str(value or "").strip().lower()


def get_ampacity_table(
    conductor_material="copper",
    insulation_type="xlpe",
    cable_family="multicore",
    installation_method="method_c",
):
    material = normalize(conductor_material)
    insulation = normalize(insulation_type)
    family = normalize(cable_family)

    method = INSTALLATION_METHOD_MAPPING.get(
        normalize(installation_method),
        normalize(installation_method)
    )

    key = f"{material}_{insulation}_{family}"

    if key not in IEC_AMPACITY_TABLES:
        key = "copper_xlpe_multicore"

    tables = IEC_AMPACITY_TABLES[key]

    if method not in tables:
        method = "method_c"

    return tables[method]
