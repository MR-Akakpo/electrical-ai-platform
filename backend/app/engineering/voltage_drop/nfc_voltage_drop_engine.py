
import math

NF_C_VOLTAGE_DROP_LIMITS = {
    "public_lv_supply": {"lighting": 3.0, "other": 5.0},
    "private_mv_lv_transformer": {"lighting": 6.0, "other": 8.0},
}

MOTOR_POWER_LIMITS_TARIFF_BLUE = {
    "residential": {"three_phase_direct_kw": 5.5, "three_phase_other_kw": 11.0, "single_phase_kw": 1.4},
    "other_overhead_network": {"three_phase_direct_kw": 11.0, "three_phase_other_kw": 22.0, "single_phase_kw": 3.0},
    "other_underground_network": {"three_phase_direct_kw": 22.0, "three_phase_other_kw": 45.0, "single_phase_kw": 5.5},
}

COPPER_RHO = 22.5
ALUMINIUM_RHO = 36.0
DEFAULT_X_OHM_PER_KM = 0.08
MOTOR_NOMINAL_TOLERANCE_PERCENT = 5.0
MOTOR_START_MAX_RECOMMENDED_DROP_PERCENT = 10.0

A44_CURRENTS = [1,2,3,5,10,16,20,25,32,40,50,63,70,80,100,125,160,200,250,320,400,500]
A44_CU_SECTIONS = [1.5,2.5,4,6,10,16,25,35,50,70,95,120,150,185,240,300]
A44_AL_SECTIONS = [10,16,25,35,50,70,95,120,150,185,240,300]

MOTOR_START_K2_TABLE = {
    2:  {2: 1.50, 3: 2.00, 4: 2.50, 5: 3.00, 6: 3.50, 7: 4.00, 8: 4.50},
    4:  {2: 1.25, 3: 1.50, 4: 1.75, 5: 2.00, 6: 2.25, 7: 2.50, 8: 2.75},
    6:  {2: 1.17, 3: 1.34, 4: 1.50, 5: 1.67, 6: 1.84, 7: 2.00, 8: 2.17},
    8:  {2: 1.13, 3: 1.25, 4: 1.38, 5: 1.50, 6: 1.63, 7: 1.75, 8: 1.88},
    10: {2: 1.10, 3: 1.23, 4: 1.34, 5: 1.45, 6: 1.56, 7: 1.67, 8: 1.78},
    15: {2: 1.07, 3: 1.14, 4: 1.20, 5: 1.27, 6: 1.34, 7: 1.40, 8: 1.47},
}

LOAD_CATEGORY_ALIASES = {
    "lighting": "lighting", "eclairage": "lighting", "éclairage": "lighting",
    "motor": "other", "force_motrice": "other", "hvac": "other",
    "it_load": "other", "ups": "other", "sockets": "other", "prises": "other",
    "other": "other",
}

SUPPLY_TYPE_ALIASES = {
    "public_lv_supply": "public_lv_supply", "reseau_bt": "public_lv_supply",
    "réseau_bt": "public_lv_supply", "public_grid": "public_lv_supply",
    "private_mv_lv_transformer": "private_mv_lv_transformer",
    "private_transformer": "private_mv_lv_transformer",
    "poste_hta_bt": "private_mv_lv_transformer",
    "poste_mt_bt": "private_mv_lv_transformer",
}

def normalize(v):
    return str(v or "").strip().lower().replace(" ", "_").replace("-", "_")

def get_allowed_voltage_drop(supply_type="public_lv_supply", load_category="other"):
    supply = SUPPLY_TYPE_ALIASES.get(normalize(supply_type), "public_lv_supply")
    category = LOAD_CATEGORY_ALIASES.get(normalize(load_category), "other")
    return {
        "allowed_voltage_drop_percent": NF_C_VOLTAGE_DROP_LIMITS[supply][category],
        "supply_type": supply,
        "load_category": category,
        "source": "Schneider/NF C 15-100 A42",
    }

def conductor_resistance_ohm_per_km(section_mm2, material="copper"):
    rho = ALUMINIUM_RHO if normalize(material) in ["aluminum", "aluminium", "al"] else COPPER_RHO
    return rho / float(section_mm2)

def calculate_permanent_voltage_drop(
    current_a,
    length_m,
    section_mm2,
    conductor_material="copper",
    power_factor=0.85,
    system_type="three_phase",
    voltage_v=400,
    upstream_voltage_drop_percent=0.0,
    reactance_ohm_per_km=None,
):
    cos_phi = max(0.0, min(float(power_factor or 1.0), 1.0))
    sin_phi = math.sqrt(max(0.0, 1.0 - cos_phi**2))
    r = conductor_resistance_ohm_per_km(section_mm2, conductor_material)
    x = (0.0 if float(section_mm2) < 50 else DEFAULT_X_OHM_PER_KM) if reactance_ohm_per_km is None else float(reactance_ohm_per_km)
    l_km = float(length_m) / 1000.0

    if normalize(system_type) in ["three_phase", "three", "tri", "triphase", "triphasé"]:
        delta_v = math.sqrt(3) * float(current_a) * l_km * (r * cos_phi + x * sin_phi)
    else:
        delta_v = 2 * float(current_a) * l_km * (r * cos_phi + x * sin_phi)

    cable_pct = 100 * delta_v / float(voltage_v)
    total_pct = cable_pct + float(upstream_voltage_drop_percent or 0.0)

    return {
        "cable_voltage_drop_percent": round(cable_pct, 3),
        "upstream_voltage_drop_percent": round(float(upstream_voltage_drop_percent or 0.0), 3),
        "total_voltage_drop_percent": round(total_pct, 3),
        "delta_u_v": round(delta_v, 3),
        "r_ohm_per_km": round(r, 6),
        "x_ohm_per_km": round(x, 6),
        "x_considered": bool(x),
        "source": "Schneider A44 formula",
    }

