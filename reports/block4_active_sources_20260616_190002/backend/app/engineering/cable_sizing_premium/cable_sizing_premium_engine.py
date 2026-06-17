from app.engineering.short_circuit.schneider_icc_engine import (
    estimate_icc_aval_a50,
    validate_breaking_capacity,
    upstream_network_impedance,
    transformer_impedance,
    cable_impedance as schneider_cable_impedance,
    calculate_icc_from_components,
)

import math

from app.services.calculations.cables.voltage_drop import calculate_voltage_drop
from app.engineering.iec_ampacity.iec_ampacity_tables import get_ampacity_table
from app.engineering.standards.schneider_nfc.cable_reference_tables import (
    schneider_non_buried_k_final,
    schneider_buried_k_final,
    schneider_ampacity_table,
)


STANDARD_SECTIONS_mm2 = [
    1.5, 2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120,
    150, 185, 240, 300, 400, 500, 630, 800, 1000
]


BASE_AMPACITY_COPPER_XLPE = {
    1.5: 19,
    2.5: 26,
    4: 35,
    6: 45,
    10: 63,
    16: 85,
    25: 112,
    35: 138,
    50: 168,
    70: 213,
    95: 258,
    120: 299,
    150: 344,
    185: 392,
    240: 461,
    300: 530,
    400: 634,
    500: 729,
    630: 843,
    800: 950,
    1000: 1080,
}


def normalize(value):
    return str(value or "").strip().lower()


def calculate_design_current(
    input_mode,
    power_kw,
    power_kva,
    current_a,
    voltage_v,
    power_factor,
    system_type,
    current_type,
    efficiency=None,
):
    mode = normalize(input_mode)
    pf = float(power_factor or 1)
    u = float(voltage_v)

    if mode in ["current", "current_a", "a"] and current_a is not None:
        return round(float(current_a), 2)

    if mode == "kva" and power_kva is not None:
        s_kva = float(power_kva)
        if normalize(current_type) == "dc":
            return round((s_kva * 1000) / u, 2)
        if normalize(system_type) == "three_phase":
            return round((s_kva * 1000) / (math.sqrt(3) * u), 2)
        return round((s_kva * 1000) / u, 2)

    if mode == "kw" and power_kw is not None:
        # Puissance active absorbée connue : rendement ignoré
        p_abs_kw = float(power_kw)
        if normalize(current_type) == "dc":
            return round((p_abs_kw * 1000) / u, 2)
        if normalize(system_type) == "three_phase":
            return round((p_abs_kw * 1000) / (math.sqrt(3) * u * pf), 2)
        return round((p_abs_kw * 1000) / (u * pf), 2)

    if mode in ["useful_kw", "motor_kw", "puissance_utile"] and power_kw is not None:
        eta = float(efficiency or 1)
        if eta <= 0 or eta > 1:
            raise ValueError("efficiency must be between 0 and 1 for useful_kw mode")
        p_abs_kw = float(power_kw) / eta
        if normalize(current_type) == "dc":
            return round((p_abs_kw * 1000) / u, 2)
        if normalize(system_type) == "three_phase":
            return round((p_abs_kw * 1000) / (math.sqrt(3) * u * pf), 2)
        return round((p_abs_kw * 1000) / (u * pf), 2)

    raise ValueError("Invalid input mode or missing electrical input")


def calculate_apparent_power_kva(
    input_mode,
    power_kw,
    power_kva,
    power_factor,
    current_a,
    voltage_v,
    system_type,
    current_type,
):
    mode = normalize(input_mode)

    if mode == "kva" and power_kva is not None:
        return round(float(power_kva), 2)

    if mode == "kw" and power_kw is not None and power_factor:
        return round(float(power_kw) / float(power_factor), 2)

    if normalize(current_type) == "dc":
        return round(voltage_v * current_a / 1000, 2)

    if normalize(system_type) == "three_phase":
        return round(math.sqrt(3) * voltage_v * current_a / 1000, 2)

    return round(voltage_v * current_a / 1000, 2)


def material_factor(material):
    return 1.0 if normalize(material) in ["copper", "cuivre", "cu"] else 0.78


def insulation_factor(insulation):
    insulation = normalize(insulation)
    if insulation in ["xlpe", "epr", "hepr"]:
        return 1.0
    if insulation in ["pvc", "lszh"]:
        return 0.82
    return 0.9


def temperature_factor(temp_c, insulation):
    insulation = normalize(insulation)

    if insulation in ["pvc", "lszh"]:
        if temp_c <= 30:
            return 1.00
        if temp_c <= 35:
            return 0.94
        if temp_c <= 40:
            return 0.87
        if temp_c <= 45:
            return 0.79
        if temp_c <= 50:
            return 0.71
        return 0.58

    if temp_c <= 30:
        return 1.00
    if temp_c <= 35:
        return 0.96
    if temp_c <= 40:
        return 0.91
    if temp_c <= 45:
        return 0.87
    if temp_c <= 50:
        return 0.82
    if temp_c <= 55:
        return 0.76
    return 0.71


def grouping_factor(circuits):
    c = int(circuits or 1)
    if c <= 1:
        return 1.00
    if c == 2:
        return 0.80
    if c == 3:
        return 0.70
    if c == 4:
        return 0.65
    if c == 5:
        return 0.60
    if c == 6:
        return 0.57
    if c <= 9:
        return 0.52
    return 0.50


