from pathlib import Path
import shutil
import re

p = Path("app/engineering/standards/schneider_nfc/cable_reference_tables.py")
backup = Path("app/engineering/standards/schneider_nfc/cable_reference_tables.backup_before_buried_mapping_fix.py")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

new_k4 = r'''def k4_from_buried_installation(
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
        "factor": K4_BURIED_EXACT[installation_case][spacing][selected],
        "installation_case": installation_case,
        "spacing": spacing,
        "requested_circuits": requested,
        "selected_circuits": selected,
        "formula_status": "PARTIAL_K4_ONLY",
        "final_formula": "K = K4 x K5 x K6 x K7 x Kn x Ks",
        "source": "Schneider / NF C 15-100 - lettre D - facteur K4",
    }


'''

s = re.sub(
    r'def k4_from_buried_installation\([\s\S]*?\n\n(?=def k5_from_buried_grouping)',
    new_k4,
    s,
    count=1
)

new_k6 = r'''def k6_from_soil_nature(soil_nature="normal"):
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


'''

s = re.sub(
    r'def k6_from_soil_nature\([\s\S]*?\n\n(?=def k7_from_soil_temperature)',
    new_k6,
    s,
    count=1
)

p.write_text(s, encoding="utf-8")

print("SCHNEIDER_BURIED_MAPPING_FIXED_OK")
print("Backup:", backup)
