# =========================================================
# PROVISIONAL_ENGINEERING_DEFAULTS
# NOT A CERTIFIED IEC TABLE
# TO BE VALIDATED AGAINST IEC / NF C / MANUFACTURER DATA
# =========================================================
IEC_INSTALLATION_MAPPING = {

    "free_air": "E",
    "perforated_tray": "E",
    "ladder": "E",

    "conduit": "B2",
    "trunking": "B2",

    "buried": "D",
    "underground": "D",
    "direct_buried": "D",

    "a": "A",
    "b": "B",
    "c": "C",
    "d": "D",
}

INSTALLATION_FACTORS = {

    "A": 0.89,
    "B": 0.94,
    "B2": 0.85,
    "C": 1.00,
    "D": 0.90,
    "E": 1.00,
}

def get_installation_factor(method):

    key = IEC_INSTALLATION_MAPPING.get(
        str(method).lower(),
        "D"
    )

    return INSTALLATION_FACTORS[key]

