from pathlib import Path

p = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py")
s = p.read_text(encoding="utf-8")

s = s.replace(
'''        "short_circuit_schneider_a50": schneider_icc,
        "breaking_capacity_schneider_check": schneider_breaking_capacity_check,
''',
'''        "short_circuit_schneider_a50": schneider_icc,
        "icc_amont_input_ka": fault_current_ka,
        "effective_icc_amont_ka": effective_icc_amont_ka,
        "icc_amont_calculation": icc_amont_calculation,
        "breaking_capacity_schneider_check": schneider_breaking_capacity_check,
'''
)

s = s.replace(
'''            "fault_current_ka": fault_current_ka,
            "fault_duration_s": fault_duration_s,
''',
'''            "fault_current_ka": fault_current_ka,
            "effective_icc_amont_ka": effective_icc_amont_ka,
            "icc_amont_mode": icc_amont_calculation.get("mode"),
            "transformer_kva": transformer_kva,
            "transformer_uk_percent": transformer_uk_percent,
            "upstream_network_scc_mva": upstream_network_scc_mva,
            "fault_duration_s": fault_duration_s,
'''
)

p.write_text(s, encoding="utf-8")
print("RETURN_ICC_AMONT_FIELDS_OK")
