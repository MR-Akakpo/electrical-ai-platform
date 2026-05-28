from app.engineering.voltage_drop.nfc_voltage_drop_engine import (
    get_allowed_voltage_drop,
    calculate_voltage_drop_from_a44,
    a45_total_voltage_drop,
    calculate_motor_start_voltage_drop,
)

assert get_allowed_voltage_drop("public_lv_supply", "lighting")["allowed_voltage_drop_percent"] == 3.0
assert get_allowed_voltage_drop("public_lv_supply", "other")["allowed_voltage_drop_percent"] == 5.0
assert get_allowed_voltage_drop("private_mv_lv_transformer", "lighting")["allowed_voltage_drop_percent"] == 6.0
assert get_allowed_voltage_drop("private_mv_lv_transformer", "other")["allowed_voltage_drop_percent"] == 8.0

vd = calculate_voltage_drop_from_a44(
    current_a=16,
    section_mm2=4,
    material="copper",
    cos_phi=0.85,
    length_m=80,
    network_type="three_phase_400v",
    upstream_voltage_drop_percent=1.4,
    supply_type="private_mv_lv_transformer",
    load_category="other",
)
print(vd)
assert vd["method"] == "SCHNEIDER_A44_OFFICIAL_TABLE"
assert abs(vd["voltage_drop_percent"] - 2.56) < 0.001
assert abs(vd["total_voltage_drop_percent"] - 3.96) < 0.001
assert vd["validation"]["compliant"] is True

assert a45_total_voltage_drop(1.4, 2.6)["total_voltage_drop_percent"] == 4.0

start = calculate_motor_start_voltage_drop(
    upstream_permanent_voltage_drop_percent=2.2,
    cable_permanent_voltage_drop_percent=0.0,
    source_current_a=1155,
    motor_nominal_current_a=35,
    id_in_ratio=5,
)
print(start)
assert start["selected_source_over_id"] == 6
assert start["selected_id_in"] == 5
assert start["k2"] == 1.67
assert abs(start["upstream_start_voltage_drop_percent"] - 3.674) < 0.01

print("A42-A46 COMPLETE OFFICIAL ENGINE VALIDATION PASSED")

