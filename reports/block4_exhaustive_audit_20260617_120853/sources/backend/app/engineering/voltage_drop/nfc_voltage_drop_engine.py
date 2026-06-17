import math

from app.engineering.voltage_drop.a44_official_tables import (
    A44_SECTIONS_CU,
    A44_SECTIONS_AL,
    A44_COS085_CU,
    A44_COS085_AL,
    A44_COS1_CU,
    A44_COS1_AL,
)

NF_C_VOLTAGE_DROP_LIMITS = {
    "public_lv_supply": {"lighting": 3.0, "other": 5.0},
    "private_mv_lv_transformer": {"lighting": 6.0, "other": 8.0},
}

LOAD_CATEGORY_ALIASES = {
    "lighting": "lighting", "eclairage": "lighting", "éclairage": "lighting", "luminaire": "lighting",
    "motor": "other", "moteur": "other", "force_motrice": "other", "hvac": "other", "it_load": "other",
    "ups": "other", "sockets": "other", "prises": "other", "other": "other",
}

SUPPLY_TYPE_ALIASES = {
    "public_lv_supply": "public_lv_supply", "reseau_bt": "public_lv_supply", "réseau_bt": "public_lv_supply",
    "public_grid": "public_lv_supply", "distribution_publique_bt": "public_lv_supply",
    "private_mv_lv_transformer": "private_mv_lv_transformer", "private_transformer": "private_mv_lv_transformer",
    "poste_hta_bt": "private_mv_lv_transformer", "poste_mt_bt": "private_mv_lv_transformer",
}

COPPER_RHO = 22.5
ALUMINIUM_RHO = 36.0
DEFAULT_X_OHM_PER_KM = 0.08
MOTOR_NOMINAL_TOLERANCE_PERCENT = 5.0
MOTOR_START_MAX_RECOMMENDED_DROP_PERCENT = 10.0
A44_CURRENTS = [1, 2, 3, 5, 10, 16, 20, 25, 32, 40, 50, 63, 70, 80, 100, 125, 160, 200, 250, 320, 400, 500]

MOTOR_START_K2_TABLE = {
    2:  {2: 1.50, 3: 2.00, 4: 2.50, 5: 3.00, 6: 3.50, 7: 4.00, 8: 4.50},
    4:  {2: 1.25, 3: 1.50, 4: 1.75, 5: 2.00, 6: 2.25, 7: 2.50, 8: 2.75},
    6:  {2: 1.17, 3: 1.34, 4: 1.50, 5: 1.67, 6: 1.84, 7: 2.00, 8: 2.17},
    8:  {2: 1.13, 3: 1.25, 4: 1.38, 5: 1.50, 6: 1.63, 7: 1.75, 8: 1.88},
    10: {2: 1.10, 3: 1.23, 4: 1.34, 5: 1.45, 6: 1.56, 7: 1.67, 8: 1.78},
    15: {2: 1.07, 3: 1.14, 4: 1.20, 5: 1.27, 6: 1.34, 7: 1.40, 8: 1.47},
}

def normalize(value):
    return str(value or "").strip().lower().replace(" ", "_").replace("-", "_")

def get_allowed_voltage_drop(supply_type="public_lv_supply", load_category="other"):
    supply = SUPPLY_TYPE_ALIASES.get(normalize(supply_type), "public_lv_supply")
    category = LOAD_CATEGORY_ALIASES.get(normalize(load_category), "other")
    return {"allowed_voltage_drop_percent": NF_C_VOLTAGE_DROP_LIMITS[supply][category], "supply_type": supply, "load_category": category, "source": "NF C 15-100 / Schneider A42"}

def validate_voltage_drop(voltage_drop_percent, supply_type="public_lv_supply", load_category="other"):
    limit = get_allowed_voltage_drop(supply_type, load_category)
    actual = float(voltage_drop_percent)
    allowed = limit["allowed_voltage_drop_percent"]
    return {**limit, "actual_voltage_drop_percent": round(actual, 3), "margin_percent": round(allowed - actual, 3), "compliant": actual <= allowed, "status": "COMPLIANT" if actual <= allowed else "NON_COMPLIANT"}

def nearest_a44_current(current_a):
    current = float(current_a)
    for candidate in sorted(A44_CURRENTS):
        if current <= candidate:
            return candidate
    return max(A44_CURRENTS)

def nearest_a44_cos_phi(cos_phi):
    value = float(cos_phi or 1.0)
    return 0.85 if abs(value - 0.85) <= abs(value - 1.0) else 1.0

def _material_key(material):
    return "aluminium" if normalize(material) in ["al", "alu", "aluminum", "aluminium"] else "copper"

