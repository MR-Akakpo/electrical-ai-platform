from app.engineering.cable_sizing_premium.cable_sizing_premium_engine import run_premium_cable_sizing
import json

base = dict(
    input_mode="current_a",
    current_a=100,
    voltage_v=400,
    system_type="three_phase",
    current_type="AC",
    power_factor=0.9,
    conductor_material="copper",
    insulation_type="xlpe",
    installation_method="perforated_tray",
    ambient_temperature_c=30,
    grouped_circuits=1,
    cable_length_m=30,
    max_voltage_drop_percent=5,
    fault_current_ka=10,
    future_margin_percent=0,
    parallel_cables=2,
)

tests = [
    ("BASE", {}),

    ("TEMP_40C", {"ambient_temperature_c": 40}),
    ("TEMP_50C", {"ambient_temperature_c": 50}),

    ("GROUP_3", {"grouped_circuits": 3}),
    ("GROUP_6", {"grouped_circuits": 6}),

    ("PVC", {"insulation_type": "pvc"}),
    ("EPR", {"insulation_type": "epr"}),

    ("ALUMINIUM", {"conductor_material": "aluminum"}),

    ("LENGTH_120M", {"cable_length_m": 120}),
    ("LENGTH_200M", {"cable_length_m": 200}),

    ("METHOD_CABLE_TRAY", {"installation_method": "cable_tray"}),
    ("METHOD_CONDUIT", {"installation_method": "conduit"}),

    ("EARTHING_TT", {"earthing_system": "TT"}),
    ("EARTHING_IT", {"earthing_system": "IT"}),

    ("ENV_DATACENTER", {"environment": "data_center"}),
    ("ENV_MARINE", {"environment": "marine"}),

    ("MARGIN_20", {"future_margin_percent": 20}),
]

report = []

for name, changes in tests:
    payload = dict(base)
    payload.update(changes)

    out = run_premium_cable_sizing(**payload)
    selected = out.get("selected_cable") or {}
    factors = out.get("correction_factors") or {}

    report.append({
        "test": name,
        "status": out.get("status"),
        "section": selected.get("solution_label"),
        "Ib_A": out.get("design_current_a"),
        "Ib_with_margin_A": out.get("required_current_with_margin_a"),
        "Iz_A": selected.get("corrected_ampacity_total_a"),
        "voltage_drop_percent": selected.get("voltage_drop_percent"),
        "K_final": out.get("global_correction_factor"),
        "K_details": {
            "selection_letter": factors.get("selection_letter"),
            "K1": factors.get("K1"),
            "K2": factors.get("K2"),
            "K3": factors.get("K3"),
            "K4": factors.get("K4"),
            "K5": factors.get("K5"),
            "K6": factors.get("K6"),
            "K7": factors.get("K7"),
            "Kn": factors.get("Kn"),
            "Ks": factors.get("Ks"),
            "formula": factors.get("formula"),
            "status": factors.get("status"),
        },
        "input": {
            "installation_method": payload.get("installation_method"),
            "material": payload.get("conductor_material"),
            "insulation": payload.get("insulation_type"),
            "temperature": payload.get("ambient_temperature_c"),
            "grouped_circuits": payload.get("grouped_circuits"),
            "length": payload.get("cable_length_m"),
            "earthing": payload.get("earthing_system"),
            "environment": payload.get("environment"),
            "margin": payload.get("future_margin_percent"),
        }
    })

print(json.dumps(report, indent=2, ensure_ascii=False))