def installation_factor(method):
    method = normalize(method)

    return {
        "free_air": 1.00,
        "perforated_tray": 1.00,
        "ladder": 1.00,
        "cable_tray": 0.95,
        "conduit": 0.85,
        "trunking": 0.85,
        "buried": 0.90,
        "underground": 0.90,
        "direct_buried": 0.90,
        "a": 0.89,
        "b": 0.94,
        "c": 1.00,
        "d": 0.90,
    }.get(method, 0.90)


def harmonic_factor(thdi_percent):
    thdi = float(thdi_percent or 0)

    if thdi >= 40:
        return 0.75
    if thdi >= 25:
        return 0.85
    if thdi >= 15:
        return 0.92
    return 1.00


def k_factor(material, insulation):
    material = normalize(material)
    insulation = normalize(insulation)

    if material in ["aluminum", "aluminium", "al"]:
        return 94 if insulation in ["xlpe", "epr", "hepr"] else 76

    return 143 if insulation in ["xlpe", "epr", "hepr"] else 115


def estimate_fault_clearing_time_s(protection_type, rated_current_a, fault_current_ka, default_duration_s):
    """
    Estimation de temps de coupure pour contrôle thermique câble.
    Important : approximation générique.
    Pour validation finale A51, utiliser les courbes constructeur I²t.
    """
    if rated_current_a is None:
        return default_duration_s

    ptype = str(protection_type or "").upper()
    ik = float(fault_current_ka or 0)
    rating = float(rated_current_a)

    if ptype == "MCB":
        if ik >= 10:
            return min(default_duration_s, 0.01)
        if ik >= 3:
            return min(default_duration_s, 0.02)
        return min(default_duration_s, 0.10)

    if ptype == "MCCB":
        if ik >= 10:
            return min(default_duration_s, 0.02)
        if rating <= 630:
            return min(default_duration_s, 0.05)
        return min(default_duration_s, 0.10)

    if ptype == "ACB":
        return min(default_duration_s, 0.50)

    return default_duration_s



def short_circuit_withstand_ka(section_mm2, parallel_count, material, insulation, fault_duration_s):
    k = k_factor(material, insulation)
    total_section = section_mm2 * parallel_count
    current_a = k * total_section / math.sqrt(fault_duration_s)
    return round(current_a / 1000, 3)



# =========================================================
# ENGINEERING OPTIMIZER V1
# =========================================================



STANDARD_BREAKER_RATINGS_A = [
    6, 10, 16, 20, 25, 32, 40, 50, 63, 80, 100,
    125, 160, 200, 250, 320, 400, 500, 630,
    800, 1000, 1250, 1600, 2000, 2500, 3200
]

STANDARD_BREAKING_CAPACITIES_KA = [
    6, 10, 16, 25, 36, 50, 65, 70, 85, 100, 150
]




# =========================================================
# SCHNEIDER / IEC TRIPPING-CURVE ENGINEERING
# Additive analysis only: it does not replace manufacturer I2t,
# limitation or discrimination tables and does not silently alter
# the cable thermal fault duration entered by the engineer.
# =========================================================
TRIPPING_CURVE_PROFILES = {
    "iec60898_ac": {
        "standard": "IEC/EN 60898-1",
        "current_type": "AC",
        "instantaneous_max_s": 0.01,
        "thermal_overload_protection": True,
        "curves": {"B": (3.0, 5.0), "C": (5.0, 10.0), "D": (10.0, 14.0)},
    },
    "iec60947_ac": {
        "standard": "IEC/EN 60947-2",
        "current_type": "AC",
        "instantaneous_max_s": 0.01,
        "thermal_overload_protection": True,
        "curves": {
            "B": (3.2, 4.8), "C": (6.4, 9.6), "D": (9.6, 14.4),
            "Z": (2.4, 3.6), "K": (9.6, 14.4),
        },
    },
    "iec60947_ma": {
        "standard": "IEC/EN 60947-2",
        "current_type": "AC",
        "instantaneous_max_s": 0.01,
        "thermal_overload_protection": False,
        "curves": {"MA": (9.6, 14.4)},
    },
    "iec60947_dc": {
        "standard": "IEC/EN 60947-2",
        "current_type": "DC",
        "instantaneous_max_s": 0.01,
        "thermal_overload_protection": True,
        "curves": {
            "B": (4.56, 6.84), "C": (9.04, 13.56), "D": (13.6, 20.4),
            "Z": (3.36, 5.04), "K": (13.6, 20.4),
        },
    },
}