def a44_table_selector(cos_phi=0.85, material="copper"):
    cos_ref = nearest_a44_cos_phi(cos_phi)
    mat = _material_key(material)
    if cos_ref == 1.0 and mat == "aluminium": return A44_COS1_AL, A44_SECTIONS_AL, cos_ref, mat
    if cos_ref == 1.0 and mat == "copper": return A44_COS1_CU, A44_SECTIONS_CU, cos_ref, mat
    if cos_ref == 0.85 and mat == "aluminium": return A44_COS085_AL, A44_SECTIONS_AL, cos_ref, mat
    return A44_COS085_CU, A44_SECTIONS_CU, cos_ref, mat

def lookup_a44_official_value(current_a, section_mm2, material="copper", cos_phi=0.85):
    table, sections, cos_ref, mat = a44_table_selector(cos_phi, material)
    current_ref = nearest_a44_current(current_a)
    row = table.get(str(current_ref)) or table.get(current_ref)
    if row is None: return None, current_ref, cos_ref, mat
    section = float(section_mm2)
    section_list = [float(s) for s in sections]
    try: idx = section_list.index(section)
    except ValueError: return None, current_ref, cos_ref, mat
    if idx >= len(row): return None, current_ref, cos_ref, mat
    return row[idx], current_ref, cos_ref, mat

def conductor_resistance_ohm_per_km(section_mm2, material="copper"):
    rho = ALUMINIUM_RHO if _material_key(material) == "aluminium" else COPPER_RHO
    return rho / float(section_mm2)

def calculate_permanent_voltage_drop(current_a, length_m, section_mm2, conductor_material="copper", power_factor=0.85, system_type="three_phase", voltage_v=400, upstream_voltage_drop_percent=0.0, reactance_ohm_per_km=None):
    cos_phi = max(0.0, min(float(power_factor or 1.0), 1.0))
    sin_phi = math.sqrt(max(0.0, 1.0 - cos_phi ** 2))
    r = conductor_resistance_ohm_per_km(section_mm2, conductor_material)
    x = (0.0 if float(section_mm2) < 50 else DEFAULT_X_OHM_PER_KM) if reactance_ohm_per_km is None else float(reactance_ohm_per_km)
    length_km = float(length_m) / 1000.0
    if normalize(system_type) in ["three_phase", "three", "tri", "triphase", "triphasé"]:
        delta_u_v = math.sqrt(3) * float(current_a) * length_km * (r * cos_phi + x * sin_phi)
    else:
        delta_u_v = 2 * float(current_a) * length_km * (r * cos_phi + x * sin_phi)
    cable_percent = 100.0 * delta_u_v / float(voltage_v)
    total_percent = cable_percent + float(upstream_voltage_drop_percent or 0.0)
    return {"cable_voltage_drop_percent": round(cable_percent, 3), "upstream_voltage_drop_percent": round(float(upstream_voltage_drop_percent or 0.0), 3), "total_voltage_drop_percent": round(total_percent, 3), "delta_u_v": round(delta_u_v, 3), "r_ohm_per_km": round(r, 6), "x_ohm_per_km": round(x, 6), "x_considered": bool(x), "source": "Schneider A44 formula fallback"}

def _round_a44(value): return round(float(value), 2) if float(value) < 1 else round(float(value), 1)

def lookup_a44_voltage_drop(current_a, section_mm2, material="copper", cos_phi=0.85, length_m=100, network_type="three_phase_400v"):
    value, current_ref, cos_ref, material_key = lookup_a44_official_value(current_a, section_mm2, material, cos_phi)
    section = float(section_mm2)
    if value is not None:
        base_value = float(value); source_mode = "SCHNEIDER_A44_OFFICIAL_TABLE"
    else:
        fallback = calculate_permanent_voltage_drop(current_ref, 100, section, material_key, cos_ref, "three_phase", 400, 0)["cable_voltage_drop_percent"]
        base_value = _round_a44(fallback); source_mode = "SCHNEIDER_A44_FORMULA_FALLBACK"
    length_factor = float(length_m) / 100.0
    ntype = normalize(network_type)
    if ntype in ["three_phase_230v", "triphasé_230v", "triphase_230v"]:
        voltage_factor = 1.73; nominal_voltage_v = 230
    elif ntype in ["single_phase_230v", "monophase_230v", "monophasé_230v"]:
        voltage_factor = 2.0; nominal_voltage_v = 230
    else:
        voltage_factor = 1.0; nominal_voltage_v = 400
    final_percent = base_value * length_factor * voltage_factor
    return {"method": source_mode, "base_voltage_drop_percent_100m_400v": base_value, "voltage_drop_percent": round(final_percent, 3), "voltage_drop_volts": round((final_percent / 100.0) * nominal_voltage_v, 3), "current_a_requested": float(current_a), "current_a_selected": current_ref, "section_mm2": section, "material": material_key, "cos_phi_requested": float(cos_phi), "cos_phi_selected": cos_ref, "length_m": float(length_m), "length_factor": round(length_factor, 3), "network_type": ntype or "three_phase_400v", "voltage_factor": voltage_factor, "source": "Schneider A44 official table"}

