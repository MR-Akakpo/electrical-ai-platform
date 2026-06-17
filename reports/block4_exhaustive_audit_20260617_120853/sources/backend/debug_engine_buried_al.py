from app.engineering.standards.schneider_nfc.cable_reference_tables import schneider_ampacity_table
from app.engineering.cable_sizing_premium.cable_sizing_premium_engine import run_premium_cable_sizing
import json

table = schneider_ampacity_table(
    is_buried=True,
    selection_letter="D",
    conductor_material="aluminum",
    insulation_type="xlpe",
    loaded_conductors=3,
)

print("TABLE ALU ENTERRE PR3:")
print(json.dumps(table, indent=2))

out = run_premium_cable_sizing(
    input_mode="current_a",
    current_a=58,
    voltage_v=400,
    current_type="AC",
    system_type="three_phase",
    conductor_material="aluminum",
    insulation_type="xlpe",
    installation_method="in_conduits",
    buried_spacing="0.25m",
    grouped_circuits=2,
    soil_nature="humid",
    soil_temperature_c=25,
    thdi_percent=0,
    cable_length_m=1,
    max_voltage_drop_percent=100,
    fault_current_ka=10,
    future_margin_percent=0,
    parallel_cables=1,
)

print("\nSELECTED:")
print(json.dumps(out.get("selected_cable"), indent=2, ensure_ascii=False))

print("\nOPTIONS:")
for opt in out.get("compliant_options", [])[:10]:
    print(json.dumps({
        "section": opt.get("section_mm2"),
        "solution": opt.get("solution_label"),
        "Iz": opt.get("corrected_ampacity_total_a"),
        "vd": opt.get("voltage_drop_percent"),
        "checks": opt.get("checks"),
        "score": opt.get("field_score"),
    }, indent=2, ensure_ascii=False))