def analyze_tripping_curve(
    breaker_curve_profile,
    breaker_curve,
    rated_current_a,
    fault_current_ka,
    design_fault_duration_s,
    current_type="AC",
):
    requested_profile = str(breaker_curve_profile or "").strip().lower()
    expected_current = str(current_type or "AC").strip().upper()

    profile = TRIPPING_CURVE_PROFILES.get(requested_profile)
    if profile is None or profile["current_type"] != expected_current:
        requested_profile = "iec60947_dc" if expected_current == "DC" else "iec60898_ac"
        profile = TRIPPING_CURVE_PROFILES[requested_profile]

    curve_key = str(breaker_curve or "C").strip().upper()
    if curve_key not in profile["curves"]:
        curve_key = next(iter(profile["curves"]))

    multiple_min, multiple_max = profile["curves"][curve_key]
    rated = float(rated_current_a or 0)
    fault_a = float(fault_current_ka or 0) * 1000.0
    design_duration = float(design_fault_duration_s or 0)

    result = {
        "profile": requested_profile,
        "standard": profile["standard"],
        "current_type": profile["current_type"],
        "curve": curve_key,
        "multiple_min": multiple_min,
        "multiple_max": multiple_max,
        "instantaneous_reference_max_s": profile["instantaneous_max_s"],
        "thermal_overload_protection": profile["thermal_overload_protection"],
        "design_fault_duration_s": design_duration,
        "manufacturer_data_required_for_final_validation": True,
    }

    if rated <= 0:
        result.update({
            "status": "WAITING_FOR_RATED_CURRENT",
            "magnetic_possible": None,
            "magnetic_guaranteed": None,
        })
        return result

    ratio = fault_a / rated
    possible = ratio >= multiple_min
    guaranteed = ratio >= multiple_max
    above_tcc_precision_range = ratio > 20.0

    if guaranteed:
        status = "MAGNETIC_TRIP_GUARANTEED"
    elif possible:
        status = "MAGNETIC_TOLERANCE_ZONE"
    else:
        status = "MAGNETIC_TRIP_NOT_GUARANTEED"

    if above_tcc_precision_range:
        duration_assessment = "USE_I2T_AND_CURRENT_LIMITING_DATA"
    elif guaranteed and design_duration >= profile["instantaneous_max_s"]:
        duration_assessment = "DESIGN_DURATION_CONSERVATIVE_VS_MAGNETIC_REFERENCE"
    elif guaranteed:
        duration_assessment = "DURATION_BELOW_REFERENCE_REQUIRES_MANUFACTURER_CONFIRMATION"
    else:
        duration_assessment = "FULL_TIME_CURRENT_CURVE_CHECK_REQUIRED"

    result.update({
        "rated_current_a": round(rated, 3),
        "fault_current_a": round(fault_a, 3),
        "fault_current_multiple_in": round(ratio, 3),
        "magnetic_threshold_min_a": round(multiple_min * rated, 3),
        "magnetic_threshold_max_a": round(multiple_max * rated, 3),
        "magnetic_possible": possible,
        "magnetic_guaranteed": guaranteed,
        "above_20_in": above_tcc_precision_range,
        "status": status,
        "duration_assessment": duration_assessment,
    })
    return result


def select_protection_device(required_current_a, corrected_ampacity_total_a, fault_current_ka, icu_margin=1.10):
    selected_in = None

    for rating in STANDARD_BREAKER_RATINGS_A:
        if rating >= required_current_a and rating <= corrected_ampacity_total_a:
            selected_in = rating
            break

    required_icu = float(fault_current_ka or 0) * float(icu_margin or 1)

    selected_icu = None
    for icu in STANDARD_BREAKING_CAPACITIES_KA:
        if icu >= required_icu:
            selected_icu = icu
            break

    # Cohérence type appareil :
    # - MCB limité aux petits calibres et pouvoirs de coupure raisonnables.
    # - Si Icu élevé, basculer MCCB même pour petit courant.
    if selected_in is None:
        protection_type = None
    elif selected_in <= 125 and selected_icu is not None and selected_icu <= 25:
        protection_type = "MCB"
    elif selected_in <= 1600:
        protection_type = "MCCB"
    else:
        protection_type = "ACB"

    compliant = selected_in is not None and selected_icu is not None

    return {
        "protection_type": protection_type,
        "rated_current_a": selected_in,
        "breaking_capacity_ka": selected_icu,
        "required_breaking_capacity_ka": round(required_icu, 3),
        "rule": "Ib <= In <= Iz and Icu >= Icc at protection installation point",
        "ib_le_in": selected_in is not None and required_current_a <= selected_in,
        "in_le_iz": selected_in is not None and selected_in <= corrected_ampacity_total_a,
        "icu_ge_ik": selected_icu is not None and selected_icu >= required_icu,
        "compliant": compliant,
    }





def engineering_score(
    parallel_count,
    section_mm2,
    total_copper_mm2,
    required_current_a=None,
    corrected_ampacity_total_a=None,
    voltage_drop_percent=None,
    max_voltage_drop_percent=5,
):
    """
    Optimiseur générique high-level.

    Objectif :
    - conformité d'abord ;
    - constructibilité terrain ;
    - éviter les très grosses sections seules ;
    - éviter trop de câbles en parallèle ;
    - viser une marge thermique raisonnable ;
    - éviter le surdimensionnement inutile ;
    - coût cuivre en dernier.
    """

    pc = max(1, int(parallel_count or 1))
    sec = float(section_mm2 or 0)
    copper = float(total_copper_mm2 or sec * pc)

    ib = float(required_current_a or 0)
    iz = float(corrected_ampacity_total_a or 0)
    du = float(voltage_drop_percent or 0)
    du_limit = float(max_voltage_drop_percent or 5)

    score = 0.0

    # 1) Constructibilité : nombre de câbles en parallèle
    if pc == 1:
        score += 0
    elif pc == 2:
        score += 12
    elif pc == 3:
        score += 32
    else:
        score += 60 + (pc - 4) * 15

    # 2) Pénalité très grosses sections unitaires
    if sec <= 240:
        score += 0
    elif sec <= 300:
        score += 8
    elif sec <= 400:
        score += 22
    elif sec <= 500:
        score += 42
    elif sec <= 630:
        score += 65
    else:
        score += 95

    # 3) Pénalité petites sections en parallèle
    if pc > 1 and sec < 70:
        score += 80
    elif pc > 1 and sec < 95:
        score += 35

    # 4) Marge thermique cible : idéal entre 15 % et 35 %
    if ib > 0 and iz > 0:
        margin = (iz - ib) / ib

        if margin < 0:
            score += 10000
        elif margin < 0.10:
            score += 45
        elif margin <= 0.35:
            score += 0
        elif margin <= 0.70:
            score += 15
        elif margin <= 1.20:
            score += 35
        else:
            score += 70
    else:
        margin = None

    # 5) Chute de tension : éviter trop proche limite et éviter surdimensionnement absurde
    if du_limit > 0:
        du_ratio = du / du_limit

        if du_ratio > 1:
            score += 10000
        elif du_ratio > 0.85:
            score += 30
        elif 0.30 <= du_ratio <= 0.75:
            score += 0
        elif du_ratio < 0.10:
            score += 20
        else:
            score += 8

    # 6) Cuivre : coût matière en dernier
    score += copper * 0.10

    return round(score, 3)


