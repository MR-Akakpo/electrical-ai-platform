from app.engineering.short_circuit.schneider_icc_engine import (
    upstream_network_impedance,
    transformer_impedance,
    calculate_icc_from_components,
)
import json

tests = [
    {"s_kva": 630, "u_v": 400, "ucc": 4, "pcu": 7800},
    {"s_kva": 1000, "u_v": 400, "ucc": 6, "pcu": 12000},
    {"s_kva": 1600, "u_v": 400, "ucc": 6, "pcu": 18000},
    {"s_kva": 2000, "u_v": 400, "ucc": 6, "pcu": 22000},
]

for t in tests:
    components = [
        upstream_network_impedance(500000, t["u_v"], 1.05),
        transformer_impedance(t["s_kva"], t["u_v"], t["ucc"], t["pcu"]),
    ]

    r = calculate_icc_from_components(components, t["u_v"])
    print(json.dumps({
        "transformer_kva": t["s_kva"],
        "voltage_v": t["u_v"],
        "ucc_percent": t["ucc"],
        "icc_amont_ka": r["icc_max_ka"],
        "Rt_mohm": r["Rt_mohm"],
        "Xt_mohm": r["Xt_mohm"],
        "Zt_mohm": r["Zt_mohm"],
    }, indent=2))
