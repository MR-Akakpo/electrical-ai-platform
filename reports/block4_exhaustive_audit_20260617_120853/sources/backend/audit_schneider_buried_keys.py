from app.engineering.standards.schneider_nfc.cable_reference_tables import (
    k4_from_buried_installation,
    k6_from_soil_nature
)
import json

methods = ["in_conduits", "conduit", "duct", "direct_buried"]
spacings = ["touching", "0.25m", "0.5m", "1m"]
soils = ["normal", "humid", "wet", "moist", "dry"]

report = {"K4": [], "K6": []}

for m in methods:
    for sp in spacings:
        try:
            r = k4_from_buried_installation(
                installation_method=m,
                buried_spacing=sp,
                buried_circuits=2
            )
            report["K4"].append({
                "method": m,
                "spacing": sp,
                "factor": r.get("factor"),
                "case": r.get("installation_case")
            })
        except Exception as e:
            report["K4"].append({"method": m, "spacing": sp, "error": str(e)})

for soil in soils:
    try:
        r = k6_from_soil_nature(soil_nature=soil)
        report["K6"].append({
            "soil": soil,
            "factor": r.get("factor"),
            "case": r.get("soil_nature")
        })
    except Exception as e:
        report["K6"].append({"soil": soil, "error": str(e)})

print(json.dumps(report, indent=2, ensure_ascii=False))
