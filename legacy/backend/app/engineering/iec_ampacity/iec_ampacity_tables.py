# =========================================================
# IEC AMPACITY ADAPTER V2
# Source: Schneider / NF C 15-100 reference layer
# Purpose:
#   Keep legacy get_ampacity_table() API stable while using
#   verified Schneider/NF cable ampacity tables.
# =========================================================

from app.engineering.standards.schneider_nfc.cable_reference_tables import (
    ampacity_non_buried,
    ampacity_buried,
)


INSTALLATION_METHOD_MAPPING = {
    # Legacy IEC-like methods
    "method_b": "B",
    "method_c": "C",
    "method_d": "D",
    "b": "B",
    "c": "C",
    "d": "D",

    # Non-buried / enclosed
    "conduit": "B",
    "trunking": "B",
    "embedded_conduit": "B",
    "false_ceiling": "B",
    "building_void": "B",
    "moulding": "B",

    # Wall / clipped / non-perforated
    "wall": "C",
    "ceiling": "C",
    "clipped_direct": "C",
    "non_perforated_tray": "C",
    "cable_tray": "C",

    # Perforated tray / ladder / free air multicore
    "free_air": "E",
    "perforated_tray": "E",
    "ladder": "E",
    "brackets": "E",
    "suspended": "E",

    # Single-core variants
    "free_air_single_core": "F",
    "perforated_tray_single_core": "F",
    "ladder_single_core": "F",
    "brackets_single_core": "F",

    # Buried
    "buried": "D",
    "underground": "D",
    "direct_buried": "D",
    "buried_duct": "D",
}


def normalize(value):
    return str(value or "").strip().lower()


def normalize_material(material):
    value = normalize(material)

    if value in {
        "cu",
        "cuivre",
        "copper",
    }:
        return "copper"

    if value in {
        "al",
        "alu",
        "aluminum",
        "aluminium",
    }:
        return "aluminium"

    raise ValueError(
        "UNSUPPORTED_CONDUCTOR_MATERIAL: "
        f"{material!r}"
    )



def normalize_insulation(insulation):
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
        f"{insulation!r}"
    )



def infer_loaded_conductors(
    cable_family="multicore",
):
    family = normalize(cable_family)

    if family in {
        "multicore",
        "multi_core",
        "multi-core",
        "three_loaded",
        "3_loaded",
        "3_conductors",
    }:
        return 3

    if (
        "single" in family
        or "1c" in family
    ):
        return 3

    if family in {
        "two_loaded",
        "2_loaded",
        "2_conductors",
        "two_conductors",
        "2c",
    }:
        return 2

    raise ValueError(
        "UNSUPPORTED_CABLE_FAMILY: "
        f"{cable_family!r}"
    )



def resolve_selection_letter(
    installation_method,
    cable_family="multicore",
):
    method = normalize(
        installation_method
    )

    family = normalize(
        cable_family
    )

    if (
        (
            "single" in family
            or "1c" in family
        )
        and method in {
            "free_air",
            "perforated_tray",
            "ladder",
            "brackets",
            "suspended",
        }
    ):
        return "F"

    if method not in INSTALLATION_METHOD_MAPPING:
        raise ValueError(
            "UNSUPPORTED_INSTALLATION_METHOD: "
            f"{installation_method!r}"
        )

    return INSTALLATION_METHOD_MAPPING[
        method
    ]



def get_ampacity_table(
    conductor_material="copper",
    insulation_type="xlpe",
    cable_family="multicore",
    installation_method="method_c",
):
    """
    Strict legacy-compatible ampacity provider.

    No fallback is permitted. Invalid or unsupported
    combinations raise ValueError.
    """
    material = normalize_material(
        conductor_material
    )

    insulation = normalize_insulation(
        insulation_type
    )

    loaded_conductors = infer_loaded_conductors(
        cable_family
    )

    letter = resolve_selection_letter(
        installation_method,
        cable_family,
    )

    if letter == "D":
        return ampacity_buried(
            material=material,
            insulation=insulation,
            loaded_conductors=loaded_conductors,
        )

    return ampacity_non_buried(
        letter=letter,
        material=material,
        insulation=insulation,
        loaded_conductors=loaded_conductors,
    )
