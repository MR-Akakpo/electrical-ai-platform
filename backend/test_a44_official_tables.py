from app.engineering.voltage_drop.nfc_voltage_drop_engine import lookup_a44_voltage_drop

tests = [
    (16, 4, "copper", 0.85, 3.2),
    (100, 70, "copper", 0.85, 1.3),
    (100, 185, "aluminium", 0.85, 0.85),
    (16, 4, "copper", 1.0, 3.7),
    (500, 300, "aluminium", 1.0, 3.3),
]

for current, section, material, cos_phi, expected in tests:
    result = lookup_a44_voltage_drop(current, section, material, cos_phi, 100, "three_phase_400v")
    print(result)
    assert result["method"] == "SCHNEIDER_A44_OFFICIAL_TABLE"
    assert abs(result["base_voltage_drop_percent_100m_400v"] - expected) < 0.001

r80 = lookup_a44_voltage_drop(16, 4, "copper", 0.85, 80, "three_phase_400v")
assert abs(r80["voltage_drop_percent"] - 2.56) < 0.001

rmono = lookup_a44_voltage_drop(16, 4, "copper", 0.85, 100, "single_phase_230v")
assert abs(rmono["voltage_drop_percent"] - 6.4) < 0.001

rtri230 = lookup_a44_voltage_drop(16, 4, "copper", 0.85, 100, "three_phase_230v")
assert abs(rtri230["voltage_drop_percent"] - 5.536) < 0.001

print("SCHNEIDER A44 OFFICIAL TABLE VALIDATION PASSED")

