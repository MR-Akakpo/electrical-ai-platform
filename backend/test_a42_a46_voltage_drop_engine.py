from app.engineering.voltage_drop.nfc_voltage_drop_engine import *

assert get_allowed_voltage_drop("public_lv_supply", "lighting")["allowed_voltage_drop_percent"] == 3.0
assert get_allowed_voltage_drop("public_lv_supply", "other")["allowed_voltage_drop_percent"] == 5.0
assert get_allowed_voltage_drop("private_mv_lv_transformer", "lighting")["allowed_voltage_drop_percent"] == 6.0
assert get_allowed_voltage_drop("private_mv_lv_transformer", "other")["allowed_voltage_drop_percent"] == 8.0

vd = calculate_permanent_voltage_drop(
    current_a=16,
    length_m=80,
    section_mm2=4,
    conductor_material="copper",
    power_factor=0.85,
    system_type="three_phase",
    voltage_v=400,
    upstream_voltage_drop_percent=1.4,
)
print(vd)
assert abs(vd["cable_voltage_drop_percent"] - 2.6) < 0.2
assert abs(vd["total_voltage_drop_percent"] - 4.0) < 0.25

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
assert abs(start["upstream_start_voltage_drop_percent"] - 3.68) < 0.05

table_085_cu = generate_a44_table(0.85, "copper")
assert abs(table_085_cu[16][4] - 3.2) < 0.15

print("A42-A46 COMPLETE ENGINE VALIDATION PASSED")
