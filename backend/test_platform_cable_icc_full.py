from app.engineering.cable_sizing_premium.cable_sizing_premium_engine import run_premium_cable_sizing
import json

cases = [
    {
        "name": "MANUEL_10A_CU_20m_Icc36",
        "input": dict(
            input_mode="current_a", current_a=10, voltage_v=400,
            system_type="three_phase", current_type="AC",
            conductor_material="copper", insulation_type="xlpe",
            installation_method="perforated_tray",
            ambient_temperature_c=30, grouped_circuits=1,
            cable_length_m=20, max_voltage_drop_percent=5,
            fault_current_ka=36, fault_duration_s=1,
            future_margin_percent=0,
        )
    },
    {
        "name": "AUTO_A48_1600kVA_100A_CU_50m",
        "input": dict(
            input_mode="current_a", current_a=100, voltage_v=400,
            system_type="three_phase", current_type="AC",
            conductor_material="copper", insulation_type="xlpe",
            installation_method="perforated_tray",
            ambient_temperature_c=30, grouped_circuits=1,
            cable_length_m=50, max_voltage_drop_percent=5,
            fault_current_ka=10, fault_duration_s=1,
            future_margin_percent=0,
            transformer_kva=1600,
            transformer_uk_percent=6,
            upstream_network_scc_mva=500,
        )
    },
    {
        "name": "AUTO_A48_630kVA_63A_CU_80m",
        "input": dict(
            input_mode="current_a", current_a=63, voltage_v=400,
            system_type="three_phase", current_type="AC",
            conductor_material="copper", insulation_type="xlpe",
            installation_method="perforated_tray",
            ambient_temperature_c=30, grouped_circuits=1,
            cable_length_m=80, max_voltage_drop_percent=5,
            fault_current_ka=10, fault_duration_s=1,
            future_margin_percent=0,
            transformer_kva=630,
            transformer_uk_percent=4,
            upstream_network_scc_mva=500,
        )
    },
    {
        "name": "AUTO_A48_ALU_95m_100A",
        "input": dict(
            input_mode="current_a", current_a=100, voltage_v=400,
            system_type="three_phase", current_type="AC",
            conductor_material="aluminum", insulation_type="xlpe",
            installation_method="perforated_tray",
            ambient_temperature_c=30, grouped_circuits=1,
            cable_length_m=95, max_voltage_drop_percent=5,
            fault_current_ka=10, fault_duration_s=1,
            future_margin_percent=0,
            transformer_kva=1000,
            transformer_uk_percent=6,
            upstream_network_scc_mva=500,
        )
    },
    {
        "name": "KVA_300_400V_CU",
        "input": dict(
            input_mode="kva", power_kva=300, voltage_v=400,
            power_factor=0.85,
            system_type="three_phase", current_type="AC",
            conductor_material="copper", insulation_type="xlpe",
            installation_method="perforated_tray",
            ambient_temperature_c=40, grouped_circuits=3,
            cable_length_m=120, max_voltage_drop_percent=5,
            fault_current_ka=36, fault_duration_s=1,
            future_margin_percent=20,
        )
    },
    {
        "name": "DC_100kW_48V_NO_A50",
        "input": dict(
            input_mode="kw", power_kw=100, voltage_v=48,
            system_type="dc", current_type="DC",
            conductor_material="copper", insulation_type="xlpe",
            installation_method="perforated_tray",
            ambient_temperature_c=30, grouped_circuits=1,
            cable_length_m=20, max_voltage_drop_percent=5,
            fault_current_ka=10, fault_duration_s=1,
            future_margin_percent=20,
        )
    },
]

summary = []

for case in cases:
    out = run_premium_cable_sizing(**case["input"])
    sel = out.get("selected_cable") or {}
    icc = out.get("short_circuit_schneider_a50") or {}
    prot = sel.get("protection") or {}

    summary.append({
        "case": case["name"],
        "status": out.get("status"),
        "Ib_A": out.get("design_current_a") or out.get("current"),
        "required_current_A": out.get("required_current_with_margin_a"),
        "solution": sel.get("solution_label"),
        "section_mm2": sel.get("section_mm2"),
        "parallel_count": sel.get("parallel_count"),
        "Iz_total_A": sel.get("corrected_ampacity_total_a"),
        "voltage_drop_percent": sel.get("voltage_drop_percent"),
        "icc_amont_input_ka": out.get("icc_amont_input_ka"),
        "effective_icc_amont_ka": out.get("effective_icc_amont_ka"),
        "icc_amont_mode": (out.get("icc_amont_calculation") or {}).get("mode"),
        "icc_aval_a50_ka": icc.get("icc_aval_ka"),
        "icc_aval_row_selected_ka": icc.get("icc_amont_selected_ka"),
        "icc_aval_length_selected_m": icc.get("length_selected_m"),
        "thermal_fault_current_ka": sel.get("thermal_fault_current_ka"),
        "short_circuit_withstand_ka": sel.get("short_circuit_withstand_ka"),
        "fault_duration_effective_s": sel.get("effective_fault_duration_s"),
        "protection_type": prot.get("protection_type"),
        "protection_In_A": prot.get("rated_current_a"),
        "protection_Icu_kA": prot.get("breaking_capacity_ka"),
        "dominant_constraint": sel.get("dominant_constraint"),
        "checks": sel.get("checks"),
        "alerts": out.get("engineering_alerts"),
    })

print(json.dumps(summary, indent=2, ensure_ascii=False))