def determine_dominant_constraint(option):
    margins = {}

    try:
        margins["ampacity"] = (
            option["corrected_ampacity_total_a"]
            - option["required_current_a"]
        ) / option["required_current_a"]

        vd_limit = float(option.get("max_voltage_drop_percent", 5.0) or 5.0)

        margins["voltage_drop"] = (
            vd_limit - option["voltage_drop_percent"]
        ) / vd_limit

        margins["short_circuit"] = (
            option["short_circuit_withstand_ka"]
            - option["fault_current_ka"]
        ) / option["fault_current_ka"]

        dominant = min(
            margins,
            key=margins.get
        )

        mapping = {
            "ampacity": "THERMAL_AMPACITY_LIMIT",
            "voltage_drop": "VOLTAGE_DROP_LIMIT",
            "short_circuit": "SHORT_CIRCUIT_LIMIT",
        }

        return {
            "dominant_constraint": mapping[dominant],
            "constraint_margins": {
                k: round(v, 3)
                for k, v in margins.items()
            }
        }

    except Exception:
        return {
            "dominant_constraint": "UNDETERMINED",
            "constraint_margins": {}
        }





def determine_functional_sizing_driver(option):
    reasons = []

    if option["voltage_drop_percent"] >= 0.80 * 5.0:
        reasons.append("VOLTAGE_DROP_SIGNIFICANT")

    if option["corrected_ampacity_total_a"] <= 1.25 * option["required_current_a"]:
        reasons.append("AMPACITY_SIGNIFICANT")

    if option["short_circuit_withstand_ka"] <= 1.25 * option["fault_current_ka"]:
        reasons.append("SHORT_CIRCUIT_SIGNIFICANT")

    if not reasons:
        reasons.append("BALANCED_ENGINEERING_MARGIN")

    return reasons



def build_comparative_analysis(compliant_options):
    if not compliant_options:
        return {
            "status": "NO_COMPLIANT_OPTION",
            "message": "Aucune option conforme disponible pour comparaison.",
            "top_options": [],
        }

    top = compliant_options[:8]

    analysis = []
    for option in top:
        iz_margin_percent = (
            (option["corrected_ampacity_total_a"] - option["required_current_a"])
            / option["required_current_a"]
            * 100
        )

        vd_margin_percent = (
            option["voltage_drop_percent"]
        )

        analysis.append({
            "solution": option["solution_label"],
            "parallel_count": option["parallel_count"],
            "section_mm2": option["section_mm2"],
            "equivalent_section_mm2": option["equivalent_section_mm2"],
            "iz_total_a": option["corrected_ampacity_total_a"],
            "required_current_a": option["required_current_a"],
            "iz_margin_percent": round(iz_margin_percent, 2),
            "voltage_drop_percent": vd_margin_percent,
            "short_circuit_withstand_ka": option["short_circuit_withstand_ka"],
            "engineering_score": option["optimization_score"],
            "interpretation": (
                "Option optimisÃ©e recommandÃ©e"
                if option == top[0]
                else "Option conforme alternative"
            ),
        })

    return {
        "status": "COMPARISON_AVAILABLE",
        "recommended_solution": analysis[0],
        "top_options": analysis,
        "engineering_note": (
            "La solution retenue est choisie par compromis entre conformitÃ©, "
            "nombre de cables parallÃ¨les, section industrielle et rÃ©alisme de pose."
        ),
    }


def build_recommendations(selected, global_factor):
    recommendations = []

    if selected:
        recommendations.append(
            "Solution cable conforme trouvÃ©e avec validation ampacitÃ©, chute de tension et tenue thermique court-circuit."
        )

        if selected["parallel_count"] > 1:
            recommendations.append(
                "CÃ¢bles en parallÃ¨le : verifier mÃªme section, mÃªme longueur, mÃªme parcours, mÃªme mode de pose et raccordement Ã©quilibrÃ©."
            )
    else:
        recommendations.append(
            "Aucune solution conforme dans les limites testÃ©es. Ã‰tudier busbar, section superieure constructeur, rÃ©duction groupement, ventilation ou modification du mode de pose."
        )

    if global_factor < 0.75:
        recommendations.append(
            "DÃ©classement global severe : verifier temperature, groupement, ventilation et mÃ©thode de pose rÃ©elle."
        )

    recommendations.append(
        "Validation finale Ã  confirmer avec tables IEC/NF applicables, fiches constructeur et contraintes rÃ©elles du chantier."
    )

    return recommendations


