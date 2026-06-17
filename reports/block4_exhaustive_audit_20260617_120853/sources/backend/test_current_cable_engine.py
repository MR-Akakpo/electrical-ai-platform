from app.engineering.cable_sizing_premium.cable_sizing_premium_engine import run_premium_cable_sizing
import json
import sys
sys.stdout.reconfigure(encoding='utf-8')

cases = [
    {
        "name": "DATACENTER_FEEDER_250KW_SEVERE",
        "input": {
            "input_mode": "kw",
            "power_kw": 250,
            "voltage_v": 400,
            "power_factor": 0.9,
            "efficiency": 0.96,
            "system_type": "three_phase",
            "current_type": "AC",
            "conductor_material": "copper",
            "insulation_type": "xlpe",
            "installation_method": "perforated_tray",
            "ambient_temperature_c": 40,
            "grouped_circuits": 3,
            "cable_length_m": 120,
            "max_voltage_drop_percent": 3,
            "fault_current_ka": 36,
            "fault_duration_s": 1,
            "future_margin_percent": 20,
            "thdi_percent": 5,
            "parallel_cables": 1
        }
    },
    {
        "name": "STANDARD_INDUSTRIAL_75KW",
        "input": {
            "input_mode": "kw",
            "power_kw": 75,
            "voltage_v": 400,
            "power_factor": 0.88,
            "efficiency": 0.95,
            "system_type": "three_phase",
            "current_type": "AC",
            "conductor_material": "copper",
            "insulation_type": "xlpe",
            "installation_method": "perforated_tray",
            "ambient_temperature_c": 30,
            "grouped_circuits": 1,
            "cable_length_m": 60,
            "max_voltage_drop_percent": 5,
            "fault_current_ka": 25,
            "fault_duration_s": 0.2,
            "future_margin_percent": 15,
            "thdi_percent": 0,
            "parallel_cables": 1
        }
    },
    {
        "name": "LONG_FEEDER_100KW_VDROP_CRITICAL",
        "input": {
            "input_mode": "kw",
            "power_kw": 100,
            "voltage_v": 400,
            "power_factor": 0.9,
            "efficiency": 0.96,
            "system_type": "three_phase",
            "current_type": "AC",
            "conductor_material": "copper",
            "insulation_type": "xlpe",
            "installation_method": "conduit",
            "ambient_temperature_c": 35,
            "grouped_circuits": 2,
            "cable_length_m": 250,
            "max_voltage_drop_percent": 3,
            "fault_current_ka": 20,
            "fault_duration_s": 0.5,
            "future_margin_percent": 20,
            "thdi_percent": 10,
            "parallel_cables": 1
        }
    }
]

results = []

for case in cases:
    result = run_premium_cable_sizing(**case["input"])
    results.append({
        "case": case["name"],
        "input": case["input"],
        "result": result
    })

print(json.dumps(results, indent=2, ensure_ascii=False))


