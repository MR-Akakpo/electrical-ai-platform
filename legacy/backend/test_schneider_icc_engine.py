from app.engineering.short_circuit.schneider_icc_engine import (
    upstream_network_impedance,
    transformer_impedance,
    cable_impedance,
    busbar_impedance,
    calculate_icc_max,
    schneider_a48_example,
    estimate_icc_aval_a50,
    validate_breaking_capacity,
)

r = upstream_network_impedance(500000, 400, 1.05)
print(r)
assert abs(r["R_mohm"] - 0.035) < 0.005
assert abs(r["X_mohm"] - 0.351) < 0.02

t = transformer_impedance(630, 420, 4, 7800)
print(t)
assert abs(t["R_mohm"] - 3.5) < 0.15
assert abs(t["X_mohm"] - 10.6) < 0.3

c = cable_impedance(5, 150, "cuivre", 3, "unipolar_touching")
print(c)
assert abs(c["R_mohm"] - 0.20) < 0.03
assert abs(c["X_mohm"] - 0.15) < 0.02

b = busbar_impedance(2, 400, "cuivre")
print(b)
assert abs(b["R_mohm"] - 0.09) < 0.02
assert abs(b["X_mohm"] - 0.30) < 0.02

m1 = calculate_icc_max(3.73, 11.10, 400)
print(m1)
assert abs(m1["icc_max_ka"] - 21.7) < 0.5

example = schneider_a48_example()
print(example["M1"])
print(example["M2"])
print(example["M3"])
assert abs(example["M1"]["icc_max_ka"] - 21.7) < 1.0
assert abs(example["M2"]["icc_max_ka"] - 21.2) < 1.0
assert abs(example["M3"]["icc_max_ka"] - 11.0) < 1.0

# Schneider A50/K50 source example requested:
# 30 kA upstream, 50 mm2 copper, 14 m -> 18 kA downstream.
a50_cu = estimate_icc_aval_a50(30, "cuivre", 50, 14)
print(a50_cu)
assert a50_cu["method"] == "SCHNEIDER_A50_TABLE"
assert a50_cu["icc_amont_selected_ka"] == 30.0
assert abs(a50_cu["icc_aval_ka"] - 18.0) < 0.001

# Aluminium validation: uses the same Schneider A50 matrix alignment for Alu table.
a50_al = estimate_icc_aval_a50(20, "alu", 70, 13)
print(a50_al)
assert a50_al["method"] == "SCHNEIDER_A50_TABLE"
assert a50_al["material"] == "alu"

cap = validate_breaking_capacity(a50_cu["icc_aval_ka"], 25)
print(cap)
assert cap["status"] == "COMPLIANT"

print("SCHNEIDER A48/A50 ICC FINAL CERTIFIED VALIDATION PASSED")