def run_premium_cable_sizing(
    input_mode="kw",
    power_kw=None,
    power_kva=None,
    current_a=None,
    voltage_v=400,
    power_factor=None,
    system_type="three_phase",
    current_type="AC",
    conductor_material="copper",
    insulation_type="xlpe",
    installation_method="perforated_tray",
    ambient_temperature_c=30,
    grouped_circuits=1,
    buried_spacing="touching",
    buried_layers=1,
    soil_nature="normal",
    soil_temperature_c=20,
    cable_length_m=10,
    max_voltage_drop_percent=5,
    fault_current_ka=10,
    transformer_kva=None,
    transformer_uk_percent=None,
    transformer_voltage_v=None,
    transformer_copper_losses_w=None,
    upstream_network_scc_mva=None,
    upstream_cable_length_m=0,
    upstream_cable_section_mm2=240,
    upstream_cable_material="copper",
    upstream_parallel_count=1,
    fault_duration_s=1,
    breaker_curve_profile="iec60898_ac",
    breaker_curve="C",
    protection_rated_current_a=None,
    protection_type_request="auto",
    earthing_system="TN-S",
    load_type="standard",
    environment="industrial",
    thdi_percent=0,
    future_margin_percent=20,
    efficiency=None,
    parallel_cables=1,
):
    ib = calculate_design_current(
        input_mode=input_mode,
        power_kw=power_kw,
        power_kva=power_kva,
        current_a=current_a,
        voltage_v=voltage_v,
        power_factor=power_factor,
        system_type=system_type,
        current_type=current_type,
        efficiency=efficiency,
    )

    apparent_power_kva = calculate_apparent_power_kva(
        input_mode=input_mode,
        power_kw=power_kw,
        power_kva=power_kva,
        power_factor=power_factor,
        current_a=ib,
        voltage_v=voltage_v,
        system_type=system_type,
        current_type=current_type,
    )

    if normalize(input_mode) == "kva" and power_kva is not None and power_factor:
        derived_power_kw = round(float(power_kva) * float(power_factor), 2)
    elif normalize(input_mode) == "kw" and power_kw is not None:
        derived_power_kw = round(float(power_kw), 2)
    elif normalize(input_mode) in ["useful_kw", "motor_kw", "puissance_utile"] and power_kw is not None:
        derived_power_kw = round(float(power_kw) / float(efficiency or 1), 2)
    else:
        derived_power_kw = None

    required_current = ib * (1 + future_margin_percent / 100)

    # =========================================================
    # ICC AMONT EFFECTIF
    # Mode manuel : fault_current_ka fourni par utilisateur.
    # Mode automatique A48 : reseau amont + transformateur + liaison amont.
    # =========================================================
    effective_icc_amont_ka = fault_current_ka
    icc_amont_calculation = {
        "mode": "manual",
        "icc_amont_ka": fault_current_ka,
        "source": "User input fault_current_ka",
    }

    if transformer_kva is not None and transformer_uk_percent is not None and normalize(current_type) != "dc":
        try:
            components = []

            if upstream_network_scc_mva is not None:
                components.append(
                    upstream_network_impedance(
                        skq_kva=float(upstream_network_scc_mva) * 1000,
                        un_v=float(voltage_v),
                        m_factor=1.05,
                    )
                )

            trafo_voltage = transformer_voltage_v or voltage_v
            trafo_losses = transformer_copper_losses_w if transformer_copper_losses_w is not None else 0.0

            components.append(
                transformer_impedance(
                    s_kva=float(transformer_kva),
                    u_v=float(trafo_voltage),
                    ucc_percent=float(transformer_uk_percent),
                    pcu_w=float(trafo_losses),
                )
            )

            if float(upstream_cable_length_m or 0) > 0:
                components.append(
                    schneider_cable_impedance(
                        length_m=float(upstream_cable_length_m),
                        section_mm2=float(upstream_cable_section_mm2),
                        material=upstream_cable_material,
                        parallel_per_phase=int(upstream_parallel_count or 1),
                    )
                )

            icc_amont_calculation = calculate_icc_from_components(
                components=components,
                un_v=float(voltage_v),
                m_factor=1.05,
                c_factor=1.05,
            )
            icc_amont_calculation["mode"] = "automatic_schneider_a48"
            effective_icc_amont_ka = icc_amont_calculation["icc_max_ka"]

        except Exception as exc:
            icc_amont_calculation = {
                "mode": "automatic_schneider_a48_error_fallback_manual",
                "error": str(exc),
                "icc_amont_ka": fault_current_ka,
                "source": "Fallback to user input fault_current_ka",
            }
            effective_icc_amont_ka = fault_current_ka

    buried_methods = {
        "buried",
        "underground",
        "direct_buried",
        "buried_conduit",
        "underground_conduit",
        "in_conduits",
        "in_conduit",
        "conduit",
        "conduits",
        "duct",
        "ducts",
        "fourreau",
        "fourreaux",
        "duct_bank",
        "conduit_buried",
        "fourreau",
    }

    installation_method_key = str(installation_method or "").strip().lower()
    is_buried_installation = installation_method_key in buried_methods

    if is_buried_installation:

        schneider_k = schneider_buried_k_final(
            installation_method=installation_method,
            buried_spacing=buried_spacing,
            buried_circuits=grouped_circuits,
            buried_layers=buried_layers,
            soil_nature=soil_nature,
            soil_temperature_c=soil_temperature_c,
            insulation_type=insulation_type,
            third_harmonic_percent=thdi_percent,
            cables_per_phase=parallel_cables,
            symmetry_respected=True,
        )

    else:

        schneider_k = schneider_non_buried_k_final(
            installation_method=installation_method,
            grouped_circuits=grouped_circuits,
            layers=locals().get("layers", 1),
            ambient_temperature_c=ambient_temperature_c,
            insulation_type=insulation_type,
            third_harmonic_percent=thdi_percent,
            cables_per_phase=parallel_cables,
            symmetry_respected=True,
        )

    global_factor = schneider_k["K_final"]
    loaded_conductors = int(locals().get("loaded_conductors", 3) or 3)

    base_ampacity_table = schneider_ampacity_table(
        is_buried=is_buried_installation,
        selection_letter=schneider_k.get("selection_letter"),
        conductor_material=conductor_material,
        insulation_type=insulation_type,
        loaded_conductors=loaded_conductors,
    )

    factors = {
        "selection_letter": schneider_k.get("selection_letter"),
        "K1": schneider_k.get("K1"),
        "K2": schneider_k.get("K2"),
        "K3": schneider_k.get("K3"),
        "K4": schneider_k.get("K4"),
        "K5": schneider_k.get("K5"),
        "K6": schneider_k.get("K6"),
        "K7": schneider_k.get("K7"),
        "Kn": schneider_k.get("Kn"),
        "Ks": schneider_k.get("Ks"),
        "formula": schneider_k.get("formula"),
        "status": schneider_k.get("status"),
    }


    evaluated_options = []
    compliant_options = []

    # Le nombre de câbles en parallèle est une contrainte technicien.
    # Le moteur ne doit pas inventer 3 ou 4 câbles si l'utilisateur a limité à 1 ou 2.
    max_parallel = max(1, int(parallel_cables or 1))

    for parallel_count in range(1, max_parallel + 1):
        for section in STANDARD_SECTIONS_mm2:
            base_ampacity = base_ampacity_table.get(section, 0)
            corrected_one = base_ampacity * global_factor
            corrected_total = corrected_one * parallel_count

            vd = calculate_voltage_drop(
                current=required_current,
                voltage=voltage_v,
                length_m=cable_length_m,
                section_mm2=section,
                material=conductor_material,
                power_factor=power_factor or 1,
                phase="three" if system_type == "three_phase" else "single",
                cable_type="multicore",
                insulation=insulation_type,
                current_type=current_type,
                parallel_cables=parallel_count,
            )

            thermal_fault_current_ka = fault_current_ka
            candidate_schneider_icc = None

            if normalize(current_type) != "dc":
                try:
                    candidate_schneider_icc = estimate_icc_aval_a50(
                        icc_amont_ka=effective_icc_amont_ka,
                        material=conductor_material,
                        section=section,
                        length_m=cable_length_m,
                        network_type="three_phase_400v",
                    )
                    thermal_fault_current_ka = candidate_schneider_icc.get("icc_aval_ka", fault_current_ka)
                except Exception:
                    thermal_fault_current_ka = fault_current_ka

            protection = select_protection_device(
                required_current_a=required_current,
                corrected_ampacity_total_a=corrected_total,
                fault_current_ka=effective_icc_amont_ka,
            )


            curve_analysis_current_a = protection_rated_current_a or protection.get("rated_current_a")

            curve_analysis = analyze_tripping_curve(

                breaker_curve_profile=breaker_curve_profile,

                breaker_curve=breaker_curve,

                rated_current_a=curve_analysis_current_a,

                fault_current_ka=thermal_fault_current_ka,

                design_fault_duration_s=fault_duration_s,

                current_type=current_type,

            )

            requested_type = str(protection_type_request or "auto").upper()

            protection["requested_protection_type"] = requested_type

            protection["requested_type_matches_auto"] = (

                True if requested_type in ["", "AUTO"]

                else requested_type == str(protection.get("protection_type") or "").upper()

            )

            protection["curve_analysis"] = curve_analysis

            effective_fault_duration_s = estimate_fault_clearing_time_s(
                protection_type=protection.get("protection_type"),
                rated_current_a=protection.get("rated_current_a"),
                fault_current_ka=thermal_fault_current_ka,
                default_duration_s=fault_duration_s,
            )

            sc_ka = short_circuit_withstand_ka(
                section_mm2=section,
                parallel_count=parallel_count,
                material=conductor_material,
                insulation=insulation_type,
                fault_duration_s=effective_fault_duration_s,
            )

            if normalize(current_type) == "dc":
                protection["protection_type"] = "DC_BREAKER_OR_FUSE"
                protection["breaking_capacity_ka"] = None
                protection["required_breaking_capacity_ka"] = fault_current_ka
                protection["rule"] = "DC protection requires manufacturer DC breaker/fuse data. AC Icu table is not applicable."
                protection["icu_ge_ik"] = None
                protection["compliant"] = False

            ampacity_margin_ratio = (
                corrected_total / required_current if required_current > 0 else 0
            )
            voltage_drop_usage_ratio = (
                vd["voltage_drop_percent"] / max_voltage_drop_percent
                if max_voltage_drop_percent > 0 else 1
            )

            checks = {
                "ampacity_ok": corrected_total >= required_current,
                "ampacity_comfort_ok": ampacity_margin_ratio >= 1.10,
                "voltage_drop_ok": vd["voltage_drop_percent"] <= max_voltage_drop_percent,
                "voltage_drop_comfort_ok": voltage_drop_usage_ratio <= 0.90,
                "short_circuit_ok": True,
                "protection_ok": protection["compliant"],
            }

            rejection_reasons = []

            # Engineering constructability rules:
            # - Do not use parallel small conductors for ordinary feeders.
            # - Parallel conductors are reserved for high-current / large-section applications.
            if parallel_count > 1 and section < 50:
                rejection_reasons.append(
                    "Parallel small-section conductors rejected by constructability rule"
                )

            if required_current <= 125 and parallel_count > 1:
                rejection_reasons.append(
                    "Parallel conductors rejected for small feeder <= 125 A"
                )
            if not checks["ampacity_ok"]:
                rejection_reasons.append("Iz corrige total insuffisant")
            if not checks["voltage_drop_ok"]:
                rejection_reasons.append("Chute de tension superieure Ã  la limite")
            # Schneider A51 : validation thermique cable/protection par I²t constructeur.
            # Sans courbe constructeur, on ne rejette pas la section uniquement par kA instantane.
            if not checks["protection_ok"]:
                rejection_reasons.append("Protection non compatible avec IB, Iz ou Ik")

            dominant_constraint_data = determine_dominant_constraint({
                "corrected_ampacity_total_a": corrected_total,
                "required_current_a": required_current,
                "voltage_drop_percent": vd["voltage_drop_percent"],
                "short_circuit_withstand_ka": sc_ka,
                "effective_fault_duration_s": effective_fault_duration_s,
                "fault_current_ka": thermal_fault_current_ka,
            })

            option = {
                "parallel_count": parallel_count,
                "section_mm2": section,
                "solution_label": f"{parallel_count} x {section} mm2",
                "equivalent_section_mm2": section * parallel_count,
                "base_ampacity_a": round(base_ampacity, 2),
                "corrected_ampacity_one_cable_a": round(corrected_one, 2),
                "corrected_ampacity_total_a": round(corrected_total, 2),
                "required_current_a": round(required_current, 2),
                "current_per_cable_a": round(required_current / parallel_count, 2),
                "voltage_drop_percent": vd["voltage_drop_percent"],
                "voltage_drop_usage_percent": round(voltage_drop_usage_ratio * 100, 2),
                "ampacity_margin_ratio": round(ampacity_margin_ratio, 3),
                "ampacity_margin_percent": round((ampacity_margin_ratio - 1) * 100, 2),
                "voltage_drop_details": vd,
                "short_circuit_withstand_ka": sc_ka,
                "effective_fault_duration_s": effective_fault_duration_s,
                "fault_current_ka": fault_current_ka,
                "protection_fault_current_ka": effective_icc_amont_ka,
                "thermal_fault_current_ka": thermal_fault_current_ka,
                "cable_thermal_fault_current_ka": thermal_fault_current_ka,
                "candidate_schneider_icc": candidate_schneider_icc,
                "protection": protection,
                "checks": checks,
                "rejection_reasons": rejection_reasons,
                "compliant": all([
                    checks["ampacity_ok"],
                    checks["voltage_drop_ok"],
                    checks["short_circuit_ok"],
                    checks["protection_ok"],
                ]) and len(rejection_reasons) == 0,
                
"dominant_constraint": dominant_constraint_data["dominant_constraint"],
                "functional_sizing_drivers": determine_functional_sizing_driver({
                    "corrected_ampacity_total_a": corrected_total,
                    "required_current_a": required_current,
                    "voltage_drop_percent": vd["voltage_drop_percent"],
                    "short_circuit_withstand_ka": sc_ka,
                    "fault_current_ka": thermal_fault_current_ka,
                }),
                "constraint_margins": dominant_constraint_data["constraint_margins"],

                "optimization_score": engineering_score(
                    parallel_count=parallel_count,
                    section_mm2=section,
                    total_copper_mm2=section * parallel_count,
                    required_current_a=required_current,
                    corrected_ampacity_total_a=corrected_total,
                    voltage_drop_percent=vd["voltage_drop_percent"],
                    max_voltage_drop_percent=max_voltage_drop_percent,
                ),
            }

            evaluated_options.append(option)

            if option["compliant"]:
                compliant_options.append(option)

    # Sélection normative principale :
    # retenir la plus petite section conforme aux critères IEC/Schneider.
    # Les options supérieures restent disponibles en alternatives terrain.
    compliant_options = sorted(
        compliant_options,
        key=lambda item: (
            item.get("equivalent_section_mm2", 999999),
            item.get("parallel_count", 99),
            item.get("section_mm2", 999999),
            item.get("optimization_score", 999999),
        )
    )

    selected = compliant_options[0] if compliant_options else None

    schneider_icc = None
    schneider_breaking_capacity_check = None

    if selected and normalize(current_type) != "dc":
        try:
            schneider_icc = estimate_icc_aval_a50(
                icc_amont_ka=effective_icc_amont_ka,
                material=conductor_material,
                section=selected["section_mm2"],
                length_m=cable_length_m,
                network_type="three_phase_400v",
            )

            selected_breaking_capacity = (
                selected.get("protection", {}).get("breaking_capacity_ka")
                or selected.get("breaking_capacity_ka")
                or selected.get("breaker_breaking_capacity_ka")
            )

            if selected_breaking_capacity is not None:
                schneider_breaking_capacity_check = validate_breaking_capacity(
                    icc_ka=schneider_icc["icc_aval_ka"],
                    breaking_capacity_ka=selected_breaking_capacity,
                )

        except Exception as exc:
            schneider_icc = {
                "method": "SCHNEIDER_A50_TABLE",
                "status": "ERROR",
                "error": str(exc),
            }


    engineering_alerts = []

    if normalize(current_type) == "dc":
        engineering_alerts.append(
            "Calcul DC : la table Schneider A50 AC 400 V n'est pas appliquee. Utiliser un module DC dedie pour batteries, UPS ou distribution continue."
        )

    if normalize(input_mode) == "kva" and power_factor is not None:
        engineering_alerts.append(
            "Mode kVA : le facteur de puissance ne modifie pas Ib. Il sert uniquement a estimer la puissance active derivee P = S x cosphi."
        )

    if normalize(input_mode) == "kva" and power_factor is not None:
        engineering_alerts.append(
            "Mode kVA : le facteur de puissance ne modifie pas Ib. Il sert uniquement a estimer la puissance active derivee P = S x cosphi."
        )

    if normalize(input_mode) == "kva" and power_kw is not None:
        engineering_alerts.append(
            "Mode kVA actif : la puissance active saisie est ignoree pour le calcul du courant. Utiliser S(kVA)/(sqrt(3)*U) en triphase."
        )

    if selected and schneider_icc and schneider_icc.get("icc_aval_ka") is not None:
        try:
            if float(schneider_icc["icc_aval_ka"]) < float(effective_icc_amont_ka) * 0.25:
                engineering_alerts.append(
                    "Info : Icc aval Schneider inferieur a Icc amont, comportement normal apres impedance du cable. Verifier uniquement si le point de calcul est mal place."
                )
        except Exception:
            pass

    if selected and selected.get("protection"):
        protection = selected.get("protection", {})
        if protection.get("breaking_capacity_ka") is not None:
            if float(protection.get("breaking_capacity_ka")) < float(effective_icc_amont_ka):
                engineering_alerts.append(
                    "Pouvoir de coupure protection inferieur a l'Icc amont saisi : verifier le point d'installation de la protection."
                )

    return {
        "status": "COMPLIANT" if selected else "NON_COMPLIANT",
        "current": ib,
        "design_current_a": ib,
        "apparent_power_kva": apparent_power_kva,
        "derived_power_kw": derived_power_kw,
        "engineering_alerts": list(dict.fromkeys(engineering_alerts)),
        "required_current_with_margin_a": round(required_current, 2),
        "global_correction_factor": round(global_factor, 3),
        "correction_factors": factors,
        "selected_cable": selected,
        "short_circuit_schneider_a50": schneider_icc,
        "icc_amont_input_ka": fault_current_ka,
        "effective_icc_amont_ka": effective_icc_amont_ka,
        "icc_amont_calculation": icc_amont_calculation,
        "breaking_capacity_schneider_check": schneider_breaking_capacity_check,

        "optimized_cable": {
            "compliant": selected is not None,
            "selected": selected,
            "message": (
                "Compliant optimized cable solution selected."
                if selected
                else "No compliant cable solution found."
            ),
            "evaluated_options_count": len(evaluated_options),
            "compliant_options_count": len(compliant_options),
        },
        "evaluated_options_count": len(evaluated_options),
        "evaluated_options": evaluated_options,
        "compliant_options": compliant_options[:20],
        "field_ranked_alternatives": compliant_options[:10],
        "comparative_analysis": build_comparative_analysis(compliant_options),
        "recommendations": build_recommendations(selected, global_factor),
        "calculation_method_notes": {
            "current_calculation": "Ib calcule selon le mode: kW, kVA, courant direct, AC mono, AC tri ou DC.",
            "ampacity": "Iz corrige selon facteurs Schneider/NF C et table ampacite.",
            "voltage_drop": "Chute de tension calculee selon longueur, section, materiau, cosphi et type de reseau.",
            "short_circuit": "Tenue thermique calculee avec S >= Ik*sqrt(t)/k. Le temps t est estime selon protection tant que les courbes constructeur ne sont pas integrees.",
            "protection": "Protection selectionnee avec Ib <= In <= Iz et Icu >= Ik x marge.",
        },
        "references": [
            "IEC 60364-5-52",
            "IEC 60364-5-54",
            "IEC 60949",
            "IEC 60947-2",
            "NF C 15-100",
        ],
        "input_summary": {
            "input_mode": input_mode,
            "power_kw": derived_power_kw if normalize(input_mode) == "kw" else None,
            "power_kva": power_kva if normalize(input_mode) == "kva" else apparent_power_kva,
            "current_a": current_a,
            "voltage_v": voltage_v,
            "system_type": system_type,
            "current_type": current_type,
            "power_factor": power_factor,
            "efficiency": efficiency,
            "conductor_material": conductor_material,
            "insulation_type": insulation_type,
            "installation_method": installation_method,
            "ambient_temperature_c": ambient_temperature_c,
            "grouped_circuits": grouped_circuits,
            "buried_spacing": buried_spacing,
            "buried_layers": buried_layers,
            "soil_nature": soil_nature,
            "soil_temperature_c": soil_temperature_c,
            "cable_length_m": cable_length_m,
            "max_voltage_drop_percent": max_voltage_drop_percent,
            "fault_current_ka": fault_current_ka,
            "effective_icc_amont_ka": effective_icc_amont_ka,
            "icc_amont_mode": icc_amont_calculation.get("mode"),
            "transformer_kva": transformer_kva,
            "transformer_uk_percent": transformer_uk_percent,
            "upstream_network_scc_mva": upstream_network_scc_mva,
            "fault_duration_s": fault_duration_s,
            "breaker_curve_profile": breaker_curve_profile,
            "breaker_curve": breaker_curve,
            "protection_rated_current_a": protection_rated_current_a,
            "protection_type_request": protection_type_request,
            "earthing_system": earthing_system,
            "load_type": load_type,
            "environment": environment,
            "thdi_percent": thdi_percent,
            "future_margin_percent": future_margin_percent,
            "max_parallel_tested": max_parallel,
        },
    }





