def calculate_voltage_drop_from_a44(current_a, section_mm2, material="copper", cos_phi=0.85, length_m=100, network_type="three_phase_400v", upstream_voltage_drop_percent=0.0, supply_type="public_lv_supply", load_category="other"):
    cable = lookup_a44_voltage_drop(current_a, section_mm2, material, cos_phi, length_m, network_type)
    total = cable["voltage_drop_percent"] + float(upstream_voltage_drop_percent or 0.0)
    return {**cable, "upstream_voltage_drop_percent": round(float(upstream_voltage_drop_percent or 0.0), 3), "total_voltage_drop_percent": round(total, 3), "validation": validate_voltage_drop(total, supply_type, load_category)}

def a45_total_voltage_drop(upstream_percent, downstream_percent):
    return {"upstream_voltage_drop_percent": round(float(upstream_percent), 3), "downstream_voltage_drop_percent": round(float(downstream_percent), 3), "total_voltage_drop_percent": round(float(upstream_percent) + float(downstream_percent), 3), "source": "Schneider A45"}

def _floor_available(values, target):
    selected = sorted(values)[0]
    for value in sorted(values):
        if value <= target: selected = value
    return selected

def _ceil_available(values, target):
    for value in sorted(values):
        if value >= target: return value
    return sorted(values)[-1]

def motor_start_k2(source_current_a, motor_start_current_a, id_in_ratio):
    ratio = float(source_current_a) / float(motor_start_current_a)
    row = _floor_available(MOTOR_START_K2_TABLE.keys(), ratio)
    col = _ceil_available(MOTOR_START_K2_TABLE[row].keys(), float(id_in_ratio))
    return {"k2": MOTOR_START_K2_TABLE[row][col], "source_over_id_ratio": round(ratio, 3), "selected_source_over_id": row, "selected_id_in": col, "source": "Schneider A46"}

def calculate_motor_start_voltage_drop(upstream_permanent_voltage_drop_percent, cable_permanent_voltage_drop_percent, source_current_a, motor_nominal_current_a, id_in_ratio):
    motor_start_current = float(motor_nominal_current_a) * float(id_in_ratio)
    k2 = motor_start_k2(source_current_a, motor_start_current, id_in_ratio)
    upstream_start = float(upstream_permanent_voltage_drop_percent) * k2["k2"]
    cable_start = float(cable_permanent_voltage_drop_percent) * float(id_in_ratio)
    total_start = upstream_start + cable_start
    voltage_ratio = max(0.0, 1.0 - total_start / 100.0)
    torque_percent = 100.0 * voltage_ratio ** 2
    return {**k2, "motor_start_current_a": round(motor_start_current, 3), "upstream_start_voltage_drop_percent": round(upstream_start, 3), "cable_start_voltage_drop_percent": round(cable_start, 3), "total_start_voltage_drop_percent": round(total_start, 3), "available_starting_torque_percent": round(torque_percent, 2), "recommended_max_start_drop_percent": MOTOR_START_MAX_RECOMMENDED_DROP_PERCENT, "compliant": total_start <= MOTOR_START_MAX_RECOMMENDED_DROP_PERCENT, "status": "COMPLIANT" if total_start <= MOTOR_START_MAX_RECOMMENDED_DROP_PERCENT else "NON_COMPLIANT", "source": "Schneider A46"}

def motor_voltage_risk_analysis(voltage_drop_percent):
    drop = float(voltage_drop_percent)
    voltage_ratio = max(0.0, 1.0 - drop / 100.0)
    torque_percent = 100.0 * voltage_ratio ** 2
    risks = []
    if drop > MOTOR_NOMINAL_TOLERANCE_PERCENT: risks.extend(["outside_nominal_motor_voltage_range", "heating_risk", "premature_insulation_aging"])
    if drop > MOTOR_START_MAX_RECOMMENDED_DROP_PERCENT: risks.extend(["starting_difficulty", "neighbor_load_disturbance", "protection_trip_risk"])
    if drop > 15.0: risks.extend(["non_starting_risk", "long_starting_time"])
    return {"voltage_drop_percent": round(drop, 3), "available_torque_percent": round(torque_percent, 2), "risks": risks, "source": "Schneider A43/A46"}