def validate_voltage_drop(voltage_drop_percent, supply_type="public_lv_supply", load_category="other"):
    limit = get_allowed_voltage_drop(supply_type, load_category)
    allowed = limit["allowed_voltage_drop_percent"]
    actual = float(voltage_drop_percent)
    return {
        **limit,
        "actual_voltage_drop_percent": round(actual, 3),
        "margin_percent": round(allowed - actual, 3),
        "compliant": actual <= allowed,
        "status": "COMPLIANT" if actual <= allowed else "NON_COMPLIANT",
    }

def a44_voltage_drop_100m_value(current_a, section_mm2, material="copper", cos_phi=0.85):
    return calculate_permanent_voltage_drop(
        current_a=current_a,
        length_m=100,
        section_mm2=section_mm2,
        conductor_material=material,
        power_factor=cos_phi,
        system_type="three_phase",
        voltage_v=400,
        upstream_voltage_drop_percent=0,
    )["cable_voltage_drop_percent"]

def generate_a44_table(cos_phi=0.85, material="copper"):
    sections = A44_AL_SECTIONS if normalize(material) in ["aluminum", "aluminium", "al"] else A44_CU_SECTIONS
    return {
        current: {
            section: a44_voltage_drop_100m_value(current, section, material, cos_phi)
            for section in sections
        }
        for current in A44_CURRENTS
    }

def a45_total_voltage_drop(upstream_percent, downstream_percent):
    return {
        "upstream_voltage_drop_percent": round(float(upstream_percent), 3),
        "downstream_voltage_drop_percent": round(float(downstream_percent), 3),
        "total_voltage_drop_percent": round(float(upstream_percent) + float(downstream_percent), 3),
        "source": "Schneider A45",
    }

def _floor_available(values, target):
    selected = sorted(values)[0]
    for v in sorted(values):
        if v <= target:
            selected = v
    return selected

def _ceil_available(values, target):
    for v in sorted(values):
        if v >= target:
            return v
    return sorted(values)[-1]

def motor_start_k2(source_current_a, motor_start_current_a, id_in_ratio):
    ratio = float(source_current_a) / float(motor_start_current_a)
    row = _floor_available(MOTOR_START_K2_TABLE.keys(), ratio)
    col = _ceil_available(MOTOR_START_K2_TABLE[row].keys(), float(id_in_ratio))
    return {
        "k2": MOTOR_START_K2_TABLE[row][col],
        "source_over_id_ratio": round(ratio, 3),
        "selected_source_over_id": row,
        "selected_id_in": col,
        "source": "Schneider A46",
    }

def calculate_motor_start_voltage_drop(
    upstream_permanent_voltage_drop_percent,
    cable_permanent_voltage_drop_percent,
    source_current_a,
    motor_nominal_current_a,
    id_in_ratio,
):
    id_a = float(motor_nominal_current_a) * float(id_in_ratio)
    k2 = motor_start_k2(source_current_a, id_a, id_in_ratio)
    upstream_start = float(upstream_permanent_voltage_drop_percent) * k2["k2"]
    cable_start = float(cable_permanent_voltage_drop_percent) * float(id_in_ratio)
    total_start = upstream_start + cable_start
    voltage_ratio = max(0.0, 1 - total_start / 100)
    torque_percent = 100 * voltage_ratio**2

    return {
        **k2,
        "motor_start_current_a": round(id_a, 3),
        "upstream_start_voltage_drop_percent": round(upstream_start, 3),
        "cable_start_voltage_drop_percent": round(cable_start, 3),
        "total_start_voltage_drop_percent": round(total_start, 3),
        "available_starting_torque_percent": round(torque_percent, 2),
        "recommended_max_start_drop_percent": MOTOR_START_MAX_RECOMMENDED_DROP_PERCENT,
        "compliant": total_start <= MOTOR_START_MAX_RECOMMENDED_DROP_PERCENT,
        "status": "COMPLIANT" if total_start <= MOTOR_START_MAX_RECOMMENDED_DROP_PERCENT else "NON_COMPLIANT",
        "source": "Schneider A46",
    }

def motor_voltage_risk_analysis(voltage_drop_percent, load_type="motor"):
    drop = float(voltage_drop_percent)
    voltage_ratio = max(0.0, 1 - drop / 100)
    torque_percent = 100 * voltage_ratio**2
    risks = []
    if drop > 5:
        risks += ["motor_operates_outside_nominal_voltage_tolerance", "heating_risk", "premature_insulation_aging"]
    if drop > 10:
        risks += ["starting_difficulty", "protection_trip_risk"]
    if drop > 15:
        risks += ["non_starting_risk", "long_starting_time"]
    return {
        "voltage_drop_percent": round(drop, 3),
        "available_torque_percent": round(torque_percent, 2),
        "risks": risks,
        "source": "Schneider A43/A46",
    }
