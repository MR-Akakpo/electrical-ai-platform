from app.engineering.standards.schneider_nfc.cable_reference_tables import (
    select_schneider_a39_section,
)

cu = select_schneider_a39_section(
    selection_letter="E",
    conductor_material="copper",
    insulation_type="xlpe",
    loaded_conductors=3,
    iz_equivalent_a=110.5,
)

al = select_schneider_a39_section(
    selection_letter="E",
    conductor_material="aluminium",
    insulation_type="xlpe",
    loaded_conductors=3,
    iz_equivalent_a=110.5,
)

print(cu)
print(al)

assert cu["section_mm2"] == 25
assert cu["ampacity_a"] == 127

assert al["section_mm2"] == 35
assert al["ampacity_a"] == 120

print("SCHNEIDER A39 VALIDATION PASSED")
