from app.engineering.standards.schneider_nfc.cable_reference_tables import (
    select_schneider_section,
    schneider_ampacity_table,
)

a39 = select_schneider_section(
    is_buried=False,
    selection_letter="E",
    conductor_material="copper",
    insulation_type="xlpe",
    loaded_conductors=3,
    iz_equivalent_a=110.5,
)

a41 = select_schneider_section(
    is_buried=True,
    selection_letter="D",
    conductor_material="copper",
    insulation_type="xlpe",
    loaded_conductors=3,
    iz_equivalent_a=110.5,
)

print(a39)
print(a41)

assert a39["section_mm2"] == 25
assert a39["ampacity_a"] == 127

assert a41["section_mm2"] == 16
assert a41["ampacity_a"] == 113

t39 = schneider_ampacity_table(False, "E", "copper", "xlpe", 3)
t41 = schneider_ampacity_table(True, "D", "copper", "xlpe", 3)

assert t39[25] == 127
assert t41[16] == 113

print("SCHNEIDER SECTION ROUTER VALIDATION PASSED")
