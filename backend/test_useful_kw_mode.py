from app.engineering.cable_sizing_premium.cable_sizing_premium_engine import run_premium_cable_sizing
import json

cases = [
    {
        "name": "P_ABS_250kW",
        "payload": dict(
            input_mode="kw",
            power_kw=250,
            voltage_v=400,
            power_factor=0.9,
            efficiency=0.96,
            system_type="three_phase",
            current_type="AC",
            future_margin_percent=0,
        )
    },
    {
        "name": "P_USEFUL_250kW_eta96",
        "payload": dict(
            input_mode="useful_kw",
            power_kw=250,
            voltage_v=400,
            power_factor=0.9,
            efficiency=0.96,
            system_type="three_phase",
            current_type="AC",
            future_margin_percent=0,
        )
    }
]

report = []

for c in cases:
    out = run_premium_cable_sizing(**c["payload"])
    report.append({
        "case": c["name"],
        "input_mode": c["payload"]["input_mode"],
        "power_kw_saisi": c["payload"]["power_kw"],
        "efficiency": c["payload"]["efficiency"],
        "derived_power_kw_absorbee": out.get("derived_power_kw"),
        "apparent_power_kva": out.get("apparent_power_kva"),
        "Ib_A": out.get("design_current_a"),
        "alerts": out.get("engineering_alerts"),
    })

print(json.dumps(report, indent=2, ensure_ascii=False))
