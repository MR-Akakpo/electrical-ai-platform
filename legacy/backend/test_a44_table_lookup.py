from app.engineering.voltage_drop.nfc_voltage_drop_engine import lookup_a44_voltage_drop

# Exemple officiel A45 :
# 16 A, cuivre 4 mm², cosφ=0.85, 100 m -> tableau ≈ 3.2 %
# 80 m -> ≈ 2.6 %
r1 = lookup_a44_voltage_drop(
    current_a=16,
    section_mm2=4,
    material="copper",
    cos_phi=0.85,
    length_m=100,
    network_type="three_phase_400v",
)
print(r1)
assert abs(r1["base_voltage_drop_percent_100m_400v"] - 3.2) <= 0.2

r2 = lookup_a44_voltage_drop(
    current_a=16,
    section_mm2=4,
    material="copper",
    cos_phi=0.85,
    length_m=80,
    network_type="three_phase_400v",
)
print(r2)
assert abs(r2["voltage_drop_percent"] - 2.6) <= 0.2

# Vérification cosφ = 1
r3 = lookup_a44_voltage_drop(
    current_a=16,
    section_mm2=4,
    material="copper",
    cos_phi=1,
    length_m=100,
    network_type="three_phase_400v",
)
print(r3)
assert abs(r3["base_voltage_drop_percent_100m_400v"] - 3.7) <= 0.3

# Correction réseau monophasé 230 V : x2
r4 = lookup_a44_voltage_drop(
    current_a=16,
    section_mm2=4,
    material="copper",
    cos_phi=0.85,
    length_m=100,
    network_type="single_phase_230v",
)
print(r4)
assert abs(r4["voltage_drop_percent"] - (r1["base_voltage_drop_percent_100m_400v"] * 2)) <= 0.3

print("SCHNEIDER A44 TABLE LOOKUP VALIDATION PASSED")
