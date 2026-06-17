from app.engineering.cable_sizing_premium.cable_sizing_premium_engine import run_premium_cable_sizing
import json

out = run_premium_cable_sizing(
    input_mode="current_a",
    current_a=100,
    voltage_v=400,
    conductor_material="copper",
    cable_length_m=50,
    future_margin_percent=0,

    # Mode automatique A48
    transformer_kva=1600,
    transformer_uk_percent=6,
    upstream_network_scc_mva=500,
)

print(json.dumps({
    "effective_icc_amont_ka": out.get("effective_icc_amont_ka"),
    "icc_amont_mode": out.get("icc_amont_calculation", {}).get("mode"),
    "icc_aval_selected": out.get("short_circuit_schneider_a50"),
    "selected": out.get("selected_cable"),
}, indent=2, ensure_ascii=False))
