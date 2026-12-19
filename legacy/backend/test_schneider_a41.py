from app.engineering.standards.schneider_nfc.cable_reference_tables import (
    select_schneider_a41_section,
)

cu = select_schneider_a41_section(
    conductor_material="copper",
    insulation_type="xlpe",
    loaded_conductors=3,
    iz_equivalent_a=110.5,
)

al = select_schneider_a41_section(
    conductor_material="aluminium",
    insulation_type="xlpe",
    loaded_conductors=3,
    iz_equivalent_a=110.5,
)

print(cu)
print(al)

assert cu["section_mm2"] == 16
assert cu["ampacity_a"] == 113

assert al["section_mm2"] == 25
assert al["ampacity_a"] == 111

print("SCHNEIDER A41 VALIDATION PASSED")
