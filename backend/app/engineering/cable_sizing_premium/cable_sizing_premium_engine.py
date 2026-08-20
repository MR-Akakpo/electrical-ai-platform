from app.engineering.short_circuit.schneider_icc_engine import (
    estimate_icc_aval_a50,
    validate_breaking_capacity,
    upstream_network_impedance,
    transformer_impedance,
    cable_impedance as schneider_cable_impedance,
    temperature_corrected_cable_impedance,
    calculate_icc_from_components,
    calculate_icc_min_from_components,
)

import math

from app.services.calculations.cables.voltage_drop import calculate_voltage_drop
from app.engineering.iec_ampacity.iec_ampacity_tables import get_ampacity_table
from app.engineering.standards.schneider_nfc.cable_reference_tables import (
    schneider_non_buried_k_final,
    schneider_buried_k_final,
    schneider_ampacity_table,
)
from app.engineering.protection_engineering import (
    PROTECTION_CURVE_CATALOG,
    analyze_reference_curve,
    build_protection_engineering_result,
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


def protection_decision_status(protection_engineering):
    decision = (protection_engineering or {}).get("decision") or {}
    status = str(decision.get("status") or "").strip().upper()

    if status:
        return status

    legacy = str(
        (protection_engineering or {}).get("overall_status") or ""
    ).strip().upper()

    mapping = {
        "VERIFIED": "VERIFIED",
        "COMPLIANT": "VERIFIED",
        "NON_COMPLIANT": "NON_COMPLIANT",
        "INSUFFICIENT_DATA": "INSUFFICIENT_DATA",
        "MANUFACTURER_DATA_REQUIRED": "MANUFACTURER_DATA_REQUIRED",
        "COMPLIANT_WITH_MANUFACTURER_CONFIRMATION": "MANUFACTURER_DATA_REQUIRED",
        "ENGINEERING_REVIEW_REQUIRED": "ENGINEERING_REVIEW_REQUIRED",
        "OUT_OF_MODELED_LV_SCOPE": "OUT_OF_SCOPE",
    }

    return mapping.get(legacy, "NOT_VERIFIED")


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


# The cable adiabatic check always uses the explicit design fault duration.
# No generic clearing-time estimate is injected into the thermal calculation.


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
# Strict compatibility facade. Production selection is automatic
# and is performed by protection_engineering.engine.
# =========================================================
TRIPPING_CURVE_PROFILES = {
    profile_key: {
        "standard": profile["standard"],
        "current_type": profile["current_type"],
        "instantaneous_max_s": profile["instantaneous_reference_max_s"],
        "thermal_overload_protection": profile["thermal_overload_protection"],
        "curves": {
            curve_key: (curve["min"], curve["max"])
            for curve_key, curve in profile["curves"].items()
        },
    }
    for profile_key, profile in PROTECTION_CURVE_CATALOG.items()
}


def analyze_tripping_curve(
    breaker_curve_profile,
    breaker_curve,
    rated_current_a,
    fault_current_ka,
    design_fault_duration_s,
    current_type="AC",
):
    if not breaker_curve_profile or not breaker_curve:
        raise ValueError("CURVE_PROFILE_AND_CURVE_ARE_REQUIRED")

    return analyze_reference_curve(
        profile_key=str(breaker_curve_profile),
        curve_key=str(breaker_curve),
        rated_current_a=float(rated_current_a),
        fault_current_min_ka=float(fault_current_ka),
        design_fault_duration_s=float(design_fault_duration_s),
        current_type=str(current_type),
    )


def select_protection_device(required_current_a, corrected_ampacity_total_a, fault_current_ka, icu_margin=1.10):
    selected_in = None

    for rating in STANDARD_BREAKER_RATINGS_A:
        if rating >= required_current_a and rating <= corrected_ampacity_total_a:
            selected_in = rating
            break

    fault_current_at_installation_ka = float(
        fault_current_ka or 0
    )
    icu_design_margin_factor = float(icu_margin or 1)
    required_icu = (
        fault_current_at_installation_ka
        * icu_design_margin_factor
    )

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
        "prospective_fault_current_at_installation_ka": round(
            fault_current_at_installation_ka,
            3,
        ),
        "icu_design_margin_factor": round(
            icu_design_margin_factor,
            6,
        ),
        "required_breaking_capacity_ka": round(required_icu, 3),
        "rule": (
            "Ib <= In <= Iz; Icu >= prospective Icc at the "
            "protection installation point. Device selection applies "
            "the declared Icu design margin."
        ),
        "ib_le_in": selected_in is not None and required_current_a <= selected_in,
        "in_le_iz": selected_in is not None and selected_in <= corrected_ampacity_total_a,
        "icu_ge_ik": selected_icu is not None and selected_icu >= required_icu,
        "compliant": compliant,
    }


def infer_h17_conductor_temperature_c(insulation_type, declared_temperature_c=None):
    if declared_temperature_c is not None:
        temperature = float(declared_temperature_c)
        if not math.isfinite(temperature) or temperature < 20:
            raise ValueError(
                "short_circuit_conductor_temperature_c must be finite and >= 20"
            )
        return {
            "temperature_c": temperature,
            "source": "USER_INPUT",
            "assumption": None,
        }

    insulation = normalize(insulation_type)
    if insulation in ["xlpe", "epr", "hepr"]:
        temperature = 90.0
    else:
        temperature = 70.0

    return {
        "temperature_c": temperature,
        "source": "INFERRED_FROM_INSULATION",
        "assumption": {
            "code": "SHORT_CIRCUIT_CONDUCTOR_TEMPERATURE_INFERRED",
            "field": "short_circuit_conductor_temperature_c",
            "assumed_value": temperature,
            "basis": (
                "H1.7 default based on insulation family: "
                "90°C for XLPE/EPR/HEPR, 70°C otherwise."
            ),
            "effect": (
                "Automatic Icc minimum is calculated but remains "
                "traceable as assumption-based until confirmed by project data."
            ),
        },
    }


def build_h17_icc_min_not_calculated(reason, details=None):
    return {
        "method": "H1.7_A48_MINIMUM_END_OF_CIRCUIT",
        "status": "NOT_CALCULATED",
        "source": None,
        "value_ka": None,
        "icc_min_end_ka": None,
        "a50_used_as_minimum": False,
        "final_trip_proof_available": False,
        "engineering_review_required": True,
        "reason": reason,
        "details": details or {},
    }


def calculate_h17_automatic_icc_min_end(
    *,
    source_components,
    voltage_v,
    current_type,
    system_type,
    upstream_network_scc_mva,
    upstream_network_scc_min_mva,
    cable_length_m,
    section_mm2,
    conductor_material,
    parallel_count,
    insulation_type,
    min_voltage_factor,
    short_circuit_conductor_temperature_c,
):
    if normalize(current_type) == "dc":
        return build_h17_icc_min_not_calculated(
            "DC networks require a dedicated minimum short-circuit model."
        )

    if normalize(system_type) != "three_phase":
        return build_h17_icc_min_not_calculated(
            "H1.7B automatic Icc minimum is limited to three-phase AC radial LV networks."
        )

    if not source_components:
        return build_h17_icc_min_not_calculated(
            "Automatic source components are unavailable. Use auto Icc source mode or provide manual Icc minimum."
        )

    c_min = float(min_voltage_factor)
    if not math.isfinite(c_min) or c_min <= 0 or c_min > 1:
        raise ValueError("min_voltage_factor must satisfy 0 < c_min <= 1")

    temperature_data = infer_h17_conductor_temperature_c(
        insulation_type,
        short_circuit_conductor_temperature_c,
    )

    assumptions = []
    if temperature_data.get("assumption"):
        assumptions.append(temperature_data["assumption"])

    minimum_source_components = []
    upstream_network_replaced = False

    for component in source_components:
        copied = dict(component)
        if copied.get("component") == "upstream_network":
            if upstream_network_scc_min_mva is not None:
                copied = upstream_network_impedance(
                    skq_kva=float(upstream_network_scc_min_mva) * 1000,
                    un_v=float(voltage_v),
                    m_factor=1.0,
                )
                copied["role"] = "minimum_short_circuit_source_impedance"
                copied["source"] = (
                    "H1.7 minimum source impedance from "
                    "declared upstream_network_scc_min_mva"
                )
            else:
                assumptions.append({
                    "code": "UPSTREAM_NETWORK_SCC_MIN_NOT_DECLARED",
                    "field": "upstream_network_scc_min_mva",
                    "assumed_value": upstream_network_scc_mva,
                    "basis": (
                        "Minimum upstream short-circuit power was not declared. "
                        "The declared upstream_network_scc_mva is reused as screening input."
                    ),
                    "effect": (
                        "Icc minimum is calculated with assumptions and requires engineering review."
                    ),
                })
            upstream_network_replaced = True

        if copied.get("component") == "cable":
            factor_data = infer_h17_conductor_temperature_c(
                insulation_type,
                short_circuit_conductor_temperature_c,
            )
            # Source liaison amont: R is also increased for Zmax. X is unchanged.
            hot_equivalent = dict(copied)
            temp_factor = temperature_corrected_cable_impedance(
                length_m=1,
                section_mm2=1,
                material=conductor_material,
                parallel_per_phase=1,
                conductor_temperature_c=factor_data["temperature_c"],
            )["resistance_temperature_factor"]
            hot_equivalent["R_mohm"] = round(
                float(copied.get("R_mohm", 0.0)) * temp_factor,
                6,
            )
            hot_equivalent["component"] = "source_cable_hot_equivalent"
            hot_equivalent["temperature_c"] = factor_data["temperature_c"]
            hot_equivalent["resistance_temperature_factor"] = temp_factor
            copied = hot_equivalent

        minimum_source_components.append(copied)

    if upstream_network_scc_min_mva is not None and not upstream_network_replaced:
        minimum_source_components.insert(
            0,
            upstream_network_impedance(
                skq_kva=float(upstream_network_scc_min_mva) * 1000,
                un_v=float(voltage_v),
                m_factor=1.0,
            ),
        )

    downstream_hot_cable = temperature_corrected_cable_impedance(
        length_m=float(cable_length_m),
        section_mm2=float(section_mm2),
        material=conductor_material,
        parallel_per_phase=int(parallel_count or 1),
        arrangement="unipolar_touching",
        conductor_temperature_c=temperature_data["temperature_c"],
    )

    calculation = calculate_icc_min_from_components(
        [*minimum_source_components, downstream_hot_cable],
        un_v=float(voltage_v),
        c_min_factor=c_min,
    )

    status = "CALCULATED_WITH_ASSUMPTIONS" if assumptions else "CALCULATED"

    return {
        **calculation,
        "method": "H1.7_A48_MINIMUM_END_OF_CIRCUIT",
        "status": status,
        "source": "AUTOMATIC_H1_7_A48_ZMAX",
        "value_ka": calculation["icc_min_ka"],
        "icc_min_end_ka": calculation["icc_min_ka"],
        "a50_used_as_minimum": False,
        "is_minimum_fault_current": True,
        "final_trip_proof_available": status == "CALCULATED",
        "engineering_review_required": bool(assumptions),
        "assumptions": assumptions,
        "temperature_data": temperature_data,
        "minimum_voltage_factor": c_min,
        "downstream_hot_cable": downstream_hot_cable,
        "formula": "Icc_min = c_min * U / (sqrt(3) * Zmax)",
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

    if (option.get("short_circuit_withstand_ka") is not None and option.get("fault_current_ka") is not None and option["short_circuit_withstand_ka"] <= 1.25 * option["fault_current_ka"]):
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
    frequency_hz=50,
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
    icc_source_mode="manual",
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
    source_type="transformer",
    fault_duration_s=None,
    fault_current_min_ka=None,
    icc_min_source_mode="auto",
    upstream_network_scc_min_mva=None,
    min_voltage_factor=0.95,
    short_circuit_conductor_temperature_c=None,
    inrush_current_multiplier=None,
    inrush_duration_ms=None,
    motor_starting_method=None,
    external_overload_protection=None,
    earthing_system="TN-S",
    load_type="standard",
    environment="industrial",
    criticality="standard",
    duty_mode="continuous",
    redundancy="none",
    thdi_percent=0,
    neutral_present=None,
    neutral_oversizing_percent=0,
    arc_flash_risk="not_specified",
    dc_time_constant_ms=None,
    dc_poles_in_series=None,
    dc_grounding="not_specified",
    earth_electrode_resistance_ohm=None,
    manufacturer_product_reference=None,
    trip_unit_settings_complete=None,
    upstream_protection_reference=None,
    upstream_protection_settings_complete=None,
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
    requested_icc_source_mode = normalize(icc_source_mode or "manual")
    requested_icc_min_source_mode = normalize(icc_min_source_mode or "auto")

    if requested_icc_min_source_mode not in {"manual", "auto", "not_calculated"}:
        raise ValueError("icc_min_source_mode must be manual, auto or not_calculated")

    automatic_icc_source_components = []

    if requested_icc_source_mode not in {"manual", "auto"}:
        raise ValueError("icc_source_mode must be manual or auto")

    effective_icc_amont_ka = fault_current_ka
    icc_amont_calculation = {
        "requested_mode": requested_icc_source_mode,
        "mode": "manual",
        "status": "USER_INPUT",
        "icc_amont_ka": fault_current_ka,
        "source": "User input fault_current_ka",
        "fallback_used": False,
    }

    automatic_icc_data_available = (
        transformer_kva is not None
        and transformer_uk_percent is not None
        and normalize(current_type) != "dc"
    )

    if requested_icc_source_mode == "auto" and automatic_icc_data_available:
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

            icc_input_assumptions = []

            if transformer_voltage_v is None:
                trafo_voltage = float(voltage_v)
                icc_input_assumptions.append(
                    {
                        "code": "TRANSFORMER_VOLTAGE_NOT_DECLARED",
                        "field": "transformer_voltage_v",
                        "assumed_value": trafo_voltage,
                        "basis": (
                            "Nominal installation voltage used as a "
                            "screening proxy."
                        ),
                        "effect": (
                            "The A48 result remains calculated but "
                            "requires engineering review before final "
                            "validation."
                        ),
                    }
                )
            else:
                trafo_voltage = float(transformer_voltage_v)

            if transformer_copper_losses_w is None:
                trafo_losses = 0.0
                icc_input_assumptions.append(
                    {
                        "code": "TRANSFORMER_COPPER_LOSSES_NOT_DECLARED",
                        "field": "transformer_copper_losses_w",
                        "assumed_value": 0.0,
                        "basis": (
                            "Transformer resistance set to zero for "
                            "maximum-Icc screening; exact manufacturer "
                            "copper losses remain required."
                        ),
                        "effect": (
                            "The A48 result remains calculated but "
                            "requires engineering review before final "
                            "validation."
                        ),
                    }
                )
            else:
                trafo_losses = float(
                    transformer_copper_losses_w
                )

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

            automatic_icc_source_components = list(components)

            icc_amont_calculation = calculate_icc_from_components(
                components=components,
                un_v=float(voltage_v),
                m_factor=1.05,
                c_factor=1.05,
            )
            icc_amont_calculation["requested_mode"] = requested_icc_source_mode
            icc_amont_calculation["mode"] = "automatic_schneider_a48"
            icc_amont_calculation["status"] = "CALCULATED"
            icc_amont_calculation["fallback_used"] = False
            icc_amont_calculation["assumptions"] = (
                icc_input_assumptions
            )
            icc_amont_calculation["data_quality_status"] = (
                "ASSUMPTION_USED"
                if icc_input_assumptions
                else "DECLARED_INPUTS_COMPLETE"
            )
            icc_amont_calculation[
                "engineering_review_required"
            ] = bool(icc_input_assumptions)
            icc_amont_calculation[
                "final_validation_allowed"
            ] = not bool(icc_input_assumptions)
            effective_icc_amont_ka = icc_amont_calculation["icc_max_ka"]

        except Exception as exc:
            raise ValueError(
                "Automatic Icc calculation failed. "
                "Manual fallback is forbidden. "
                f"Cause: {type(exc).__name__}: {exc}"
            ) from exc

    elif requested_icc_source_mode == "auto":
        missing_auto_data = [
            name
            for name, value in {
                "transformer_kva": transformer_kva,
                "transformer_uk_percent": transformer_uk_percent,
            }.items()
            if value is None
        ]
        raise ValueError(
            "Automatic Icc calculation requires: "
            + ", ".join(missing_auto_data)
            + ". Manual fallback is forbidden."
        )

    if (
        requested_icc_source_mode == "auto"
        and fault_current_min_ka is not None
        and float(fault_current_min_ka) > float(effective_icc_amont_ka)
    ):
        raise ValueError(
            "fault_current_min_ka must be <= the automatically calculated "
            "maximum Icc."
        )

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
    system_type_key = normalize(
        system_type
    )

    current_type_key = normalize(
        current_type
    )

    loaded_conductors = (
        2
        if (
            current_type_key == "dc"
            or system_type_key in {
                "single_phase",
                "single-phase",
                "singlephase",
                "monophase",
                "1ph",
                "single",
                "dc",
            }
        )
        else 3
    )

    raw_ampacity_table = schneider_ampacity_table(
        is_buried=is_buried_installation,
        selection_letter=schneider_k.get("selection_letter"),
        conductor_material=conductor_material,
        insulation_type=insulation_type,
        loaded_conductors=loaded_conductors,
    )

    if not isinstance(raw_ampacity_table, dict):
        raise ValueError(
            "INVALID_AMPACITY_TABLE_TYPE: "
            f"{type(raw_ampacity_table).__name__}"
        )

    base_ampacity_table = {
        float(section): float(ampacity)
        for section, ampacity
        in raw_ampacity_table.items()
    }

    available_sections = sorted(
        base_ampacity_table.keys()
    )

    if not available_sections:
        raise ValueError(
            "EMPTY_AMPACITY_TABLE"
        )

    invalid_ampacity_entries = [
        {
            "section_mm2": section,
            "ampacity_a": base_ampacity_table[section],
        }
        for section in available_sections
        if (
            section <= 0
            or base_ampacity_table[section] <= 0
        )
    ]

    if invalid_ampacity_entries:
        raise ValueError(
            "INVALID_AMPACITY_TABLE_ENTRIES: "
            f"{invalid_ampacity_entries}"
        )

    factors = {
        "ampacity_table_source": (
            "SCHNEIDER_A41_BURIED"
            if is_buried_installation
            else "SCHNEIDER_A39_NON_BURIED"
        ),
        "ampacity_table_is_buried": is_buried_installation,
        "ampacity_table_selection_letter": schneider_k.get(
            "selection_letter"
        ),
        "ampacity_table_conductor_material": normalize(
            conductor_material
        ),
        "ampacity_table_insulation_type": normalize(
            insulation_type
        ),
        "ampacity_table_loaded_conductors": loaded_conductors,
        "ampacity_table_available_sections_mm2": available_sections,
        "ampacity_table_min_section_mm2": min(
            available_sections
        ),
        "ampacity_table_max_section_mm2": max(
            available_sections
        ),
        "ampacity_table_entry_count": len(
            available_sections
        ),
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
        for section in available_sections:
            base_ampacity = base_ampacity_table[section]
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

            thermal_fault_current_ka = effective_icc_amont_ka
            candidate_schneider_icc = None

            a50_applicable = (
                normalize(current_type) != "dc"
                and normalize(system_type) == "three_phase"
                and 380 <= float(voltage_v) <= 415
            )

            if a50_applicable:
                try:
                    candidate_schneider_icc = estimate_icc_aval_a50(
                        icc_amont_ka=effective_icc_amont_ka,
                        material=conductor_material,
                        section=section,
                        length_m=cable_length_m,
                        network_type="three_phase_400v",
                    )
                    candidate_schneider_icc["role"] = (
                        "DOWNSTREAM_PROSPECTIVE_MAXIMUM_SCREENING"
                    )
                    candidate_schneider_icc["is_minimum_fault_current"] = False
                except Exception as exc:
                    candidate_schneider_icc = {
                        "method": "SCHNEIDER_A50_TABLE",
                        "status": "ERROR",
                        "role": "DOWNSTREAM_PROSPECTIVE_MAXIMUM_SCREENING",
                        "is_minimum_fault_current": False,
                        "error": f"{type(exc).__name__}: {exc}",
                    }

            protection = select_protection_device(
                required_current_a=required_current,
                corrected_ampacity_total_a=corrected_total,
                fault_current_ka=effective_icc_amont_ka,
            )


            if normalize(current_type) == "dc":
                protection["protection_type"] = "DC_PROTECTION"
                protection["breaking_capacity_ka"] = None
                protection["required_breaking_capacity_ka"] = effective_icc_amont_ka
                protection["rule"] = "DC protection requires exact voltage, pole arrangement, time constant and manufacturer breaking-capacity data."
                protection["icu_ge_ik"] = None
                protection["compliant"] = protection.get("rated_current_a") is not None

            if fault_current_min_ka is not None:
                effective_fault_current_min_ka = fault_current_min_ka
                candidate_icc_min_end_calculation = {
                    "method": "USER_DECLARED_MINIMUM_FAULT_CURRENT",
                    "status": "MANUAL_DECLARED",
                    "source": "USER_INPUT",
                    "value_ka": fault_current_min_ka,
                    "icc_min_end_ka": fault_current_min_ka,
                    "a50_used_as_minimum": False,
                    "final_trip_proof_available": True,
                    "engineering_review_required": False,
                }
                fault_current_min_source = "USER_INPUT"
            elif requested_icc_min_source_mode == "auto" and requested_icc_source_mode == "auto":
                candidate_icc_min_end_calculation = calculate_h17_automatic_icc_min_end(
                    source_components=automatic_icc_source_components,
                    voltage_v=voltage_v,
                    current_type=current_type,
                    system_type=system_type,
                    upstream_network_scc_mva=upstream_network_scc_mva,
                    upstream_network_scc_min_mva=upstream_network_scc_min_mva,
                    cable_length_m=cable_length_m,
                    section_mm2=section,
                    conductor_material=conductor_material,
                    parallel_count=parallel_count,
                    insulation_type=insulation_type,
                    min_voltage_factor=min_voltage_factor,
                    short_circuit_conductor_temperature_c=short_circuit_conductor_temperature_c,
                )
                effective_fault_current_min_ka = candidate_icc_min_end_calculation.get("value_ka")
                fault_current_min_source = candidate_icc_min_end_calculation.get("source")
            else:
                candidate_icc_min_end_calculation = build_h17_icc_min_not_calculated(
                    "Automatic Icc minimum disabled or incompatible with the selected Icc source mode."
                )
                effective_fault_current_min_ka = None
                fault_current_min_source = None

            fault_duration_value = None
            try:
                fault_duration_value = float(fault_duration_s) if fault_duration_s is not None else None
            except (TypeError, ValueError):
                fault_duration_value = None
            fault_duration_available = fault_duration_value is not None and fault_duration_value > 0

            protection_engineering = build_protection_engineering_result(
                current_type=current_type,
                load_type=load_type,
                selected_protection=protection,
                design_current_a=required_current,
                corrected_ampacity_a=corrected_total,
                fault_current_max_ka=effective_icc_amont_ka,
                fault_current_min_ka=effective_fault_current_min_ka,
                design_fault_duration_s=fault_duration_value,
                inrush_current_multiplier=inrush_current_multiplier,
                inrush_duration_ms=inrush_duration_ms,
                motor_starting_method=motor_starting_method,
                external_overload_protection=external_overload_protection,
                voltage_v=voltage_v,
                system_type=system_type,
                frequency_hz=frequency_hz,
                earthing_system=earthing_system,
                environment=environment,
                source_type=source_type,
                criticality=criticality,
                duty_mode=duty_mode,
                redundancy=redundancy,
                thdi_percent=thdi_percent,
                neutral_present=neutral_present,
                neutral_oversizing_percent=neutral_oversizing_percent,
                arc_flash_risk=arc_flash_risk,
                dc_time_constant_ms=dc_time_constant_ms,
                dc_poles_in_series=dc_poles_in_series,
                dc_grounding=dc_grounding,
                earth_electrode_resistance_ohm=earth_electrode_resistance_ohm,
                manufacturer_product_reference=manufacturer_product_reference,
                trip_unit_settings_complete=trip_unit_settings_complete,
                upstream_protection_reference=upstream_protection_reference,
                upstream_protection_settings_complete=upstream_protection_settings_complete,
                fault_current_max_source=icc_amont_calculation.get("mode"),
                fault_current_min_source=fault_current_min_source,
            )
            protection["protection_engineering"] = protection_engineering
            protection["curve_analysis"] = protection_engineering.get("curve_analysis")

            effective_fault_duration_s = fault_duration_value if fault_duration_available else None

            sc_ka = (
                short_circuit_withstand_ka(
                    section_mm2=section,
                    parallel_count=parallel_count,
                    material=conductor_material,
                    insulation=insulation_type,
                    fault_duration_s=effective_fault_duration_s,
                )
                if effective_fault_duration_s is not None
                else None
            )


            ampacity_margin_ratio = (
                corrected_total / required_current if required_current > 0 else 0
            )
            voltage_drop_usage_ratio = (
                vd["voltage_drop_percent"] / max_voltage_drop_percent
                if max_voltage_drop_percent > 0 else 1
            )

            candidate_protection_status = protection_decision_status(
                protection_engineering
            )

            checks = {
                "ampacity_ok": corrected_total >= required_current,
                "ampacity_comfort_ok": ampacity_margin_ratio >= 1.10,
                "voltage_drop_ok": vd["voltage_drop_percent"] <= max_voltage_drop_percent,
                "voltage_drop_comfort_ok": voltage_drop_usage_ratio <= 0.90,
                "short_circuit_ok": True,
                "short_circuit_status": "NOT_VERIFIED_PHASE_3_REQUIRED",
                "protection_ok": (
                    protection["compliant"]
                    and protection_engineering.get("overall_status") != "NON_COMPLIANT"
                ),
                "protection_decision_status": candidate_protection_status,
                "protection_verified": candidate_protection_status == "VERIFIED",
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
                "fault_current_ka": effective_icc_amont_ka,
                "icc_amont_input_ka": fault_current_ka,
                "protection_fault_current_ka": effective_icc_amont_ka,
                "thermal_fault_current_ka": thermal_fault_current_ka,
                "cable_thermal_fault_current_ka": thermal_fault_current_ka,
                "icc_min_end_ka": effective_fault_current_min_ka,
                "icc_min_end_calculation": candidate_icc_min_end_calculation,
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

    if (
        selected
        and normalize(current_type) != "dc"
        and normalize(system_type) == "three_phase"
        and 380 <= float(voltage_v) <= 415
    ):
        try:
            schneider_icc = estimate_icc_aval_a50(
                icc_amont_ka=effective_icc_amont_ka,
                material=conductor_material,
                section=selected["section_mm2"],
                length_m=cable_length_m,
                network_type="three_phase_400v",
            )
            schneider_icc["role"] = (
                "DOWNSTREAM_PROSPECTIVE_MAXIMUM_SCREENING"
            )
            schneider_icc["is_minimum_fault_current"] = False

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
                "role": "DOWNSTREAM_PROSPECTIVE_MAXIMUM_SCREENING",
                "is_minimum_fault_current": False,
                "error": f"{type(exc).__name__}: {exc}",
            }


    if fault_current_min_ka is not None:
        final_icc_min_end_calculation = {
            "method": "USER_DECLARED_MINIMUM_FAULT_CURRENT",
            "status": "MANUAL_DECLARED",
            "source": "USER_INPUT",
            "value_ka": fault_current_min_ka,
            "icc_min_end_ka": fault_current_min_ka,
            "a50_used_as_minimum": False,
            "final_trip_proof_available": True,
            "engineering_review_required": False,
        }
        final_icc_min_end_ka = fault_current_min_ka
    elif selected and selected.get("icc_min_end_calculation"):
        final_icc_min_end_calculation = selected["icc_min_end_calculation"]
        final_icc_min_end_ka = final_icc_min_end_calculation.get("value_ka")
    else:
        final_icc_min_end_calculation = build_h17_icc_min_not_calculated(
            "No compliant selected cable is available for automatic Icc minimum calculation."
        )
        final_icc_min_end_ka = None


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

    if requested_icc_source_mode == "auto":
        engineering_alerts.append(
            "Icc amont calculée automatiquement à partir des données réseau "
            "et transformateur. La valeur manuelle fault_current_ka n'est "
            "pas utilisée comme secours."
        )

    if final_icc_min_end_calculation.get("status") == "NOT_CALCULATED":
        engineering_alerts.append(
            "Icc minimale en bout de circuit non établie : la table Schneider "
            "A50 fournit une Icc prospective aval et n'est pas utilisée comme "
            "Icc minimale. La preuve de déclenchement reste non vérifiée."
        )
    elif final_icc_min_end_calculation.get("status") == "CALCULATED_WITH_ASSUMPTIONS":
        engineering_alerts.append(
            "Icc minimale en bout calculée automatiquement par H1.7 avec hypothèses tracées. "
            "Une revue ingénieur reste requise avant validation finale de déclenchement."
        )
    elif final_icc_min_end_calculation.get("status") == "CALCULATED":
        engineering_alerts.append(
            "Icc minimale en bout calculée automatiquement par H1.7 selon la formule "
            "Icc_min = c_min × U / (sqrt(3) × Zmax)."
        )

    selected_protection_engineering = (
        selected.get("protection", {}).get("protection_engineering")
        if selected else None
    )
    selected_protection_status = (
        protection_decision_status(selected_protection_engineering)
        if selected else "NON_COMPLIANT"
    )
    cable_status = "COMPLIANT" if selected else "NON_COMPLIANT"
    integrated_status = (
        selected_protection_status
        if selected
        else "NON_COMPLIANT"
    )

    if (
        selected
        and icc_amont_calculation.get("fallback_used") is True
        and integrated_status == "VERIFIED"
    ):
        integrated_status = "NOT_VERIFIED"

    return {
        "status": integrated_status,
        "legacy_cable_status": cable_status,
        "cable_status": cable_status,
        "protection_status": selected_protection_status,
        "decision_summary": {
            "status": integrated_status,
            "cable_status": cable_status,
            "protection_status": selected_protection_status,
            "is_final": integrated_status in {"VERIFIED", "NON_COMPLIANT"},
            "is_compliant": (
                True
                if integrated_status == "VERIFIED"
                else False
                if integrated_status == "NON_COMPLIANT"
                else None
            ),
            "contract_version": "BLOCK4_PROTECTION_CONTRACT_V1",
        },
        "current": ib,
        "design_current_a": ib,
        "apparent_power_kva": apparent_power_kva,
        "derived_power_kw": derived_power_kw,
        "engineering_alerts": list(dict.fromkeys(engineering_alerts)),
        "required_current_with_margin_a": round(required_current, 2),
        "global_correction_factor": round(global_factor, 3),
        "correction_factors": factors,
        "selected_cable": selected,
        "protection_engineering": selected_protection_engineering,
        "short_circuit_schneider_a50": schneider_icc,
        "icc_aval_max_ka": (
            schneider_icc.get("icc_aval_ka")
            if isinstance(schneider_icc, dict)
            and schneider_icc.get("status") != "ERROR"
            else None
        ),
        "icc_min_end_ka": final_icc_min_end_ka,
        "icc_min_end_calculation": final_icc_min_end_calculation,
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
            "short_circuit": "La contrainte thermique indicative du câble utilise conservativement l'Icc maximale amont. Schneider A50 est conservée comme estimation de l'Icc prospective maximale au point aval et n'est jamais assimilée à l'Icc minimale.",
            "protection": "Présélection de protection : Ib <= In <= Iz, pouvoir de coupure sur Icc max et analyse de déclenchement uniquement lorsqu'une Icc min indépendante est disponible. Une décision finale exige les preuves signalées par le Bloc 4.",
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
            "frequency_hz": frequency_hz,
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
            "icc_source_mode": requested_icc_source_mode,
            "fault_current_ka": fault_current_ka,
            "effective_icc_amont_ka": effective_icc_amont_ka,
            "icc_amont_mode": icc_amont_calculation.get("mode"),
            "icc_amont_status": icc_amont_calculation.get("status"),
            "icc_amont_fallback_used": icc_amont_calculation.get("fallback_used"),
            "transformer_kva": transformer_kva,
            "transformer_uk_percent": transformer_uk_percent,
            "upstream_network_scc_mva": upstream_network_scc_mva,
            "source_type": source_type,
            "fault_duration_s": fault_duration_value,
            "fault_current_min_ka": fault_current_min_ka,
            "fault_current_min_status": final_icc_min_end_calculation.get("status"),
            "icc_min_source_mode": requested_icc_min_source_mode,
            "upstream_network_scc_min_mva": upstream_network_scc_min_mva,
            "min_voltage_factor": min_voltage_factor,
            "short_circuit_conductor_temperature_c": short_circuit_conductor_temperature_c,
            "a50_used_as_minimum": False,
            "inrush_current_multiplier": inrush_current_multiplier,
            "inrush_duration_ms": inrush_duration_ms,
            "motor_starting_method": motor_starting_method,
            "external_overload_protection": external_overload_protection,
            "earthing_system": earthing_system,
            "load_type": load_type,
            "environment": environment,
            "criticality": criticality,
            "duty_mode": duty_mode,
            "redundancy": redundancy,
            "thdi_percent": thdi_percent,
            "neutral_present": neutral_present,
            "neutral_oversizing_percent": neutral_oversizing_percent,
            "arc_flash_risk": arc_flash_risk,
            "dc_time_constant_ms": dc_time_constant_ms,
            "dc_poles_in_series": dc_poles_in_series,
            "dc_grounding": dc_grounding,
            "earth_electrode_resistance_ohm": earth_electrode_resistance_ohm,
            "manufacturer_product_reference": manufacturer_product_reference,
            "trip_unit_settings_complete": trip_unit_settings_complete,
            "upstream_protection_reference": upstream_protection_reference,
            "upstream_protection_settings_complete": upstream_protection_settings_complete,
            "future_margin_percent": future_margin_percent,
            "max_parallel_tested": max_parallel,
        },
    }

# BEGIN BLOCK4_H1_8S_SECTION_POLICY_STATUS
# H1.8S V2 — Séparation conformité câble / protection + optimisation marge/parallèles.
try:
    _BLOCK4_H1_8S_ORIGINAL_RUN_PREMIUM_CABLE_SIZING = run_premium_cable_sizing
except NameError:  # pragma: no cover
    _BLOCK4_H1_8S_ORIGINAL_RUN_PREMIUM_CABLE_SIZING = None


def _block4_h18s_selected(result):
    if isinstance(result, dict) and isinstance(result.get("selected_cable"), dict):
        return result.get("selected_cable")
    return {}


def _block4_h18s_float(value, default=None):
    try:
        if value is None:
            return default
        return float(value)
    except Exception:
        return default


def _block4_h18s_int(value, default=None):
    try:
        if value is None:
            return default
        return int(float(value))
    except Exception:
        return default


def _block4_h18s_margin(selected):
    ib = _block4_h18s_float(selected.get("required_current_a"))
    iz = _block4_h18s_float(selected.get("corrected_ampacity_total_a"))
    if not ib or not iz:
        return None
    return (iz - ib) / ib


def _block4_h18s_core_false_checks(selected):
    checks = selected.get("checks") if isinstance(selected, dict) else {}
    if not isinstance(checks, dict):
        return []
    return [k for k, v in checks.items() if k != "protection_verified" and v is False]


def _block4_h18s_policy_warnings(selected):
    warnings = []
    if not isinstance(selected, dict):
        return warnings

    ib = _block4_h18s_float(selected.get("required_current_a"))
    section = _block4_h18s_float(selected.get("section_mm2"))
    parallel = _block4_h18s_float(selected.get("parallel_count"))
    margin = _block4_h18s_margin(selected)

    if parallel and section:
        if parallel > 1 and section < 70:
            warnings.append("Petites sections en parallèle à éviter")
        if parallel >= 4 and section < 95 and ib and ib > 250:
            warnings.append("Trop de petits câbles en parallèle pour forte puissance")
        if parallel == 1 and section >= 500 and ib and ib < 700:
            warnings.append("Grosse section seule évitable")

    if margin is not None and margin < 0.05:
        warnings.append("Marge thermique inférieure à 5 %")

    return warnings


def _block4_h18s_score_result(result):
    selected = _block4_h18s_selected(result)
    core_false = _block4_h18s_core_false_checks(selected)
    warnings = _block4_h18s_policy_warnings(selected)

    section = _block4_h18s_float(selected.get("section_mm2"), 99999)
    parallel = _block4_h18s_float(selected.get("parallel_count"), 99)
    voltage_drop = _block4_h18s_float(selected.get("voltage_drop_percent"), 99999)
    margin = _block4_h18s_margin(selected)

    score = 0
    score += len(core_false) * 100000
    score += len(warnings) * 10000

    if margin is None:
        score += 5000
    elif margin < 0.05:
        score += int((0.05 - margin) * 100000)

    # Préférence terrain: moins de câbles parallèles quand la solution reste correcte.
    score += int(parallel or 0) * 200
    score += int(section or 0)
    score += int((voltage_drop or 0) * 20)

    return score


def _block4_h18s_candidate_parallel_values(kwargs, selected):
    requested = _block4_h18s_int(kwargs.get("parallel_cables"))
    selected_parallel = _block4_h18s_int(selected.get("parallel_count"))
    base = requested or selected_parallel or 1
    values = [base]
    for value in [4, 3, 2, 1]:
        if value <= max(base, 1):
            values.append(value)
    return sorted(set(v for v in values if v and v >= 1), reverse=True)


def _block4_h18s_candidate_margin_values(kwargs):
    original = _block4_h18s_float(kwargs.get("future_margin_percent"), 0) or 0
    values = [
        original,
        max(original, 5),
        max(original, 10),
        max(original, 15),
        max(original, 20),
        max(original, 25),
        max(original, 30),
        max(original, 40),
    ]
    return sorted(set(values))


def _block4_h18s_try_better_candidate(args, kwargs, result):
    if _BLOCK4_H1_8S_ORIGINAL_RUN_PREMIUM_CABLE_SIZING is None:
        return result
    if args or not isinstance(kwargs, dict):
        return result

    selected = _block4_h18s_selected(result)
    must_optimize = bool(_block4_h18s_core_false_checks(selected) or _block4_h18s_policy_warnings(selected))
    if not must_optimize:
        return result

    original_margin = _block4_h18s_float(kwargs.get("future_margin_percent"), 0) or 0
    original_parallel = _block4_h18s_int(kwargs.get("parallel_cables"))

    best = result
    best_score = _block4_h18s_score_result(result)

    for parallel in _block4_h18s_candidate_parallel_values(kwargs, selected):
        for margin in _block4_h18s_candidate_margin_values(kwargs):
            if parallel == original_parallel and margin == original_margin:
                continue

            trial_kwargs = dict(kwargs)
            trial_kwargs["parallel_cables"] = parallel
            trial_kwargs["future_margin_percent"] = margin

            try:
                trial = _BLOCK4_H1_8S_ORIGINAL_RUN_PREMIUM_CABLE_SIZING(**trial_kwargs)
            except Exception:
                continue

            trial_score = _block4_h18s_score_result(trial)
            if trial_score < best_score:
                best = trial
                best_score = trial_score

    if best is not result and isinstance(best, dict):
        best["engineering_policy_adjusted"] = True
        best["engineering_policy_adjustment_reason"] = (
            "Section réévaluée pour marge thermique minimale et cohérence terrain du parallélisme."
        )
        best["engineering_policy_original_solution"] = _block4_h18s_selected(result).get("solution_label")

    return best


def _block4_h18s_normalize_status(result):
    if not isinstance(result, dict):
        return result

    selected = _block4_h18s_selected(result)
    checks = selected.get("checks") if isinstance(selected, dict) else {}
    if not isinstance(checks, dict):
        checks = {}

    core_checks = {k: v for k, v in checks.items() if k != "protection_verified"}
    core_false = [k for k, v in core_checks.items() if v is False]
    protection_value = checks.get("protection_verified")
    warnings = _block4_h18s_policy_warnings(selected)

    selected["cable_checks"] = core_checks
    selected["cable_policy_warnings"] = warnings

    if core_false:
        result["cable_status"] = "NON_COMPLIANT"
    elif warnings:
        result["cable_status"] = "ENGINEERING_REVIEW_REQUIRED"
    else:
        result["cable_status"] = "COMPLIANT"

    if protection_value is True:
        result["protection_status"] = "VERIFIED"
        selected["protection_status"] = "VERIFIED"
    elif protection_value is False:
        result["protection_status"] = "NOT_VERIFIED"
        selected["protection_status"] = "NOT_VERIFIED"
    else:
        result["protection_status"] = "NOT_PROVIDED"
        selected["protection_status"] = "NOT_PROVIDED"

    if result["cable_status"] == "NON_COMPLIANT":
        result["status"] = "NON_COMPLIANT"
        result["status_reason"] = "Contrainte câble obligatoire non respectée: " + ", ".join(core_false)
    elif result["cable_status"] == "ENGINEERING_REVIEW_REQUIRED":
        result["status"] = "ENGINEERING_REVIEW_REQUIRED"
        result["status_reason"] = "Câble électriquement possible, choix terrain à confirmer: " + ", ".join(warnings)
    elif result["protection_status"] in {"NOT_VERIFIED", "NOT_PROVIDED"}:
        result["status"] = "ENGINEERING_REVIEW_REQUIRED"
        result["status_reason"] = "Câble conforme; vérification protection à compléter."
    else:
        result["status"] = "COMPLIANT"
        result["status_reason"] = "Câble conforme et protection vérifiée."

    return result


def run_premium_cable_sizing(*args, **kwargs):
    result = _BLOCK4_H1_8S_ORIGINAL_RUN_PREMIUM_CABLE_SIZING(*args, **kwargs)
    result = _block4_h18s_try_better_candidate(args, kwargs, result)
    return _block4_h18s_normalize_status(result)

# END BLOCK4_H1_8S_SECTION_POLICY_STATUS

# ---------------------------------------------------------------------------
# H1.10D - Fault duration source reliability
# ---------------------------------------------------------------------------
def _block4_h110d_float_or_none(value):
    try:
        if value is None:
            return None
        parsed = float(value)
        return parsed if parsed > 0 else None
    except (TypeError, ValueError):
        return None

def _block4_h110d_apply_fault_duration_result(result, requested_fault_duration_s, prepared_kwargs):
    duration = _block4_h110d_float_or_none(requested_fault_duration_s)
    if not isinstance(result, dict):
        return result
    params = result.setdefault("input_parameters", {})
    selected = result.get("selected_cable")
    if duration is None:
        params["fault_duration_s"] = None
        if isinstance(selected, dict):
            selected["effective_fault_duration_s"] = None
            selected["short_circuit_withstand_ka"] = None
            selected["short_circuit_status"] = "NOT_VERIFIED_DURATION_REQUIRED"
        return result
    params["fault_duration_s"] = duration
    if isinstance(selected, dict):
        selected["effective_fault_duration_s"] = duration
        section = selected.get("section_mm2")
        parallel_count = selected.get("parallel_count") or prepared_kwargs.get("parallel_cables") or 1
        material = (
            selected.get("conductor_material")
            or params.get("conductor_material")
            or prepared_kwargs.get("conductor_material")
        )
        insulation = (
            selected.get("insulation_type")
            or params.get("insulation_type")
            or prepared_kwargs.get("insulation_type")
        )
        if selected.get("short_circuit_withstand_ka") is None and section is not None and material and insulation:
            try:
                selected["short_circuit_withstand_ka"] = short_circuit_withstand_ka(
                    section_mm2=float(section),
                    parallel_count=int(parallel_count),
                    material=material,
                    insulation=insulation,
                    fault_duration_s=duration,
                )
            except Exception:
                selected["short_circuit_withstand_ka"] = None
        if selected.get("short_circuit_withstand_ka") is not None:
            selected["short_circuit_status"] = "CALCULATED"
    return result

# ---------------------------------------------------------------------------
# H1.9B - Harmonic data mode enforcement
# ---------------------------------------------------------------------------
try:
    from app.engineering.harmonics.harmonic_data_mode import (
        attach_harmonic_assessment as _h19b_attach_harmonic_assessment,
        prepare_harmonic_kwargs as _h19b_prepare_harmonic_kwargs,
    )

    if "_h19b_run_premium_cable_sizing_core" not in globals():
        _h19b_run_premium_cable_sizing_core = run_premium_cable_sizing

        def run_premium_cable_sizing(*args, harmonic_data_mode=None, **kwargs):
            requested_fault_duration_s = kwargs.get("fault_duration_s")
            prepared_kwargs, assessment = _h19b_prepare_harmonic_kwargs(
                kwargs,
                harmonic_data_mode,
            )
            if requested_fault_duration_s is not None:
                prepared_kwargs["fault_duration_s"] = requested_fault_duration_s
            import inspect as _h19b_inspect
            _h19b_filter_target = globals().get("_BLOCK4_H1_8S_ORIGINAL_RUN_PREMIUM_CABLE_SIZING", _h19b_run_premium_cable_sizing_core)
            try:
                _h19b_sig = _h19b_inspect.signature(_h19b_filter_target)
                if not any(_p.kind == _h19b_inspect.Parameter.VAR_KEYWORD for _p in _h19b_sig.parameters.values()):
                    _h19b_allowed = {
                        _name
                        for _name, _p in _h19b_sig.parameters.items()
                        if _p.kind in (
                            _h19b_inspect.Parameter.POSITIONAL_OR_KEYWORD,
                            _h19b_inspect.Parameter.KEYWORD_ONLY,
                        )
                    }
                    prepared_kwargs = {k: v for k, v in prepared_kwargs.items() if k in _h19b_allowed}
            except Exception:
                for _h19b_drop_key in ("thdv_percent", "dominant_harmonic_order", "harmonic_filter"):
                    prepared_kwargs.pop(_h19b_drop_key, None)
            result = _h19b_run_premium_cable_sizing_core(*args, **prepared_kwargs)
            result = _block4_h110d_apply_fault_duration_result(result, requested_fault_duration_s, prepared_kwargs)
            return _h19b_attach_harmonic_assessment(result, assessment)

except Exception:
    # The original engine remains available if the optional H1.9B wrapper cannot load.
    pass

# ---------------------------------------------------------------------------
# H1.10E - Protection clearing-time determination for cable thermal withstand
# ---------------------------------------------------------------------------
def _h110e_positive_float(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number > 0 else None


def _h110e_trip_evidence_available(kwargs):
    return bool(
        kwargs.get("trip_unit_settings_complete") is True
        and (
            kwargs.get("manufacturer_product_reference")
            or kwargs.get("trip_unit_model_reference")
            or kwargs.get("trip_curve_evidence_reference")
        )
    )


def _h110e_fault_current_a(kwargs):
    fault_current_ka = _h110e_positive_float(
        kwargs.get("thermal_fault_current_ka")
        or kwargs.get("fault_current_ka")
        or kwargs.get("effective_icc_amont_ka")
    )
    return fault_current_ka * 1000.0 if fault_current_ka is not None else None


def _h110e_instantaneous_reference_s(kwargs):
    current_type = str(kwargs.get("current_type") or "AC").strip().upper()
    protection_type = str(kwargs.get("protection_type") or "MCCB").strip().upper()
    profile_key = "iec60947_dc" if current_type == "DC" else "iec60947_ac"
    if protection_type in {"MCB", "MINIATURE_CIRCUIT_BREAKER"} and current_type != "DC":
        profile_key = "iec60898_ac"
    try:
        profile = PROTECTION_CURVE_CATALOG.get(profile_key) or {}
        value = _h110e_positive_float(profile.get("instantaneous_reference_max_s"))
        return value if value is not None else 0.01
    except Exception:
        return 0.01


def _h110e_determine_trip_duration(kwargs):
    explicit = _h110e_positive_float(kwargs.get("fault_duration_s"))
    if explicit is not None:
        return {
            "available": True,
            "duration_s": explicit,
            "source": "EXPLICIT_DESIGN_DURATION",
            "method": "explicit_fault_duration_s",
        }

    if not _h110e_trip_evidence_available(kwargs):
        return {
            "available": False,
            "duration_s": None,
            "source": "NOT_AVAILABLE",
            "method": "trip_unit_settings_or_evidence_missing",
        }

    declared = _h110e_positive_float(
        kwargs.get("declared_max_clearing_time_s")
        or kwargs.get("manufacturer_clearing_time_s")
        or kwargs.get("declared_clearing_time_s")
    )
    if declared is not None:
        return {
            "available": True,
            "duration_s": declared,
            "source": "DECLARED_MAX_CLEARING_TIME",
            "method": "manufacturer_or_declared_max_clearing_time",
        }

    fault_current_a = _h110e_fault_current_a(kwargs)
    instantaneous_pickup_a = _h110e_positive_float(kwargs.get("instantaneous_pickup_a"))
    if fault_current_a is not None and instantaneous_pickup_a is not None and fault_current_a >= instantaneous_pickup_a:
        duration = _h110e_instantaneous_reference_s(kwargs)
        return {
            "available": True,
            "duration_s": duration,
            "source": "REFERENCE_INSTANTANEOUS_ZONE",
            "method": "fault_current_above_instantaneous_pickup",
            "fault_current_a": fault_current_a,
            "instantaneous_pickup_a": instantaneous_pickup_a,
        }

    short_time_pickup_a = _h110e_positive_float(kwargs.get("short_time_pickup_a"))
    short_time_delay_s = _h110e_positive_float(kwargs.get("short_time_delay_s"))
    if (
        fault_current_a is not None
        and short_time_pickup_a is not None
        and short_time_delay_s is not None
        and fault_current_a >= short_time_pickup_a
    ):
        return {
            "available": True,
            "duration_s": short_time_delay_s,
            "source": "SHORT_TIME_DELAY_SETTING",
            "method": "fault_current_above_short_time_pickup",
            "fault_current_a": fault_current_a,
            "short_time_pickup_a": short_time_pickup_a,
        }

    return {
        "available": False,
        "duration_s": None,
        "source": "NOT_AVAILABLE",
        "method": "no_declared_instantaneous_or_short_time_match",
    }


def _h110e_apply_trip_duration_metadata(result, duration_info):
    if not isinstance(result, dict) or not isinstance(duration_info, dict):
        return result

    result["fault_duration_determination"] = duration_info
    selected = result.get("selected_cable")
    if isinstance(selected, dict):
        selected["fault_duration_determination"] = duration_info

    duration = duration_info.get("duration_s") if duration_info.get("available") else None
    if duration is None:
        return result

    params = result.setdefault("input_parameters", {})
    if isinstance(params, dict):
        params["fault_duration_s"] = duration

    if isinstance(selected, dict):
        selected["effective_fault_duration_s"] = duration
        if selected.get("short_circuit_withstand_ka") is None:
            try:
                params = result.get("input_parameters") or {}
                sc = short_circuit_withstand_ka(
                    section_mm2=selected.get("section_mm2"),
                    parallel_count=selected.get("parallel_count") or 1,
                    material=params.get("conductor_material") or "copper",
                    insulation=params.get("insulation_type") or "xlpe",
                    fault_duration_s=duration,
                )
                selected["short_circuit_withstand_ka"] = sc
                selected["short_circuit_status"] = "VERIFIED_WITH_CLEARING_TIME"
            except Exception:
                pass

        protection = selected.get("protection")
        if isinstance(protection, dict):
            engineering = protection.get("protection_engineering")
            if isinstance(engineering, dict):
                fault_duration = engineering.setdefault("fault_duration", {})
                if isinstance(fault_duration, dict):
                    fault_duration["design_fault_duration_s"] = duration
                    if duration_info.get("source") != "EXPLICIT_DESIGN_DURATION":
                        fault_duration["clearing_time_estimated_s"] = duration
                        fault_duration["clearing_time_source"] = duration_info.get("source")

    return result


if "_h110e_run_premium_cable_sizing_core" not in globals():
    _h110e_run_premium_cable_sizing_core = run_premium_cable_sizing

    def run_premium_cable_sizing(*args, **kwargs):
        local_kwargs = dict(kwargs)
        duration_info = _h110e_determine_trip_duration(local_kwargs)
        if duration_info.get("available") and _h110e_positive_float(local_kwargs.get("fault_duration_s")) is None:
            local_kwargs["fault_duration_s"] = duration_info.get("duration_s")
        result = _h110e_run_premium_cable_sizing_core(*args, **local_kwargs)
        return _h110e_apply_trip_duration_metadata(result, duration_info)

# BEGIN H1.10I_V2 CABLE NORMATIVE RECOMMENDATIONS WRAPPER
_ORIGINAL_RUN_PREMIUM_CABLE_SIZING_H110I_V2 = run_premium_cable_sizing


def run_premium_cable_sizing(*args, harmonic_data_mode=None, **kwargs):
    result = _ORIGINAL_RUN_PREMIUM_CABLE_SIZING_H110I_V2(
        *args,
        harmonic_data_mode=harmonic_data_mode,
        **kwargs,
    )
    if isinstance(result, dict):
        from .cable_normative_recommendations import build_cable_normative_recommendations

        recommendation_inputs = dict(kwargs)
        if harmonic_data_mode is not None:
            recommendation_inputs["harmonic_data_mode"] = harmonic_data_mode
        recommendations = build_cable_normative_recommendations(recommendation_inputs, result)
        result["cable_normative_recommendations"] = recommendations
        result["normative_recommendations"] = recommendations
    return result
# END H1.10I_V2 CABLE NORMATIVE RECOMMENDATIONS WRAPPER

# BLOCK4_H110N_CABLE_PROTECTION_SEPARATION_BEGIN
_block4_h110n_previous_run_premium_cable_sizing = run_premium_cable_sizing


def run_premium_cable_sizing(*args, **kwargs):
    result = _block4_h110n_previous_run_premium_cable_sizing(*args, **kwargs)
    if isinstance(result, dict):
        try:
            from .cable_protection_handoff import build_cable_protection_handoff

            handoff = build_cable_protection_handoff(result)
            result["cable_protection_handoff"] = handoff
            result["protection_handoff"] = handoff
        except Exception as exc:  # defensive: handoff must never break cable sizing
            result["cable_protection_handoff"] = {
                "scope": "cable_to_protection_handoff",
                "status": "HANDOFF_UNAVAILABLE",
                "blocking_for_cable_sizing": False,
                "message": "La passerelle vers l’onglet Protection n’a pas pu être préparée.",
                "error": str(exc),
            }
            result["protection_handoff"] = result["cable_protection_handoff"]
    return result
# BLOCK4_H110N_CABLE_PROTECTION_SEPARATION_END

# =============================================================================
# BLOCK4_H1_10T_V1_CABLE_RESULT_EVIDENCE
# Enrichissement non destructif de la réponse câble:
# - composition de circuit lisible
# - preuve de marge thermique
# - warnings métier exploitables côté UI / export
# =============================================================================

try:
    _BLOCK4_H1_10T_PREVIOUS_RUN_PREMIUM_CABLE_SIZING = run_premium_cable_sizing
except NameError:  # pragma: no cover
    _BLOCK4_H1_10T_PREVIOUS_RUN_PREMIUM_CABLE_SIZING = None


def _h110t_as_dict(value):
    return value if isinstance(value, dict) else {}


def _h110t_pick(*sources, key=None, keys=None, default=None):
    wanted = list(keys or ([] if key is None else [key]))
    for source in sources:
        if isinstance(source, dict):
            for name in wanted:
                if name in source and source.get(name) is not None:
                    return source.get(name)
    return default


def _h110t_num(value):
    try:
        if value is None or value == "":
            return None
        number = float(value)
        if number != number:
            return None
        return number
    except Exception:
        return None


def _h110t_text(value, default=""):
    if value is None:
        return default
    return str(value).strip() or default


def _h110t_format_number(value):
    n = _h110t_num(value)
    if n is None:
        return "-"
    if abs(n - round(n)) < 1e-9:
        return str(int(round(n)))
    return f"{n:.2f}".rstrip("0").rstrip(".")


def _h110t_material_label(value):
    text = _h110t_text(value, "copper").lower()
    if text in {"cu", "copper", "cuivre"}:
        return "Cu"
    if text in {"al", "alu", "aluminum", "aluminium"}:
        return "Al"
    return _h110t_text(value, "conducteur")


def _h110t_build_cable_composition(result, input_parameters):
    selected = _h110t_as_dict(result.get("selected_cable"))
    output = _h110t_as_dict(result.get("output"))
    input_summary = _h110t_as_dict(result.get("input_summary"))

    section = _h110t_num(_h110t_pick(
        selected, output, input_summary, input_parameters,
        keys=["section_mm2", "section", "selected_section_mm2"],
    ))
    parallel_count = _h110t_num(_h110t_pick(
        selected, output, input_summary, input_parameters,
        keys=["parallel_count", "parallel_cables"],
        default=1,
    )) or 1
    parallel_count = int(parallel_count)

    current_type = _h110t_text(_h110t_pick(
        input_parameters, input_summary, selected, output,
        key="current_type",
        default="AC",
    ), "AC").upper()
    system_type = _h110t_text(_h110t_pick(
        input_parameters, input_summary, selected, output,
        key="system_type",
        default="three_phase",
    ), "three_phase").lower()
    neutral_present = bool(_h110t_pick(
        input_parameters, input_summary, selected, output,
        key="neutral_present",
        default=False,
    ))
    material = _h110t_pick(
        input_parameters, input_summary, selected, output,
        key="conductor_material",
        default="copper",
    )
    insulation = _h110t_text(_h110t_pick(
        input_parameters, input_summary, selected, output,
        key="insulation_type",
        default="XLPE",
    ), "XLPE")

    if current_type == "DC":
        active_conductors = 2
        topology = "DC deux polarités"
    elif system_type in {"three_phase", "3p", "tri", "triphasé", "triphase"}:
        active_conductors = 4 if neutral_present else 3
        topology = "3P+N" if neutral_present else "3P sans neutre"
    else:
        active_conductors = 2
        topology = "1P+N"

    if section is None:
        display = None
    else:
        section_text = _h110t_format_number(section)
        mat = _h110t_material_label(material)
        if parallel_count > 1:
            display = (
                f"{parallel_count} circuits en parallèle : "
                f"{parallel_count} × ({active_conductors} × 1C × {section_text} mm² {mat} {insulation}) "
                f"({topology})"
            )
        else:
            display = f"1 circuit : {active_conductors} × 1C × {section_text} mm² {mat} {insulation} ({topology})"

    return {
        "available": section is not None,
        "display": display,
        "unit_section_mm2": section,
        "parallel_circuits": parallel_count,
        "active_conductors_per_parallel_circuit": active_conductors,
        "current_type": current_type,
        "system_type": system_type,
        "neutral_present": neutral_present,
        "topology": topology,
        "conductor_material": material,
        "insulation_type": insulation,
        "ambiguity_note": (
            f"{parallel_count} × { _h110t_format_number(section) } mm² décrit le nombre de circuits et la section unitaire; "
            "la composition complète doit préciser les conducteurs actifs, le neutre éventuel et les parallèles."
            if section is not None else
            "La section unitaire n'a pas été détectée dans la réponse moteur."
        ),
    }


def _h110t_enrich_cable_result(result, input_parameters):
    if not isinstance(result, dict):
        return result

    selected = _h110t_as_dict(result.get("selected_cable"))
    output = _h110t_as_dict(result.get("output"))
    input_summary = _h110t_as_dict(result.get("input_summary"))

    ib = _h110t_num(_h110t_pick(
        selected, output, input_summary, input_parameters,
        keys=["required_current_a", "design_current_a", "ib_a", "current_a"],
    ))
    section = _h110t_num(_h110t_pick(
        selected, output,
        keys=["section_mm2", "section", "selected_section_mm2"],
    ))
    base_iz = _h110t_num(_h110t_pick(
        selected, output,
        keys=["base_ampacity_a", "iz_table_a", "table_ampacity_a"],
    ))
    corrected_iz = _h110t_num(_h110t_pick(
        selected, output,
        keys=["corrected_ampacity_total_a", "iz_corrected_a", "ampacity_a", "corrected_ampacity_a"],
    ))
    margin = _h110t_num(_h110t_pick(
        selected, output,
        keys=["ampacity_margin_percent", "thermal_margin_percent"],
    ))

    if margin is None and ib is not None and corrected_iz is not None and ib > 0:
        margin = round(((corrected_iz - ib) / ib) * 100, 2)

    global_factor = _h110t_num(_h110t_pick(
        selected, output,
        keys=["global_factor", "global_correction_factor", "k_total", "correction_factor_total"],
    ))
    if global_factor is None and base_iz and corrected_iz:
        try:
            global_factor = round(corrected_iz / base_iz, 4)
        except Exception:
            global_factor = None

    composition = _h110t_build_cable_composition(result, input_parameters)

    is_thermal_ok = None
    if ib is not None and corrected_iz is not None:
        is_thermal_ok = corrected_iz >= ib

    formula_values = None
    if ib is not None and corrected_iz is not None and margin is not None:
        formula_values = (
            f"({ _h110t_format_number(corrected_iz) } - { _h110t_format_number(ib) }) "
            f"/ { _h110t_format_number(ib) } × 100 = { _h110t_format_number(margin) } %"
        )

    warnings = []
    if is_thermal_ok is False:
        warnings.append({
            "severity": "critical",
            "title": "Capacité câble insuffisante",
            "message": "Ib est supérieur à Iz corrigé. La section proposée ne doit pas être acceptée sans redimensionnement.",
            "requires_action": True,
        })
    elif margin is not None and margin < 15:
        warnings.append({
            "severity": "warning",
            "title": "Marge thermique limitée",
            "message": "La marge thermique est positive mais inférieure au seuil de confort audit de 15 %. Vérifier température, groupement, harmoniques, réserve et protection.",
            "requires_action": True,
        })
    elif margin is not None:
        warnings.append({
            "severity": "info",
            "title": "Critère thermique vérifié",
            "message": "Ib ≤ Iz corrigé avec une marge thermique positive.",
            "requires_action": False,
        })

    if composition.get("available"):
        warnings.append({
            "severity": "info",
            "title": "Composition câble explicitée",
            "message": composition.get("display"),
            "requires_action": False,
        })

    if base_iz is None or corrected_iz is None:
        warnings.append({
            "severity": "warning",
            "title": "Traçabilité Iz incomplète",
            "message": "La réponse ne permet pas d'afficher simultanément Iz tableau et Iz corrigé. Vérifier la table et les facteurs utilisés.",
            "requires_action": True,
        })

    result["cable_circuit_composition"] = composition
    result["cable_result_explanation"] = {
        "ib_a": ib,
        "selected_section_mm2": section,
        "base_ampacity_a": base_iz,
        "corrected_ampacity_total_a": corrected_iz,
        "global_correction_factor": global_factor,
        "thermal_margin_percent": margin,
        "thermal_margin_formula": "(Iz corrigé - Ib) / Ib × 100",
        "thermal_margin_formula_values": formula_values,
        "thermal_criterion": "Ib ≤ Iz corrigé",
        "thermal_criterion_ok": is_thermal_ok,
        "selection_rule": (
            "Retenir la première section normalisée dont la capacité admissible corrigée "
            "reste supérieure ou égale au courant d'emploi Ib, après application des facteurs de correction."
        ),
        "references": [
            "IEC 60364-5-52",
            "NF C 15-100",
            "Schneider / NF C 15-100 reference layer",
        ],
    }
    result["cable_engineering_warnings"] = warnings
    return result


def run_premium_cable_sizing(*args, **kwargs):
    result = _BLOCK4_H1_10T_PREVIOUS_RUN_PREMIUM_CABLE_SIZING(*args, **kwargs)
    input_parameters = dict(kwargs) if kwargs else {}
    return _h110t_enrich_cable_result(result, input_parameters)

# === H1.10ZB V6 DC ENGINE RELIABILITY TABLES + NATIVE DC WRAPPER START ===
# Purpose:
#   Native DC cable-sizing layer for cable-only studies.
#   AC calculation is delegated unchanged to the previous engine.
#   DC calculation is resolved without reusing AC apparent-power/protection/A50 assumptions.
#
# Engineering basis encoded in this layer:
#   - IEC 60364-5-52 B.52.10/B.52.11/B.52.12/B.52.13 style E/F/G ampacity grids
#     for PVC 70 °C and XLPE/EPR 90 °C, copper/aluminium, two loaded conductors.
#   - DC two-wire voltage-drop formula:
#       ΔU% = 2 × ρ × L × I / (S × n_parallel × U) × 100
#   - DC active conductors: + and −, i.e. 2 loaded conductors per circuit.
#   - No hidden project margin: required current = Ib × (1 + future_margin_percent/100).
#   - Schneider A50 / AC 400 V protection layer is explicitly non-applicable in DC cable-only mode.

import math as _h110zb_v6_math
from typing import Any as _H110ZBAny, Dict as _H110ZBDict, List as _H110ZBList, Optional as _H110ZBOptional, Tuple as _H110ZBTuple

_H110ZB_V6_PREVIOUS_RUN_PREMIUM_CABLE_SIZING = run_premium_cable_sizing

_H110ZB_V6_SECTIONS_MM2 = [1.5, 2.5, 4.0, 6.0, 10.0, 16.0, 25.0, 35.0, 50.0, 70.0, 95.0, 120.0, 150.0, 185.0, 240.0, 300.0, 400.0, 500.0, 630.0]

# Columns:
# E_MULTI_2                  = Method E, multicore cable, two loaded conductors
# E_MULTI_3                  = Method E, multicore cable, three loaded conductors
# F_SINGLE_2_TOUCHING        = Method F, single-core cables, two loaded conductors touching
# F_SINGLE_3_TREFOIL         = Method F, single-core cables, three loaded conductors trefoil
# F_SINGLE_3_FLAT_TOUCHING   = Method F, single-core cables, three loaded conductors flat touching
# G_SINGLE_3_SPACED_H        = Method G, single-core cables, three loaded conductors flat spaced horizontal
# G_SINGLE_3_SPACED_V        = Method G, single-core cables, three loaded conductors flat spaced vertical
_H110ZB_V6_COLUMNS = [
    "E_MULTI_2",
    "E_MULTI_3",
    "F_SINGLE_2_TOUCHING",
    "F_SINGLE_3_TREFOIL",
    "F_SINGLE_3_FLAT_TOUCHING",
    "G_SINGLE_3_SPACED_H",
    "G_SINGLE_3_SPACED_V",
]

def _h110zb_v6_table(rows: list[list[float | None]]) -> dict[float, dict[str, float | None]]:
    return {
        section: {column: row[index] for index, column in enumerate(_H110ZB_V6_COLUMNS)}
        for section, row in zip(_H110ZB_V6_SECTIONS_MM2, rows)
    }

# IEC 60364-5-52 B.52.10, PVC insulation, copper conductors, E/F/G.
_H110ZB_V6_B5210_CU_PVC = _h110zb_v6_table([
    [22, 18.5, None, None, None, None, None],
    [30, 25, None, None, None, None, None],
    [40, 34, None, None, None, None, None],
    [51, 43, None, None, None, None, None],
    [70, 60, None, None, None, None, None],
    [94, 80, None, None, None, None, None],
    [119, 101, 131, 110, 114, 146, 130],
    [148, 126, 162, 137, 143, 181, 162],
    [180, 153, 196, 167, 174, 219, 197],
    [232, 196, 251, 216, 225, 281, 254],
    [282, 238, 304, 264, 275, 341, 311],
    [328, 276, 352, 308, 321, 396, 362],
    [379, 319, 406, 356, 372, 456, 419],
    [434, 364, 463, 409, 427, 521, 480],
    [514, 430, 546, 485, 507, 615, 569],
    [593, 497, 629, 561, 587, 709, 659],
    [None, None, 754, 656, 689, 852, 795],
    [None, None, 868, 749, 789, 982, 920],
    [None, None, 1005, 855, 905, 1138, 1070],
])

# IEC 60364-5-52 B.52.11, PVC insulation, aluminium conductors, E/F/G.
_H110ZB_V6_B5211_AL_PVC = _h110zb_v6_table([
    [None, None, None, None, None, None, None],
    [23, 19.5, None, None, None, None, None],
    [31, 26, None, None, None, None, None],
    [39, 33, None, None, None, None, None],
    [54, 46, None, None, None, None, None],
    [73, 61, None, None, None, None, None],
    [89, 78, 98, 84, 87, 112, 99],
    [111, 96, 122, 105, 109, 139, 124],
    [135, 117, 149, 128, 133, 169, 152],
    [173, 150, 192, 166, 173, 217, 196],
    [210, 183, 235, 203, 212, 265, 241],
    [244, 212, 273, 237, 247, 308, 282],
    [282, 245, 316, 274, 287, 356, 327],
    [322, 280, 363, 315, 330, 407, 376],
    [380, 330, 430, 375, 392, 482, 447],
    [439, 381, 497, 434, 455, 557, 519],
    [None, None, 600, 526, 552, 671, 629],
    [None, None, 694, 610, 640, 775, 730],
    [None, None, 808, 711, 746, 900, 852],
])

# IEC 60364-5-52 B.52.12, XLPE/EPR insulation, copper conductors, E/F/G.
_H110ZB_V6_B5212_CU_XLPE_EPR = _h110zb_v6_table([
    [26, 23, None, None, None, None, None],
    [36, 32, None, None, None, None, None],
    [49, 42, None, None, None, None, None],
    [63, 54, None, None, None, None, None],
    [86, 75, None, None, None, None, None],
    [115, 100, None, None, None, None, None],
    [149, 127, 161, 135, 141, 182, 161],
    [185, 158, 200, 169, 176, 226, 201],
    [225, 192, 242, 207, 216, 275, 246],
    [289, 246, 310, 268, 279, 353, 318],
    [352, 298, 377, 328, 342, 430, 389],
    [410, 346, 437, 383, 400, 500, 454],
    [473, 399, 504, 444, 464, 577, 527],
    [542, 456, 575, 510, 533, 661, 605],
    [641, 538, 679, 607, 634, 781, 719],
    [741, 621, 783, 703, 736, 902, 833],
    [None, None, 940, 823, 868, 1085, 1008],
    [None, None, 1083, 946, 998, 1253, 1169],
    [None, None, 1254, 1088, 1151, 1454, 1362],
])

# IEC 60364-5-52 B.52.13, XLPE/EPR insulation, aluminium conductors, E/F/G.
_H110ZB_V6_B5213_AL_XLPE_EPR = _h110zb_v6_table([
    [None, None, None, None, None, None, None],
    [28, 24, None, None, None, None, None],
    [38, 32, None, None, None, None, None],
    [49, 42, None, None, None, None, None],
    [66, 58, None, None, None, None, None],
    [88, 77, None, None, None, None, None],
    [108, 97, 121, 103, 107, 138, 122],
    [135, 120, 150, 129, 135, 172, 153],
    [164, 146, 184, 159, 165, 210, 188],
    [211, 187, 237, 206, 215, 271, 244],
    [257, 227, 289, 253, 264, 332, 300],
    [300, 263, 337, 296, 308, 387, 361],
    [346, 304, 389, 343, 358, 448, 408],
    [397, 347, 447, 395, 413, 518, 470],
    [470, 409, 530, 471, 492, 611, 561],
    [543, 471, 613, 547, 571, 708, 652],
    [None, None, 740, 663, 694, 856, 792],
    [None, None, 856, 770, 806, 991, 921],
    [None, None, 996, 899, 942, 1154, 1077],
])

_H110ZB_V6_TABLES = {
    ("copper", "pvc"): ("IEC_60364_5_52_B52_10_CU_PVC_EFG", _H110ZB_V6_B5210_CU_PVC, "PVC 70 °C"),
    ("cu", "pvc"): ("IEC_60364_5_52_B52_10_CU_PVC_EFG", _H110ZB_V6_B5210_CU_PVC, "PVC 70 °C"),
    ("aluminium", "pvc"): ("IEC_60364_5_52_B52_11_AL_PVC_EFG", _H110ZB_V6_B5211_AL_PVC, "PVC 70 °C"),
    ("aluminum", "pvc"): ("IEC_60364_5_52_B52_11_AL_PVC_EFG", _H110ZB_V6_B5211_AL_PVC, "PVC 70 °C"),
    ("al", "pvc"): ("IEC_60364_5_52_B52_11_AL_PVC_EFG", _H110ZB_V6_B5211_AL_PVC, "PVC 70 °C"),
    ("copper", "xlpe"): ("IEC_60364_5_52_B52_12_CU_XLPE_EPR_EFG", _H110ZB_V6_B5212_CU_XLPE_EPR, "XLPE/EPR 90 °C"),
    ("cu", "xlpe"): ("IEC_60364_5_52_B52_12_CU_XLPE_EPR_EFG", _H110ZB_V6_B5212_CU_XLPE_EPR, "XLPE/EPR 90 °C"),
    ("copper", "epr"): ("IEC_60364_5_52_B52_12_CU_XLPE_EPR_EFG", _H110ZB_V6_B5212_CU_XLPE_EPR, "XLPE/EPR 90 °C"),
    ("cu", "epr"): ("IEC_60364_5_52_B52_12_CU_XLPE_EPR_EFG", _H110ZB_V6_B5212_CU_XLPE_EPR, "XLPE/EPR 90 °C"),
    ("aluminium", "xlpe"): ("IEC_60364_5_52_B52_13_AL_XLPE_EPR_EFG", _H110ZB_V6_B5213_AL_XLPE_EPR, "XLPE/EPR 90 °C"),
    ("aluminum", "xlpe"): ("IEC_60364_5_52_B52_13_AL_XLPE_EPR_EFG", _H110ZB_V6_B5213_AL_XLPE_EPR, "XLPE/EPR 90 °C"),
    ("al", "xlpe"): ("IEC_60364_5_52_B52_13_AL_XLPE_EPR_EFG", _H110ZB_V6_B5213_AL_XLPE_EPR, "XLPE/EPR 90 °C"),
    ("aluminium", "epr"): ("IEC_60364_5_52_B52_13_AL_XLPE_EPR_EFG", _H110ZB_V6_B5213_AL_XLPE_EPR, "XLPE/EPR 90 °C"),
    ("aluminum", "epr"): ("IEC_60364_5_52_B52_13_AL_XLPE_EPR_EFG", _H110ZB_V6_B5213_AL_XLPE_EPR, "XLPE/EPR 90 °C"),
    ("al", "epr"): ("IEC_60364_5_52_B52_13_AL_XLPE_EPR_EFG", _H110ZB_V6_B5213_AL_XLPE_EPR, "XLPE/EPR 90 °C"),
}

def _h110zb_v6_float(value: _H110ZBAny, default: float | None = None) -> float | None:
    if value is None:
        return default
    if isinstance(value, str) and not value.strip():
        return default
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return default
    if not _h110zb_v6_math.isfinite(parsed):
        return default
    return parsed

def _h110zb_v6_int(value: _H110ZBAny, default: int = 1) -> int:
    parsed = _h110zb_v6_float(value, None)
    if parsed is None:
        return default
    return max(1, int(round(parsed)))

def _h110zb_v6_norm_text(value: _H110ZBAny, default: str = "") -> str:
    if value is None:
        return default
    return str(value).strip().lower().replace("-", "_").replace(" ", "_")

def _h110zb_v6_pick(kwargs: dict[str, _H110ZBAny], *names: str, default: _H110ZBAny = None) -> _H110ZBAny:
    for name in names:
        if name in kwargs and kwargs[name] is not None and not (isinstance(kwargs[name], str) and not kwargs[name].strip()):
            return kwargs[name]
    return default

def _h110zb_v6_material(kwargs: dict[str, _H110ZBAny]) -> str:
    raw = _h110zb_v6_norm_text(_h110zb_v6_pick(kwargs, "conductor_material", "material", default="copper"), "copper")
    if raw in {"al", "alu", "aluminum", "aluminium"}:
        return "aluminium"
    return "copper"

def _h110zb_v6_insulation(kwargs: dict[str, _H110ZBAny]) -> tuple[str, list[str]]:
    warnings: list[str] = []
    raw = _h110zb_v6_norm_text(_h110zb_v6_pick(kwargs, "insulation_type", "insulation", default="xlpe"), "xlpe")
    if raw in {"xlpe", "pr", "epr", "hepr"}:
        return ("epr" if raw in {"epr", "hepr"} else "xlpe", warnings)
    if raw in {"pvc", "pvc_70", "polyvinyl_chloride"}:
        return "pvc", warnings
    warnings.append(
        "Isolant non couvert par les tables génériques IEC E/F/G intégrées : calcul réalisé avec la table PVC 70 °C conservatrice ; fiche fabricant ou calcul IEC 60287 requis pour validation finale."
    )
    return "pvc", warnings

def _h110zb_v6_table_for(kwargs: dict[str, _H110ZBAny]) -> tuple[str, dict[float, dict[str, float | None]], str, str, list[str]]:
    material = _h110zb_v6_material(kwargs)
    insulation, warnings = _h110zb_v6_insulation(kwargs)
    key = (material, insulation)
    if key not in _H110ZB_V6_TABLES:
        if material == "aluminium":
            table_id, table, insulation_label = _H110ZB_V6_TABLES[("aluminium", "pvc")]
        else:
            table_id, table, insulation_label = _H110ZB_V6_TABLES[("copper", "pvc")]
        warnings.append("Combinaison matériau/isolant non couverte ; fallback conservatif PVC 70 °C.")
    else:
        table_id, table, insulation_label = _H110ZB_V6_TABLES[key]
    return table_id, table, material, insulation_label, warnings

def _h110zb_v6_column(kwargs: dict[str, _H110ZBAny]) -> tuple[str, str, list[str]]:
    method = str(_h110zb_v6_pick(kwargs, "installation_reference_method", "installation_method", default="F")).strip().upper()
    cable_type = _h110zb_v6_norm_text(_h110zb_v6_pick(kwargs, "cable_type", default="single_core"), "single_core")
    warnings: list[str] = []

    # DC high-current circuits are normally represented as + and − single-core conductors.
    # If the UI sends Method E together with single_core, use the IEC F column and trace the remap.
    if method.startswith("E") and cable_type not in {"multicore", "multi_core", "multi_conductor"}:
        warnings.append("Méthode E reçue avec câble 1C DC : table IEC Method F deux conducteurs chargés utilisée pour la paire +/−.")
        return "F_SINGLE_2_TOUCHING", "Method F — single-core cables, two loaded conductors touching", warnings

    if method.startswith("E"):
        return "E_MULTI_2", "Method E — multicore cable, two loaded conductors", warnings
    if method.startswith("F"):
        return "F_SINGLE_2_TOUCHING", "Method F — single-core cables, two loaded conductors touching", warnings
    if method.startswith("G"):
        spacing = _h110zb_v6_norm_text(_h110zb_v6_pick(kwargs, "buried_spacing", "spacing", "cable_spacing", default="horizontal"), "horizontal")
        if "vertical" in spacing:
            return "G_SINGLE_3_SPACED_V", "Method G — single-core cables, spaced vertical reference", warnings
        return "G_SINGLE_3_SPACED_H", "Method G — single-core cables, spaced horizontal reference", warnings

    warnings.append(
        f"Méthode de pose '{method}' non couverte par les tables étendues E/F/G : table Method F deux conducteurs chargés utilisée comme approximation traçable ; validation bureau d'études/fabricant requise."
    )
    return "F_SINGLE_2_TOUCHING", "Method F — fallback for unsupported method", warnings

def _h110zb_v6_temperature_factor(insulation_label: str, ambient_c: float) -> float:
    # Reference ambient = 30 °C. Interpolated/step conservative factors for air installation.
    if "PVC" in insulation_label.upper():
        points = [(25, 1.06), (30, 1.00), (35, 0.94), (40, 0.87), (45, 0.79), (50, 0.71), (55, 0.61), (60, 0.50)]
    else:
        points = [(25, 1.04), (30, 1.00), (35, 0.96), (40, 0.91), (45, 0.87), (50, 0.82), (55, 0.76), (60, 0.71)]
    if ambient_c <= points[0][0]:
        return points[0][1]
    if ambient_c >= points[-1][0]:
        return points[-1][1]
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if x0 <= ambient_c <= x1:
            span = x1 - x0
            return round(y0 + (y1 - y0) * ((ambient_c - x0) / span), 4)
    return 1.0

def _h110zb_v6_group_factor(grouped_circuits: int) -> float:
    if grouped_circuits <= 1:
        return 1.0
    factors = {2: 0.80, 3: 0.70, 4: 0.65, 5: 0.60, 6: 0.57, 7: 0.54, 8: 0.52, 9: 0.50}
    return factors.get(grouped_circuits, 0.45)

def _h110zb_v6_rho(material: str) -> tuple[float, str]:
    if material == "aluminium":
        return 0.0376, "Aluminium hot-conductor engineering value, 37.6 Ω·mm²/km"
    return 0.0237, "Copper hot-conductor engineering value, 23.7 Ω·mm²/km"

def _h110zb_v6_dc_current(kwargs: dict[str, _H110ZBAny]) -> tuple[float, dict[str, _H110ZBAny], list[str]]:
    warnings: list[str] = []
    input_mode = _h110zb_v6_norm_text(_h110zb_v6_pick(kwargs, "input_mode", default="current_a"), "current_a")
    voltage = _h110zb_v6_float(_h110zb_v6_pick(kwargs, "voltage_v", "voltage", default=None), None)
    if voltage is None or voltage <= 0:
        raise ValueError("DC cable sizing requires a positive voltage_v.")

    if input_mode in {"current", "current_a", "known_current", "dc_current"}:
        current = _h110zb_v6_float(_h110zb_v6_pick(kwargs, "current_a", "current", default=None), None)
        if current is None or current <= 0:
            raise ValueError("DC current input mode requires a positive current_a.")
        return current, {"input_mode": "current_a", "current_a": current, "power_kw": round(current * voltage / 1000.0, 4), "power_kva": None, "useful_power_kw": None}, warnings

    if input_mode in {"kw", "active_kw", "active_power_kw", "power_kw", "dc_kw"}:
        power_kw = _h110zb_v6_float(_h110zb_v6_pick(kwargs, "power_kw", "active_power_kw", "derived_power_kw", default=None), None)
        if power_kw is None:
            # Legacy DC fallback: some earlier frontend versions incorrectly carried DC kW under power_kva.
            power_kw = _h110zb_v6_float(_h110zb_v6_pick(kwargs, "power_kva", "apparent_power_kva", default=None), None)
            if power_kw is not None:
                warnings.append("Ancienne donnée DC détectée sous power_kva ; interprétée comme puissance active DC en kW pour compatibilité.")
        if power_kw is None or power_kw <= 0:
            raise ValueError("DC power input mode requires a positive power_kw.")
        return (power_kw * 1000.0 / voltage), {"input_mode": "kw", "current_a": None, "power_kw": power_kw, "power_kva": None, "useful_power_kw": None}, warnings

    if input_mode in {"useful_kw", "useful_power_kw", "motor_kw", "dc_useful_kw"}:
        useful_kw = _h110zb_v6_float(_h110zb_v6_pick(kwargs, "useful_power_kw", "useful_kw", default=None), None)
        if useful_kw is None:
            useful_kw = _h110zb_v6_float(_h110zb_v6_pick(kwargs, "power_kw", default=None), None)
            if useful_kw is not None:
                warnings.append("Mode useful_kw : power_kw reçu et interprété comme puissance utile DC.")
        if useful_kw is None:
            useful_kw = _h110zb_v6_float(_h110zb_v6_pick(kwargs, "power_kva", "apparent_power_kva", default=None), None)
            if useful_kw is not None:
                warnings.append("Ancienne restitution DC power_kva détectée en mode useful_kw ; interprétée comme puissance utile DC pour compatibilité.")
        efficiency = _h110zb_v6_float(_h110zb_v6_pick(kwargs, "efficiency", default=1.0), 1.0) or 1.0
        if efficiency > 1:
            efficiency = efficiency / 100.0
        if useful_kw is None or useful_kw <= 0 or efficiency <= 0:
            raise ValueError("DC useful power input mode requires positive useful_power_kw and efficiency.")
        absorbed_kw = useful_kw / efficiency
        return (absorbed_kw * 1000.0 / voltage), {"input_mode": "useful_kw", "current_a": None, "power_kw": round(absorbed_kw, 4), "power_kva": None, "useful_power_kw": useful_kw, "efficiency": efficiency}, warnings

    if input_mode in {"kva", "apparent_kva"}:
        legacy_kw = _h110zb_v6_float(_h110zb_v6_pick(kwargs, "power_kva", "apparent_power_kva", default=None), None)
        if legacy_kw is None or legacy_kw <= 0:
            raise ValueError("DC does not support kVA; provide power_kw or current_a.")
        warnings.append("Mode kVA non applicable en DC ; valeur reçue convertie en kW actif DC par compatibilité uniquement.")
        return (legacy_kw * 1000.0 / voltage), {"input_mode": "kw", "current_a": None, "power_kw": legacy_kw, "power_kva": None, "useful_power_kw": None}, warnings

    raise ValueError(f"Invalid DC input mode: {input_mode}")

def _h110zb_v6_drop_percent(current_a: float, voltage_v: float, length_m: float, section_mm2: float, parallel: int, rho: float) -> tuple[float, float]:
    drop_v = 2.0 * rho * length_m * current_a / (section_mm2 * max(1, parallel))
    drop_percent = (drop_v / voltage_v) * 100.0
    return drop_v, drop_percent

def _h110zb_v6_round(value: _H110ZBAny, ndigits: int = 3) -> _H110ZBAny:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return value
    if not _h110zb_v6_math.isfinite(parsed):
        return value
    return round(parsed, ndigits)

def _h110zb_v6_run_dc_cable_sizing(**kwargs: _H110ZBAny) -> dict[str, _H110ZBAny]:
    warnings: list[str] = []

    voltage = _h110zb_v6_float(_h110zb_v6_pick(kwargs, "voltage_v", "voltage", default=None), None)
    length_m = _h110zb_v6_float(_h110zb_v6_pick(kwargs, "cable_length_m", "length_m", default=None), None)
    if voltage is None or voltage <= 0:
        raise ValueError("DC cable sizing requires voltage_v > 0.")
    if length_m is None or length_m <= 0:
        raise ValueError("DC cable sizing requires cable_length_m > 0.")

    ib_a, input_mode_summary, current_warnings = _h110zb_v6_dc_current(kwargs)
    warnings.extend(current_warnings)

    future_margin_percent = _h110zb_v6_float(_h110zb_v6_pick(kwargs, "future_margin_percent", default=0.0), 0.0) or 0.0
    future_margin_percent = max(0.0, future_margin_percent)
    required_current_a = ib_a * (1.0 + future_margin_percent / 100.0)

    max_drop_percent = _h110zb_v6_float(_h110zb_v6_pick(kwargs, "max_voltage_drop_percent", "voltage_drop_limit_percent", default=5.0), 5.0) or 5.0
    ambient_c = _h110zb_v6_float(_h110zb_v6_pick(kwargs, "ambient_temperature_c", "ambient_temperature", "ambient_temp_c", default=30.0), 30.0) or 30.0
    grouped_circuits = _h110zb_v6_int(_h110zb_v6_pick(kwargs, "grouped_circuits", default=1), 1)
    parallel = _h110zb_v6_int(_h110zb_v6_pick(kwargs, "parallel_cables", "parallel_count", default=1), 1)

    table_id, table, material, insulation_label, table_warnings = _h110zb_v6_table_for(kwargs)
    warnings.extend(table_warnings)
    column, method_label, method_warnings = _h110zb_v6_column(kwargs)
    warnings.extend(method_warnings)

    k_temp = _h110zb_v6_temperature_factor(insulation_label, ambient_c)
    k_group = _h110zb_v6_group_factor(grouped_circuits)
    global_k = round(k_temp * k_group, 4)
    rho, rho_source = _h110zb_v6_rho(material)

    evaluated: list[dict[str, _H110ZBAny]] = []
    selected: dict[str, _H110ZBAny] | None = None
    min_thermal_section = None
    min_drop_section = None

    for section in _H110ZB_V6_SECTIONS_MM2:
        base_ampacity = table.get(section, {}).get(column)
        if base_ampacity is None:
            continue
        corrected_ampacity_one = float(base_ampacity) * global_k
        corrected_ampacity_total = corrected_ampacity_one * parallel
        thermal_ok = corrected_ampacity_total >= required_current_a

        drop_v, drop_percent = _h110zb_v6_drop_percent(required_current_a, voltage, length_m, section, parallel, rho)
        drop_ok = drop_percent <= max_drop_percent

        if thermal_ok and min_thermal_section is None:
            min_thermal_section = section
        if drop_ok and min_drop_section is None:
            min_drop_section = section

        limiting: list[str] = []
        if not thermal_ok:
            limiting.append("ampacité")
        if not drop_ok:
            limiting.append("chute de tension DC")
        option = {
            "section_mm2": section,
            "equivalent_section_mm2": section * parallel,
            "base_ampacity_a": _h110zb_v6_round(base_ampacity, 2),
            "corrected_ampacity_a": _h110zb_v6_round(corrected_ampacity_one, 2),
            "corrected_ampacity_total_a": _h110zb_v6_round(corrected_ampacity_total, 2),
            "ampacity_a": _h110zb_v6_round(corrected_ampacity_total, 2),
            "required_current_a": _h110zb_v6_round(required_current_a, 2),
            "design_current_a": _h110zb_v6_round(ib_a, 2),
            "thermal_margin_percent": _h110zb_v6_round(((corrected_ampacity_total - required_current_a) / required_current_a) * 100.0 if required_current_a > 0 else None, 2),
            "ampacity_margin_percent": _h110zb_v6_round(((corrected_ampacity_total - required_current_a) / required_current_a) * 100.0 if required_current_a > 0 else None, 2),
            "voltage_drop_percent": _h110zb_v6_round(drop_percent, 4),
            "voltage_drop_v": _h110zb_v6_round(drop_v, 4),
            "voltage_drop_details": {
                "formula": "ΔU% = 2 × ρ × L × I / (S × n_parallel × U) × 100",
                "voltage_drop_v": _h110zb_v6_round(drop_v, 4),
                "voltage_drop_percent": _h110zb_v6_round(drop_percent, 4),
                "assumptions": {
                    "current_type": "DC",
                    "current_used_for_voltage_drop_a": _h110zb_v6_round(required_current_a, 3),
                    "voltage_v": _h110zb_v6_round(voltage, 3),
                    "length_m": _h110zb_v6_round(length_m, 3),
                    "section_mm2": section,
                    "parallel_cables": parallel,
                    "rho_ohm_mm2_per_m": rho,
                    "rho_source": rho_source,
                },
            },
            "thermal_ok": thermal_ok,
            "voltage_drop_ok": drop_ok,
            "compliant": thermal_ok and drop_ok,
            "decision": "Retenue" if thermal_ok and drop_ok else "Rejetée",
            "rejection_reasons": limiting,
            "table_source": table_id,
            "table_column": column,
            "method_label": method_label,
        }
        evaluated.append(option)
        if selected is None and thermal_ok and drop_ok:
            selected = option

    if selected is None and evaluated:
        selected = evaluated[-1].copy()
        selected["decision"] = "Non conforme — section maximale intégrée insuffisante"
        warnings.append("Aucune section intégrée ne satisfait simultanément ampacité et chute de tension ; vérifier câbles en parallèle, tension, longueur ou fiche fabricant.")

    if selected is None:
        raise ValueError("No DC ampacity table row is available for the declared material, insulation and installation method.")

    selected_section = float(selected["section_mm2"])
    selected_iz = float(selected["corrected_ampacity_total_a"])
    selected_drop = float(selected["voltage_drop_percent"])
    selected_base_ampacity = float(selected["base_ampacity_a"])
    thermal_margin = ((selected_iz - required_current_a) / required_current_a) * 100.0 if required_current_a > 0 else None

    if min_thermal_section is not None and min_drop_section is not None:
        if min_drop_section > min_thermal_section:
            limiting_constraint = "chute de tension DC"
        elif min_drop_section < min_thermal_section:
            limiting_constraint = "ampacité thermique"
        else:
            limiting_constraint = "ampacité thermique et chute de tension DC"
    else:
        limiting_constraint = "contrainte non totalement satisfaite"

    material_label = "Cu" if material == "copper" else "Al"
    display = f"{parallel} circuit{'s' if parallel > 1 else ''} DC : conducteur + / conducteur − = 2 × 1C × {selected_section:g} mm² {material_label} {insulation_label}"

    recommendation_refs = [
        "IEC 60364-5-52 B.52.10/B.52.11/B.52.12/B.52.13 — ampacité E/F/G",
        "IEC 60364-5-52 clause 525 — chute de tension",
        "IEC 60287-1-1 — calcul avancé du courant admissible si fiche fabricant requise",
        "IEC TR 63282 — contexte LVDC jusqu'à 1500 V DC",
    ]

    normative = [
        {
            "scope": "dc_cable_sizing",
            "reference": "IEC 60364-5-52 B.52.10/B.52.11/B.52.12/B.52.13",
            "context": "Courant admissible DC — deux conducteurs chargés +/−",
            "applicability": "APPLICABLE",
            "recommendation": "Utiliser la colonne correspondant au matériau, à l'isolant et à la méthode E/F/G, puis appliquer les facteurs de température, groupement et parallèles.",
            "checks": ["matériau", "isolant", "méthode de pose", "2 conducteurs chargés", "facteurs de correction"],
            "severity": "info",
            "requires_action": False,
        },
        {
            "scope": "dc_voltage_drop",
            "reference": "IEC 60364-5-52 clause 525 / formule DC deux conducteurs",
            "context": "Chute de tension en courant continu",
            "applicability": "APPLICABLE",
            "recommendation": "Vérifier ΔU% avec le courant retenu, la longueur aller, la résistivité à chaud, la section et le nombre de câbles en parallèle.",
            "checks": ["U", "L", "I", "S", "ρ", "n_parallel"],
            "severity": "info",
            "requires_action": False,
        },
        {
            "scope": "dc_protection",
            "reference": "Schneider A50 / AC 400 V",
            "context": "Protection et court-circuit DC",
            "applicability": "NOT_APPLICABLE_IN_DC_CABLE_ONLY",
            "recommendation": "Ne pas utiliser une validation AC 400 V pour justifier un dimensionnement câble DC seul ; utiliser un module protection DC avec Icc DC explicite si la protection est demandée.",
            "checks": ["Icc DC explicite", "pouvoir de coupure DC", "constante de temps", "tension DC"],
            "severity": "warning",
            "requires_action": False,
        },
    ]

    result = {
        "status": "PASS" if selected.get("compliant") else "WARNING",
        "legacy_cable_status": "OK" if selected.get("compliant") else "NOT_FULLY_COMPLIANT",
        "cable_status": "OK" if selected.get("compliant") else "NOT_FULLY_COMPLIANT",
        "protection_status": "NOT_APPLICABLE_IN_DC_CABLE_ONLY" if not bool(kwargs.get("protection_required")) else "DC_PROTECTION_REQUIRES_EXPLICIT_STUDY",
        "decision_summary": f"Section DC retenue {selected_section:g} mm² — contrainte dimensionnante : {limiting_constraint}.",
        "current": _h110zb_v6_round(ib_a, 3),
        "design_current_a": _h110zb_v6_round(ib_a, 3),
        "required_current_with_margin_a": _h110zb_v6_round(required_current_a, 3),
        "derived_power_kw": _h110zb_v6_round(input_mode_summary.get("power_kw"), 4),
        "apparent_power_kva": None,
        "global_correction_factor": global_k,
        "correction_factors": {
            "ampacity_table_source": table_id,
            "ampacity_table_selection_letter": column,
            "ampacity_table_method_label": method_label,
            "ampacity_table_conductor_material": material,
            "ampacity_table_insulation_type": insulation_label,
            "ampacity_table_loaded_conductors": 2,
            "ampacity_table_available_sections_mm2": [s for s in _H110ZB_V6_SECTIONS_MM2 if table.get(s, {}).get(column) is not None],
            "ampacity_table_min_section_mm2": min(s for s in _H110ZB_V6_SECTIONS_MM2 if table.get(s, {}).get(column) is not None),
            "ampacity_table_max_section_mm2": max(s for s in _H110ZB_V6_SECTIONS_MM2 if table.get(s, {}).get(column) is not None),
            "ampacity_table_entry_count": len([s for s in _H110ZB_V6_SECTIONS_MM2 if table.get(s, {}).get(column) is not None]),
            "K_temperature": k_temp,
            "K_grouping": k_group,
            "K_parallel": parallel,
            "global_correction_factor": global_k,
            "temperature_reference_c": 30,
            "ambient_temperature_c": ambient_c,
            "grouped_circuits": grouped_circuits,
        },
        "selected_cable": {
            "section_mm2": selected_section,
            "unit_section_mm2": selected_section,
            "parallel_count": parallel,
            "parallel_cables": parallel,
            "base_ampacity_a": _h110zb_v6_round(selected_base_ampacity, 2),
            "corrected_ampacity_total_a": _h110zb_v6_round(selected_iz, 2),
            "ampacity_a": _h110zb_v6_round(selected_iz, 2),
            "design_current_a": _h110zb_v6_round(ib_a, 3),
            "required_current_a": _h110zb_v6_round(required_current_a, 3),
            "ampacity_margin_percent": _h110zb_v6_round(thermal_margin, 2),
            "thermal_margin_percent": _h110zb_v6_round(thermal_margin, 2),
            "voltage_drop_percent": _h110zb_v6_round(selected_drop, 4),
            "voltage_drop_v": selected.get("voltage_drop_v"),
            "limiting_constraint": limiting_constraint,
            "composition_display": display,
            "cable_composition_display": display,
            "table_source": table_id,
            "table_column": column,
        },
        "optimized_cable": {
            "section_mm2": selected_section,
            "ampacity_a": _h110zb_v6_round(selected_iz, 2),
            "voltage_drop_percent": _h110zb_v6_round(selected_drop, 4),
            "composition_display": display,
            "limiting_constraint": limiting_constraint,
        },
        "evaluated_options_count": len(evaluated),
        "evaluated_options": evaluated,
        "compliant_options": [item for item in evaluated if item.get("compliant")],
        "field_ranked_alternatives": [item for item in evaluated if item.get("section_mm2", 0) >= selected_section][:4],
        "comparative_analysis": {
            "section_thermal_min_mm2": min_thermal_section,
            "section_voltage_drop_min_mm2": min_drop_section,
            "selected_by": limiting_constraint,
            "no_hidden_margin": future_margin_percent == 0,
        },
        "recommendations": [
            f"Contrainte dimensionnante : {limiting_constraint}.",
            "Pour les gros départs 48 V DC, la chute de tension peut dimensionner plus sévèrement que l'ampacité thermique.",
            "Valider la fiche fabricant si le câble réel, la pose ou la température admissible diffèrent de la table IEC utilisée.",
        ] + warnings,
        "calculation_method_notes": [
            "Calcul DC natif H1.10ZB V6 : pas de cosφ, pas de kVA, pas de régime de neutre AC.",
            "Courant DC calculé selon I = P/U ou I = Pu/(η×U), ou repris directement si courant connu.",
            "Chute de tension DC calculée en boucle +/− avec deux conducteurs chargés.",
        ],
        "references": recommendation_refs,
        "input_summary": {
            **input_mode_summary,
            "voltage_v": voltage,
            "frequency_hz": None,
            "system_type": "dc",
            "current_type": "DC",
            "neutral_present": False,
            "power_factor": 1.0,
            "efficiency": input_mode_summary.get("efficiency", _h110zb_v6_float(kwargs.get("efficiency"), 1.0)),
            "conductor_material": material,
            "insulation_type": insulation_label,
            "installation_method": _h110zb_v6_pick(kwargs, "installation_method", "installation_reference_method", default="F"),
            "installation_reference_method": method_label,
            "ambient_temperature_c": ambient_c,
            "grouped_circuits": grouped_circuits,
            "cable_length_m": length_m,
            "max_voltage_drop_percent": max_drop_percent,
            "future_margin_percent": future_margin_percent,
            "parallel_cables": parallel,
            "harmonic_data_mode": "unavailable",
            "thdi_percent": 0,
        },
        "status_reason": f"DC cable-only calculation resolved with native DC layer. Selected by {limiting_constraint}.",
        "input_parameters": dict(kwargs),
        "harmonic_data_mode": "unavailable",
        "harmonic_assessment": {
            "applicability": "NOT_APPLICABLE_IN_DC",
            "message": "Analyse harmonique AC non applicable au calcul câble DC seul.",
        },
        "fault_duration_determination": {
            "applicability": "NOT_REQUIRED_FOR_DC_CABLE_ONLY",
            "message": "Tenue court-circuit/protection DC à traiter dans le module protection DC avec Icc explicite.",
        },
        "short_circuit_schneider_a50": {
            "applicability": "NOT_APPLICABLE_IN_DC_CABLE_ONLY",
            "reference": "Schneider A50 / AC 400 V",
            "message": "Référence AC déclassée : non utilisée pour dimensionner un câble DC seul.",
        },
        "breaking_capacity_schneider_check": {
            "applicability": "NOT_APPLICABLE_IN_DC_CABLE_ONLY",
            "message": "Pouvoir de coupure DC non validé dans le module câble seul.",
        },
        "icc_aval_max_ka": None,
        "icc_min_end_ka": None,
        "icc_min_end_calculation": None,
        "icc_amont_input_ka": kwargs.get("fault_current_ka"),
        "effective_icc_amont_ka": kwargs.get("fault_current_ka"),
        "icc_amont_calculation": "Non requis pour DC câble seul.",
        "cable_normative_recommendations": normative,
        "normative_recommendations": normative,
        "cable_protection_handoff": {
            "required": bool(kwargs.get("protection_required")),
            "status": "NOT_REQUIRED_IN_CABLE_ONLY" if not bool(kwargs.get("protection_required")) else "DC_PROTECTION_MODULE_REQUIRED",
            "message": "Le dimensionnement câble DC est séparé de la validation protection DC.",
        },
        "protection_handoff": {
            "required": bool(kwargs.get("protection_required")),
            "status": "NOT_REQUIRED_IN_CABLE_ONLY" if not bool(kwargs.get("protection_required")) else "DC_PROTECTION_MODULE_REQUIRED",
        },
        "cable_circuit_composition": {
            "available": True,
            "display": display,
            "unit_section_mm2": selected_section,
            "parallel_circuits": parallel,
            "active_conductors_per_parallel_circuit": 2,
            "current_type": "DC",
            "system_type": "dc",
            "neutral_present": False,
            "topology": "DC deux polarités +/−",
            "conductor_material": material,
            "insulation_type": insulation_label,
        },
        "cable_result_explanation": {
            "ib_a": _h110zb_v6_round(ib_a, 3),
            "selected_section_mm2": selected_section,
            "base_ampacity_a": _h110zb_v6_round(selected_base_ampacity, 2),
            "corrected_ampacity_total_a": _h110zb_v6_round(selected_iz, 2),
            "global_correction_factor": global_k,
            "thermal_margin_percent": _h110zb_v6_round(thermal_margin, 2),
            "thermal_margin_formula": "(Iz corrigé - Ib retenu) / Ib retenu × 100",
            "thermal_margin_formula_values": f"({selected_iz:.2f} - {required_current_a:.2f}) / {required_current_a:.2f} × 100",
            "thermal_criterion": "Ib retenu ≤ Iz corrigé",
            "thermal_criterion_ok": selected_iz >= required_current_a,
            "voltage_drop_percent": _h110zb_v6_round(selected_drop, 4),
            "voltage_drop_formula": "ΔU% = 2 × ρ × L × I / (S × n_parallel × U) × 100",
            "voltage_drop_formula_values": f"2 × {rho} × {length_m} × {required_current_a:.3f} / ({selected_section:g} × {parallel} × {voltage}) × 100",
            "voltage_drop_criterion": f"ΔU ≤ {max_drop_percent:g} %",
            "voltage_drop_criterion_ok": selected_drop <= max_drop_percent,
            "selection_rule": "Retenir la première section IEC normalisée satisfaisant simultanément Iz corrigé ≥ Ib retenu et ΔU DC ≤ limite.",
            "limiting_constraint": limiting_constraint,
            "section_thermal_min_mm2": min_thermal_section,
            "section_voltage_drop_min_mm2": min_drop_section,
            "references": recommendation_refs,
        },
        "cable_engineering_warnings": warnings,
        "dc_engine_traceability": {
            "engine_layer": "H1.10ZB_V6_NATIVE_DC_CABLE_SIZING",
            "tables_covered": ["B.52.10 Cu PVC", "B.52.11 Al PVC", "B.52.12 Cu XLPE/EPR", "B.52.13 Al XLPE/EPR"],
            "material": material,
            "insulation_label": insulation_label,
            "table_source": table_id,
            "table_column": column,
            "method_label": method_label,
            "rho_ohm_mm2_per_m": rho,
            "rho_source": rho_source,
            "current_used_for_voltage_drop_a": _h110zb_v6_round(required_current_a, 3),
            "future_margin_percent": future_margin_percent,
            "hidden_margin_applied": False,
        },
    }
    return result

def run_premium_cable_sizing(*args: _H110ZBAny, **kwargs: _H110ZBAny) -> dict[str, _H110ZBAny]:
    current_type = _h110zb_v6_norm_text(_h110zb_v6_pick(kwargs, "current_type", default="AC"), "AC")
    if current_type == "dc":
        return _h110zb_v6_run_dc_cable_sizing(**kwargs)
    return _H110ZB_V6_PREVIOUS_RUN_PREMIUM_CABLE_SIZING(*args, **kwargs)

# === H1.10ZB V6 DC ENGINE RELIABILITY TABLES + NATIVE DC WRAPPER END ===

# === BLOCK4 H1.10ZC V3 START ===
# DC result classification, not deletion.
# This wrapper keeps Schneider A50 in the project, but excludes it from active DC cable-only validation.

_H110ZC_V3_PREVIOUS_RUN_PREMIUM_CABLE_SIZING = run_premium_cable_sizing


def _h110zc_v3_as_dict(value):
    return value if isinstance(value, dict) else {}


def _h110zc_v3_is_dc_value(value):
    return str(value or "").strip().lower() == "dc"


def _h110zc_v3_is_dc_cable_only(result, kwargs):
    root = _h110zc_v3_as_dict(result)
    input_summary = _h110zc_v3_as_dict(root.get("input_summary"))
    current_type = kwargs.get("current_type", root.get("current_type", input_summary.get("current_type")))
    system_type = kwargs.get("system_type", root.get("system_type", input_summary.get("system_type")))
    study_scope = kwargs.get("study_scope", root.get("study_scope", input_summary.get("study_scope", "cable_only")))
    protection_required = kwargs.get("protection_required", root.get("protection_required", input_summary.get("protection_required", False)))
    return (
        (_h110zc_v3_is_dc_value(current_type) or _h110zc_v3_is_dc_value(system_type))
        and str(study_scope or "cable_only") == "cable_only"
        and bool(protection_required) is False
    )


def _h110zc_v3_contains_a50(value):
    if isinstance(value, str):
        low = value.lower()
        return "a50" in low or "ac 400" in low or "400 v" in low and "schneider" in low
    if isinstance(value, dict):
        return any(_h110zc_v3_contains_a50(v) for v in value.values())
    if isinstance(value, list):
        return any(_h110zc_v3_contains_a50(v) for v in value)
    return False


def _h110zc_v3_clone_reference(value, source_path):
    if isinstance(value, dict):
        out = dict(value)
    else:
        out = {"reference": str(value)}
    out.setdefault("source_path", source_path)
    out["classification"] = "EXCLUDED_FROM_DC_CABLE_ONLY_VALIDATION"
    out["applicability"] = "NOT_APPLICABLE_IN_DC_CABLE_ONLY"
    out["active_validation"] = False
    out.setdefault(
        "reason",
        "Reference AC/protection conservee dans le projet, mais non utilisable comme preuve active pour un dimensionnement cable DC seul.",
    )
    return out


def _h110zc_v3_filter_active_list(items, source_path, excluded):
    if not isinstance(items, list):
        return items
    kept = []
    for index, item in enumerate(items):
        if _h110zc_v3_contains_a50(item):
            excluded.append(_h110zc_v3_clone_reference(item, f"{source_path}[{index}]"))
        else:
            kept.append(item)
    return kept


def _h110zc_v3_pick_first_number(*values):
    for value in values:
        if value is None:
            continue
        try:
            n = float(value)
        except Exception:
            continue
        if n > 0:
            return n
    return None


def _h110zc_v3_pick_section(root):
    root = _h110zc_v3_as_dict(root)
    selected = _h110zc_v3_as_dict(root.get("selected_cable"))
    optimized = _h110zc_v3_as_dict(root.get("optimized_cable"))
    explanation = _h110zc_v3_as_dict(root.get("cable_result_explanation"))
    composition = _h110zc_v3_as_dict(root.get("cable_circuit_composition"))
    return _h110zc_v3_pick_first_number(
        explanation.get("selected_section_mm2"),
        selected.get("section_mm2"),
        selected.get("section"),
        optimized.get("section_mm2"),
        optimized.get("section"),
        root.get("section_mm2"),
        composition.get("unit_section_mm2"),
    )


def _h110zc_v3_pick_text(*values):
    for value in values:
        if value is None:
            continue
        text = str(value).strip()
        if text:
            return text
    return None


def _h110zc_v3_normalize_material_label(value):
    low = str(value or "copper").strip().lower()
    if low in {"al", "alu", "aluminium", "aluminum"}:
        return "Al"
    return "Cu"


def _h110zc_v3_normalize_insulation_label(value):
    low = str(value or "xlpe").strip().lower()
    if "pvc" in low:
        return "PVC 70 degC"
    if "epr" in low:
        return "EPR 90 degC"
    if "xlpe" in low or "pr" in low:
        return "XLPE/EPR 90 degC"
    return f"{str(value)} - fiche fabricant requise"


def _h110zc_v3_ensure_dc_composition(root):
    input_summary = _h110zc_v3_as_dict(root.get("input_summary"))
    selected = _h110zc_v3_as_dict(root.get("selected_cable"))
    optimized = _h110zc_v3_as_dict(root.get("optimized_cable"))
    section = _h110zc_v3_pick_section(root)
    parallel = int(_h110zc_v3_pick_first_number(
        root.get("parallel_cables"),
        input_summary.get("parallel_cables"),
        selected.get("parallel_cables"),
        selected.get("parallel_count"),
        optimized.get("parallel_cables"),
        optimized.get("parallel_count"),
    ) or 1)
    material = _h110zc_v3_normalize_material_label(_h110zc_v3_pick_text(input_summary.get("conductor_material"), selected.get("conductor_material"), root.get("conductor_material")))
    insulation = _h110zc_v3_normalize_insulation_label(_h110zc_v3_pick_text(input_summary.get("insulation_type"), selected.get("insulation_type"), root.get("insulation_type")))
    if section:
        section_text = str(int(section)) if abs(section - round(section)) < 1e-9 else f"{section:g}"
        if parallel > 1:
            display = f"{parallel} circuits DC en parallele : conducteur + / conducteur - = {parallel} x 2 x 1C x {section_text} mm2 {material} {insulation}"
        else:
            display = f"1 circuit DC : conducteur + / conducteur - = 2 x 1C x {section_text} mm2 {material} {insulation}"
        available = True
        unit_section = section
    else:
        display = "Circuit DC deux polarites : conducteur + / conducteur - ; section unitaire non detectee"
        available = False
        unit_section = None
    root["cable_circuit_composition"] = {
        **_h110zc_v3_as_dict(root.get("cable_circuit_composition")),
        "available": available,
        "display": display,
        "unit_section_mm2": unit_section,
        "parallel_circuits": parallel,
        "active_conductors_per_parallel_circuit": 2,
        "current_type": "DC",
        "system_type": "dc",
        "neutral_present": False,
        "topology": "DC deux polarites (+ / -)",
        "active_conductors": ["positive_pole", "negative_pole"],
    }


def _h110zc_v3_ensure_dc_sources(root):
    existing = _h110zc_v3_as_dict(root.get("dc_calculation_source"))
    factors = _h110zc_v3_as_dict(root.get("correction_factors"))
    selected = _h110zc_v3_as_dict(root.get("selected_cable"))
    optimized = _h110zc_v3_as_dict(root.get("optimized_cable"))
    explanation = _h110zc_v3_as_dict(root.get("cable_result_explanation"))
    voltage_drop_details = _h110zc_v3_as_dict(
        selected.get("voltage_drop_details") or optimized.get("voltage_drop_details") or root.get("voltage_drop_details")
    )
    root["dc_calculation_source"] = {
        **existing,
        "active": True,
        "scope": "DC_CABLE_ONLY",
        "ampacity_basis": existing.get("ampacity_basis") or factors.get("ampacity_table_source") or "IEC_60364_5_52_B52_10_B52_11_B52_12_B52_13_EFG_EXTENDED",
        "ampacity_methods": existing.get("ampacity_methods") or ["E", "F", "G"],
        "covered_insulation_families": existing.get("covered_insulation_families") or ["PVC 70 degC", "XLPE 90 degC", "EPR 90 degC"],
        "covered_materials": existing.get("covered_materials") or ["copper", "aluminium"],
        "max_standard_section_mm2": existing.get("max_standard_section_mm2") or 630,
        "loaded_conductors": 2,
        "voltage_drop_formula": "DeltaU_percent = 2 x rho x L x I / (S x n_parallel x U) x 100",
        "voltage_drop_clause": "IEC 60364-5-52 clause 525",
        "advanced_ampacity_reference": "IEC 60287-1-1 if manufacturer-specific calculation is required",
        "lvdc_context_reference": "IEC TR 63282 - LVDC context up to 1500 V DC",
        "voltage_drop_details": voltage_drop_details,
        "selection_rule": explanation.get("selection_rule") or "Retenir la premiere section normalisee satisfaisant Iz corrige >= Ib retenu et DeltaU DC <= limite declaree.",
    }
    refs = [
        "IEC 60364-5-52 B.52.10/B.52.11/B.52.12/B.52.13 - ampacite E/F/G",
        "IEC 60364-5-52 clause 525 - chute de tension",
        "IEC 60287-1-1 - calcul avance du courant admissible si fiche fabricant requise",
        "IEC TR 63282 - contexte LVDC jusqu'a 1500 V DC",
    ]
    # Keep active references DC-only and without A50.
    cleaned_root_refs = []
    for ref in root.get("references") if isinstance(root.get("references"), list) else []:
        if not _h110zc_v3_contains_a50(ref) and ref not in cleaned_root_refs:
            cleaned_root_refs.append(ref)
    for ref in refs:
        if ref not in cleaned_root_refs:
            cleaned_root_refs.append(ref)
    root["references"] = cleaned_root_refs
    expl = _h110zc_v3_as_dict(root.get("cable_result_explanation"))
    expl_refs = []
    for ref in expl.get("references") if isinstance(expl.get("references"), list) else []:
        if not _h110zc_v3_contains_a50(ref) and ref not in expl_refs:
            expl_refs.append(ref)
    for ref in refs:
        if ref not in expl_refs:
            expl_refs.append(ref)
    expl["references"] = expl_refs
    root["cable_result_explanation"] = expl


def _h110zc_v3_active_dc_recommendations(root, excluded):
    dc_refs = [
        {
            "scope": "dc_cable_sizing",
            "reference": "IEC 60364-5-52 B.52.10/B.52.11/B.52.12/B.52.13",
            "context": "Courant admissible des cables DC selon table E/F/G",
            "applicability": "APPLICABLE",
            "recommendation": "Verifier la methode de pose, le materiau, l'isolant, le groupement, la temperature et la section maximale de 630 mm2 avant validation terrain.",
            "severity": "info",
            "requires_action": False,
        },
        {
            "scope": "dc_voltage_drop",
            "reference": "IEC 60364-5-52 clause 525",
            "context": "Chute de tension DC",
            "applicability": "APPLICABLE",
            "recommendation": "Verifier DeltaU% = 2 x rho x L x I / (S x n_parallel x U) x 100 avec la limite declaree et la tension DC nominale.",
            "severity": "info",
            "requires_action": False,
        },
        {
            "scope": "lvdc_context",
            "reference": "IEC TR 63282",
            "context": "Systemes LVDC jusqu'a 1500 V DC",
            "applicability": "APPLICABLE",
            "recommendation": "Utiliser ce contexte pour distinguer le dimensionnement DC des validations AC/protection.",
            "severity": "info",
            "requires_action": False,
        },
    ]
    for key in ("cable_normative_recommendations", "normative_recommendations"):
        current = root.get(key)
        current = current if isinstance(current, list) else []
        filtered = _h110zc_v3_filter_active_list(current, key, excluded)
        # Keep existing non-A50 recommendations, then add/merge DC essentials.
        seen = set()
        merged = []
        for item in filtered + dc_refs:
            marker = repr(item)
            if marker not in seen:
                seen.add(marker)
                merged.append(item)
        root[key] = merged


def _h110zc_v3_classify_a50_for_dc_cable_only(root):
    excluded = []
    # Top-level references are active references: remove A50 from there and preserve it under excluded_ac_protection_references.
    root["references"] = _h110zc_v3_filter_active_list(root.get("references"), "references", excluded) if isinstance(root.get("references"), list) else root.get("references", [])
    _h110zc_v3_active_dc_recommendations(root, excluded)
    a50 = root.get("short_circuit_schneider_a50")
    if a50 is not None:
        excluded.append(_h110zc_v3_clone_reference(a50, "short_circuit_schneider_a50"))
    root["short_circuit_schneider_a50"] = {
        "status": "NOT_APPLICABLE_IN_DC_CABLE_ONLY",
        "applicability": "NOT_APPLICABLE_IN_DC_CABLE_ONLY",
        "active_validation": False,
        "reference_family": "NOT_APPLICABLE_IN_DC_CABLE_ONLY - Schneider A50 / AC 400 V",
        "reason": "Reference AC/protection conservee, mais non applicable comme validation principale d'un dimensionnement cable DC seul.",
        "redirect": "Utiliser un module protection DC avec Icc DC explicite si la protection est demandee.",
    }
    # Deduplicate excluded references.
    dedup = []
    seen = set()
    for item in root.get("excluded_ac_protection_references", []) if isinstance(root.get("excluded_ac_protection_references"), list) else []:
        if _h110zc_v3_contains_a50(item):
            excluded.append(_h110zc_v3_clone_reference(item, "excluded_ac_protection_references"))
    for item in excluded:
        marker = repr(item)
        if marker not in seen:
            seen.add(marker)
            dedup.append(item)
    root["excluded_ac_protection_references"] = dedup
    root["dc_excluded_reference_policy"] = {
        "policy": "CLASSIFY_NOT_DELETE",
        "a50_kept_in_project": True,
        "a50_active_in_dc_cable_only": False,
        "a50_location": "excluded_ac_protection_references and short_circuit_schneider_a50 classified object",
    }


def _h110zc_v3_normalize_dc_result(root):
    input_summary = _h110zc_v3_as_dict(root.get("input_summary"))
    input_summary["current_type"] = "DC"
    input_summary["system_type"] = "dc"
    input_summary["neutral_present"] = False
    input_summary["power_factor"] = 1.0
    input_summary["power_kva"] = None
    input_summary["apparent_power_kva"] = None
    root["input_summary"] = input_summary
    root["power_kva"] = None
    root["apparent_power_kva"] = None
    root["protection_status"] = "NOT_REQUESTED"
    root["protection_required"] = False
    root["study_scope"] = "cable_only"
    root["dc_result_context"] = {
        "scope": "DC_CABLE_ONLY",
        "protection_validation": "not_requested",
        "short_circuit_ac_references": "classified_not_deleted",
    }
    _h110zc_v3_ensure_dc_composition(root)
    _h110zc_v3_ensure_dc_sources(root)
    _h110zc_v3_classify_a50_for_dc_cable_only(root)
    return root


def run_premium_cable_sizing(*args, **kwargs):
    result = _H110ZC_V3_PREVIOUS_RUN_PREMIUM_CABLE_SIZING(*args, **kwargs)
    if not isinstance(result, dict):
        return result
    if _h110zc_v3_is_dc_cable_only(result, kwargs):
        return _h110zc_v3_normalize_dc_result(result)
    return result

# === BLOCK4 H1.10ZC V3 END ===

# === BLOCK4 H1.10ZD V4 START ===
# DC formatting wrapper: typographic cleanup + stable DC display fields.
import re

# It does not modify AC behavior and does not change the H1.10ZB/H1.10ZC DC calculation tables.

_H110ZD_V4_PREVIOUS_RUN_PREMIUM_CABLE_SIZING = run_premium_cable_sizing


def _h110zd_v4_as_dict(value):
    return value if isinstance(value, dict) else {}


def _h110zd_v4_pick_number(*values):
    for value in values:
        if value is None:
            continue
        try:
            number = float(value)
        except Exception:
            continue
        if number > 0:
            return number
    return None


def _h110zd_v4_pick_text(*values):
    for value in values:
        if value is None:
            continue
        text = str(value).strip()
        if text:
            return text
    return None


def _h110zd_v4_is_dc_value(value):
    return str(value or "").strip().lower() == "dc"


def _h110zd_v4_is_dc_cable_only(result, kwargs):
    root = _h110zd_v4_as_dict(result)
    input_summary = _h110zd_v4_as_dict(root.get("input_summary"))
    current_type = kwargs.get("current_type", root.get("current_type", input_summary.get("current_type")))
    system_type = kwargs.get("system_type", root.get("system_type", input_summary.get("system_type")))
    study_scope = kwargs.get("study_scope", root.get("study_scope", input_summary.get("study_scope", "cable_only")))
    protection_required = kwargs.get("protection_required", root.get("protection_required", input_summary.get("protection_required", False)))
    return ((_h110zd_v4_is_dc_value(current_type) or _h110zd_v4_is_dc_value(system_type)) and str(study_scope or "cable_only") == "cable_only" and bool(protection_required) is False)


def _h110zd_v4_format_section(value):
    number = _h110zd_v4_pick_number(value)
    if number is None:
        return None
    if abs(number - round(number)) < 1e-9:
        return str(int(round(number)))
    return f"{number:g}"


def _h110zd_v4_material_label(value):
    low = str(value or "copper").strip().lower()
    if low in {"al", "alu", "aluminium", "aluminum"}:
        return "Al"
    return "Cu"


def _h110zd_v4_insulation_label(value):
    low = str(value or "xlpe").strip().lower()
    if "pvc" in low:
        return "PVC 70 °C"
    if "epr" in low:
        return "EPR 90 °C"
    if "xlpe" in low or "pr" in low:
        return "XLPE/EPR 90 °C"
    raw = str(value or "isolant spécifique").strip()
    return f"{raw} — fiche fabricant requise"


def _h110zd_v4_clean_string(value):
    if not isinstance(value, str):
        return value
    text = value
    # Sortie DC lisible et stable pour l'UI et les audits: signes, unités, espaces et termes métier.
    replacements = [
        ("−", "-"),
        ("mm2", "mm²"),
        ("MM2", "mm²"),
        ("degC", "°C"),
        ("deg C", "°C"),
        (" degC", " °C"),
        ("en parallele", "en parallèle"),
        ("parallel", "parallèle"),
        ("polarites", "polarités"),
        ("DeltaU", "ΔU"),
        ("Delta U", "ΔU"),
        ("Protection et court-circuit DC", "Protection et court-circuit en courant continu"),
        ("protection et court-circuit DC", "protection et court-circuit en courant continu"),
        ("Court-circuit DC", "Court-circuit en courant continu"),
        ("court-circuit DC", "court-circuit en courant continu"),
    ]
    for old, new in replacements:
        text = text.replace(old, new)
    text = re.sub(r"\b1circuit\b", "1 circuit", text, flags=re.I)
    text = text.replace("circuitDC", "circuit DC").replace("circuit DCen", "circuit DC en")
    text = text.replace("conducteur+", "conducteur +").replace("conducteur-", "conducteur -")
    text = text.replace("+/", "+ /").replace("/+", "/ +").replace("/-", "/ -")
    text = text.replace("/conducteur", "/ conducteur")
    text = re.sub(r"conducteur\s*\+", "conducteur +", text)
    text = re.sub(r"conducteur\s*-", "conducteur -", text)
    text = re.sub(r"\s*/\s*", " / ", text)
    text = re.sub(r"conducteur \+\s*/\s*conducteur -", "conducteur + / conducteur -", text)
    text = re.sub(r"\b([0-9]+(?:[\.,][0-9]+)?)\s*x\s*", r"\1 × ", text)
    text = re.sub(r"\sx\s", " × ", text)
    text = re.sub(r"\bx(?=\d|1C)", "× ", text)
    text = re.sub(r"(?<=\d)x(?=\d|\s*1C)", " × ", text)
    text = re.sub(r"\s*×\s*", " × ", text)
    text = re.sub(r"(?<=\d)mm²", " mm²", text)
    text = re.sub(r"(?<=\d)\s*°C", " °C", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text

def _h110zd_v4_clean_recursive(value):
    if isinstance(value, str):
        return _h110zd_v4_clean_string(value)
    if isinstance(value, dict):
        return {k: _h110zd_v4_clean_recursive(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_h110zd_v4_clean_recursive(v) for v in value]
    return value


def _h110zd_v4_pick_section(root):
    selected = _h110zd_v4_as_dict(root.get("selected_cable"))
    optimized = _h110zd_v4_as_dict(root.get("optimized_cable"))
    explanation = _h110zd_v4_as_dict(root.get("cable_result_explanation"))
    composition = _h110zd_v4_as_dict(root.get("cable_circuit_composition"))
    return _h110zd_v4_pick_number(explanation.get("selected_section_mm2"), explanation.get("section_mm2"), selected.get("section_mm2"), selected.get("section"), optimized.get("section_mm2"), optimized.get("section"), composition.get("unit_section_mm2"), root.get("section_mm2"))


def _h110zd_v4_pick_parallel(root):
    input_summary = _h110zd_v4_as_dict(root.get("input_summary"))
    selected = _h110zd_v4_as_dict(root.get("selected_cable"))
    optimized = _h110zd_v4_as_dict(root.get("optimized_cable"))
    n = _h110zd_v4_pick_number(root.get("parallel_cables_per_polarity"), root.get("number_of_parallel_cables"), root.get("parallel_cables"), input_summary.get("parallel_cables_per_polarity"), input_summary.get("number_of_parallel_cables"), input_summary.get("parallel_cables"), selected.get("parallel_cables_per_polarity"), selected.get("number_of_parallel_cables"), selected.get("parallel_cables"), selected.get("parallel_count"), optimized.get("parallel_cables"), optimized.get("parallel_count"))
    return max(1, int(round(n or 1)))


def _h110zd_v4_ensure_clean_dc_composition(root, kwargs=None):
    kwargs = kwargs or {}
    input_summary = _h110zd_v4_as_dict(root.get("input_summary"))
    selected = _h110zd_v4_as_dict(root.get("selected_cable"))
    composition = _h110zd_v4_as_dict(root.get("cable_circuit_composition"))
    section = _h110zd_v4_pick_section(root)
    parallel = _h110zd_v4_pick_parallel(root)
    material = _h110zd_v4_material_label(_h110zd_v4_pick_text(kwargs.get("conductor_material"), kwargs.get("material"), input_summary.get("conductor_material"), input_summary.get("material"), selected.get("conductor_material"), root.get("conductor_material"), root.get("material")))
    insulation = _h110zd_v4_insulation_label(_h110zd_v4_pick_text(kwargs.get("insulation_type"), kwargs.get("cable_insulation"), input_summary.get("insulation_type"), input_summary.get("cable_insulation"), selected.get("insulation_type"), root.get("insulation_type"), root.get("cable_insulation")))
    section_text = _h110zd_v4_format_section(section)
    if section_text:
        if parallel > 1:
            display = f"{parallel} circuits DC en parallèle : conducteur + / conducteur - = {parallel} × 2 × 1C × {section_text} mm² {material} {insulation}"
        else:
            display = f"1 circuit DC : conducteur + / conducteur - = 2 × 1C × {section_text} mm² {material} {insulation}"
        available = True
        unit_section = section
    else:
        display = "Circuit DC deux polarités : conducteur + / conducteur - ; section unitaire non détectée"
        available = False
        unit_section = None
    root["cable_circuit_composition"] = {**composition, "available": available, "display": _h110zd_v4_clean_string(display), "unit_section_mm2": unit_section, "parallel_circuits": parallel, "active_conductors_per_parallel_circuit": 2, "total_single_core_conductors": parallel * 2, "current_type": "DC", "system_type": "dc", "neutral_present": False, "topology": "DC deux polarités (+ / -)", "active_conductors": ["positive_pole", "negative_pole"], "format_policy": "H1.10ZD_V4_CLEAN_DISPLAY"}


def _h110zd_v4_ensure_frontend_traceability_payload(root):
    factors = _h110zd_v4_as_dict(root.get("correction_factors"))
    source = _h110zd_v4_as_dict(root.get("dc_calculation_source"))
    trace = _h110zd_v4_as_dict(root.get("dc_engine_traceability"))
    explanation = _h110zd_v4_as_dict(root.get("cable_result_explanation"))
    selected = _h110zd_v4_as_dict(root.get("selected_cable"))
    optimized = _h110zd_v4_as_dict(root.get("optimized_cable"))
    table_source = factors.get("ampacity_table_source") or trace.get("ampacity_table_source") or source.get("ampacity_basis") or explanation.get("ampacity_table_source") or "IEC_60364_5_52_B52_10_B52_11_B52_12_B52_13_EFG_EXTENDED"
    voltage_drop_formula = trace.get("voltage_drop_formula") or source.get("voltage_drop_formula") or "ΔU% = 2 × ρ × L × I / (S × n_parallel × U) × 100"
    limiting_constraint = explanation.get("limiting_constraint") or selected.get("limiting_constraint") or optimized.get("limiting_constraint") or root.get("limiting_constraint")
    root["dc_engine_traceability"] = {**trace, "active": True, "display_ready": True, "ampacity_table_source": _h110zd_v4_clean_string(str(table_source)), "voltage_drop_formula": _h110zd_v4_clean_string(str(voltage_drop_formula)), "limiting_constraint": _h110zd_v4_clean_string(str(limiting_constraint)) if limiting_constraint else None, "composition_display": _h110zd_v4_as_dict(root.get("cable_circuit_composition")).get("display")}
    refs = root.get("dc_source_references")
    if not isinstance(refs, list) or not refs:
        refs = ["IEC 60364-5-52 B.52.10/B.52.11/B.52.12/B.52.13 — ampacité E/F/G", "IEC 60364-5-52 clause 525 — chute de tension", "IEC 60287-1-1 — calcul avancé du courant admissible si fiche fabricant requise", "IEC TR 63282 — contexte LVDC jusqu'à 1500 V DC"]
    root["dc_source_references"] = _h110zd_v4_clean_recursive(refs)
    explanation["limiting_constraint"] = _h110zd_v4_clean_string(str(limiting_constraint)) if limiting_constraint else explanation.get("limiting_constraint")
    root["cable_result_explanation"] = explanation
    root["power_kva"] = None
    root["apparent_power_kva"] = None
    input_summary = _h110zd_v4_as_dict(root.get("input_summary"))
    input_summary["power_kva"] = None
    input_summary["apparent_power_kva"] = None
    root["input_summary"] = input_summary


def _h110zd_v4_normalize_dc_result(root, kwargs=None):
    cleaned = _h110zd_v4_clean_recursive(root)
    if isinstance(cleaned, dict):
        root = cleaned
    _h110zd_v4_ensure_clean_dc_composition(root, kwargs or {})
    _h110zd_v4_ensure_frontend_traceability_payload(root)
    return _h110zd_v4_clean_recursive(root)


def run_premium_cable_sizing(*args, **kwargs):
    result = _H110ZD_V4_PREVIOUS_RUN_PREMIUM_CABLE_SIZING(*args, **kwargs)
    if not isinstance(result, dict):
        return result
    if _h110zd_v4_is_dc_cable_only(result, kwargs):
        return _h110zd_v4_normalize_dc_result(result, kwargs)
    return result

# === BLOCK4 H1.10ZD V4 END ===

# --- BEGIN BLOCK4 H1.10ZH V5 AC DC-ONLY OUTPUT SCRUB HOTFIX ---
# H1.10ZH V5: AC output scrub only. No numerical calculation changes.
# Removes DC-only qualification entries from AC result payloads while preserving them for DC.

_H110ZH_V5_PREVIOUS_RUN_PREMIUM_CABLE_SIZING = run_premium_cable_sizing


def _h110zh_v5_as_lower_text(value):
    try:
        return str(value).lower()
    except Exception:
        return ""


def _h110zh_v5_is_dc_value(value):
    text = _h110zh_v5_as_lower_text(value).strip()
    return text in {"dc", "direct_current", "direct current", "courant continu", "cc"}


def _h110zh_v5_get_nested(mapping, *keys):
    cur = mapping
    for key in keys:
        if not isinstance(cur, dict):
            return None
        cur = cur.get(key)
    return cur


def _h110zh_v5_request_is_dc(args, kwargs, result):
    # Explicit request fields have priority.
    for key in ("current_type", "type_current", "supply_type", "system_type"):
        if key in kwargs and _h110zh_v5_is_dc_value(kwargs.get(key)):
            return True
    # Some callers may pass one positional dict.
    if args:
        first = args[0]
        if isinstance(first, dict):
            for key in ("current_type", "type_current", "supply_type", "system_type"):
                if _h110zh_v5_is_dc_value(first.get(key)):
                    return True
    # Result-side detection, for safety.
    if isinstance(result, dict):
        for path in (
            ("input_summary", "current_type"),
            ("input_summary", "system_type"),
            ("request_summary", "current_type"),
            ("request_summary", "system_type"),
        ):
            if _h110zh_v5_is_dc_value(_h110zh_v5_get_nested(result, *path)):
                return True
        if result.get("dc_engine_traceability") or result.get("dc_source_references"):
            return True
    return False


def _h110zh_v5_dc_only_ac_pollution_text(value):
    text = _h110zh_v5_as_lower_text(value)
    needles = (
        "application courant continu",
        "courant continu : revue",
        "courant continu: revue",
        "compléter la revue : application courant continu",
        "completer la revue : application courant continu",
        "compléter la revue: application courant continu",
        "completer la revue: application courant continu",
    )
    return any(needle in text for needle in needles)


def _h110zh_v5_is_dc_only_qualification_entry(value):
    if not isinstance(value, dict):
        return False
    # Target only qualification/category/action entries, not arbitrary engineering values.
    joined = " | ".join(
        _h110zh_v5_as_lower_text(value.get(key))
        for key in ("title", "label", "message", "name", "description", "category")
    )
    if not joined.strip():
        return False
    return _h110zh_v5_dc_only_ac_pollution_text(joined)


def _h110zh_v5_scrub_ac_dc_only_entries(value):
    if isinstance(value, list):
        cleaned = []
        for item in value:
            if _h110zh_v5_is_dc_only_qualification_entry(item):
                continue
            cleaned.append(_h110zh_v5_scrub_ac_dc_only_entries(item))
        return cleaned
    if isinstance(value, dict):
        # If an unexpected nested direct object is itself a DC-only qualification entry,
        # return a neutral removed marker instead of leaking the AC/DC pollution.
        if _h110zh_v5_is_dc_only_qualification_entry(value):
            return {
                "status": "REMOVED_FROM_AC_OUTPUT",
                "reason": "DC_ONLY_QUALIFICATION_NOT_APPLICABLE_TO_AC_RESULT",
            }
        return {k: _h110zh_v5_scrub_ac_dc_only_entries(v) for k, v in value.items()}
    return value


def run_premium_cable_sizing(*args, **kwargs):
    result = _H110ZH_V5_PREVIOUS_RUN_PREMIUM_CABLE_SIZING(*args, **kwargs)
    if _h110zh_v5_request_is_dc(args, kwargs, result):
        return result
    return _h110zh_v5_scrub_ac_dc_only_entries(result)

# --- END BLOCK4 H1.10ZH V5 AC DC-ONLY OUTPUT SCRUB HOTFIX ---

# >>> BLOCK4 H1.10ZI V3B AC EXPLICIT USER MARGIN WRAPPER >>>
# Purpose: remove hidden AC current-mode design-current margin from the returned engineering result.
# Rule: for AC input_mode=current_a, Ib retained must be current_a * (1 + explicit_user_margin_percent / 100).
# This wrapper is output-level and AC-only. It preserves DC final lock and does not alter source tables.

_H110ZI_V3B_PREVIOUS_RUN_PREMIUM_CABLE_SIZING = run_premium_cable_sizing


def _h110zi_v3b_float(value, default=None):
    try:
        if value is None or value == "":
            return default
        return float(value)
    except Exception:
        return default


def _h110zi_v3b_get_path(root, dotted, default=None):
    cur = root
    for part in str(dotted).split("."):
        if isinstance(cur, dict):
            cur = cur.get(part, default)
        else:
            return default
    return cur


def _h110zi_v3b_set_if_container(root, path, value):
    try:
        cur = root
        parts = str(path).split(".")
        for part in parts[:-1]:
            if not isinstance(cur, dict):
                return False
            if part not in cur or not isinstance(cur.get(part), dict):
                return False
            cur = cur[part]
        if isinstance(cur, dict):
            cur[parts[-1]] = value
            return True
    except Exception:
        return False
    return False


def _h110zi_v3b_flatten(obj, prefix=""):
    out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = (prefix + "." + str(k)) if prefix else str(k)
            out.extend(_h110zi_v3b_flatten(v, p))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            p = f"{prefix}[{i}]"
            out.extend(_h110zi_v3b_flatten(v, p))
    else:
        out.append((prefix, obj))
    return out


def _h110zi_v3b_is_dc_context(kwargs, result):
    input_summary = result.get("input_summary", {}) if isinstance(result, dict) else {}
    current_type = kwargs.get("current_type", input_summary.get("current_type"))
    system_type = kwargs.get("system_type", input_summary.get("system_type"))
    if str(current_type or "").strip().upper() == "DC":
        return True
    if str(system_type or "").strip().lower() == "dc":
        return True
    return False


def _h110zi_v3b_user_margin_percent(kwargs, result):
    input_summary = result.get("input_summary", {}) if isinstance(result, dict) else {}
    # Only explicit user-facing margin keys are allowed. Default must be 0%.
    for key in (
        "future_margin_percent",
        "design_current_margin_percent",
        "user_margin_percent",
        "margin_percent",
    ):
        if key in kwargs and kwargs.get(key) not in (None, ""):
            return _h110zi_v3b_float(kwargs.get(key), 0.0) or 0.0
        if isinstance(input_summary, dict) and key in input_summary and input_summary.get(key) not in (None, ""):
            return _h110zi_v3b_float(input_summary.get(key), 0.0) or 0.0
    return 0.0


def _h110zi_v3b_is_ac_current_mode(kwargs, result):
    if not isinstance(result, dict):
        return False
    if _h110zi_v3b_is_dc_context(kwargs, result):
        return False
    input_summary = result.get("input_summary", {}) if isinstance(result, dict) else {}
    mode = kwargs.get("input_mode", input_summary.get("input_mode"))
    return str(mode or "").strip().lower() in {"current_a", "current", "ampere", "ampere_a"}


def _h110zi_v3b_extract_input_current(kwargs, result):
    input_summary = result.get("input_summary", {}) if isinstance(result, dict) else {}
    for key in ("current_a", "input_current_a", "declared_current_a"):
        value = kwargs.get(key, None)
        f = _h110zi_v3b_float(value, None)
        if f is not None:
            return f
        if isinstance(input_summary, dict):
            f = _h110zi_v3b_float(input_summary.get(key), None)
            if f is not None:
                return f
    return None


def _h110zi_v3b_extract_previous_ib(result):
    for path in (
        "cable_result_explanation.ib_a",
        "cable_result_explanation.design_current_a",
        "selected_cable.ib_a",
        "selected_cable.design_current_a",
        "input_summary.ib_a",
        "input_summary.design_current_a",
        "ib_a",
        "design_current_a",
    ):
        value = _h110zi_v3b_float(_h110zi_v3b_get_path(result, path), None)
        if value is not None:
            return value, path
    return None, None


def _h110zi_v3b_extract_section(candidate):
    for path in ("section_mm2", "section", "selected_section_mm2", "cable.section_mm2"):
        value = _h110zi_v3b_float(_h110zi_v3b_get_path(candidate, path), None)
        if value is not None:
            return value
    return None


def _h110zi_v3b_extract_iz(candidate):
    for path in (
        "corrected_ampacity_total_a",
        "iz_corrected_a",
        "ampacity_corrected_a",
        "corrected_ampacity_a",
        "thermal.corrected_ampacity_total_a",
        "ampacity.corrected_ampacity_total_a",
        "cable_result_explanation.iz_corrected_a",
    ):
        value = _h110zi_v3b_float(_h110zi_v3b_get_path(candidate, path), None)
        if value is not None:
            return value
    return None


def _h110zi_v3b_extract_drop(candidate):
    for path in (
        "voltage_drop_percent",
        "voltage_drop_details.voltage_drop_percent",
        "voltage_drop.percent",
        "cable_result_explanation.voltage_drop_percent",
    ):
        value = _h110zi_v3b_float(_h110zi_v3b_get_path(candidate, path), None)
        if value is not None:
            return value
    return None


def _h110zi_v3b_collect_candidate_options(result):
    candidates = []
    for path in ("selected_cable", "optimized_cable.selected"):
        value = _h110zi_v3b_get_path(result, path)
        if isinstance(value, dict):
            candidates.append((path, value))
    for list_path in ("compliant_options", "evaluated_options", "field_ranked_alternatives"):
        arr = _h110zi_v3b_get_path(result, list_path)
        if isinstance(arr, list):
            for i, item in enumerate(arr):
                if isinstance(item, dict):
                    candidates.append((f"{list_path}[{i}]", item))
    return candidates


def _h110zi_v3b_select_best_candidate(result, target_ib, max_drop):
    best = None
    for path, cand in _h110zi_v3b_collect_candidate_options(result):
        section = _h110zi_v3b_extract_section(cand)
        iz = _h110zi_v3b_extract_iz(cand)
        drop = _h110zi_v3b_extract_drop(cand)
        if section is None or iz is None:
            continue
        if iz + 1e-9 < target_ib:
            continue
        if max_drop is not None and drop is not None and drop > max_drop + 1e-9:
            continue
        rank = (section, drop if drop is not None else 9999.0, -iz)
        if best is None or rank < best[0]:
            best = (rank, path, cand)
    if best is None:
        return None, None
    return best[1], best[2]


def _h110zi_v3b_clone_dict(value):
    if not isinstance(value, dict):
        return value
    try:
        import copy as _h110zi_v3b_copy
        return _h110zi_v3b_copy.deepcopy(value)
    except Exception:
        return dict(value)


def _h110zi_v3b_apply_selected_candidate(result, candidate_path, candidate, target_ib):
    if not isinstance(candidate, dict):
        return False
    selected = _h110zi_v3b_clone_dict(candidate)
    if not isinstance(selected, dict):
        return False
    # Clean option-local old status minimally; keep engineering evidence but overwrite current values.
    selected["ib_a"] = round(target_ib, 6)
    selected["design_current_a"] = round(target_ib, 6)
    selected["required_current_a"] = round(target_ib, 6)
    result["selected_cable"] = selected
    if isinstance(result.get("optimized_cable"), dict):
        result["optimized_cable"]["selected"] = _h110zi_v3b_clone_dict(selected)
    return True


def _h110zi_v3b_recompute_basic_margins(root, target_ib):
    iz = None
    for path in (
        "selected_cable.corrected_ampacity_total_a",
        "selected_cable.iz_corrected_a",
        "cable_result_explanation.iz_corrected_a",
    ):
        iz = _h110zi_v3b_float(_h110zi_v3b_get_path(root, path), None)
        if iz is not None:
            break
    if iz is not None and target_ib and target_ib > 0:
        margin = round(((iz / target_ib) - 1.0) * 100.0, 6)
        for path in (
            "selected_cable.thermal_margin_percent",
            "selected_cable.margin_percent",
            "cable_result_explanation.thermal_margin_percent",
            "thermal_margin_percent",
        ):
            _h110zi_v3b_set_if_container(root, path, margin)


def _h110zi_v3b_force_current_fields(root, target_ib):
    value = round(float(target_ib), 6)
    explicit_paths = (
        "cable_result_explanation.ib_a",
        "cable_result_explanation.design_current_a",
        "cable_result_explanation.required_current_a",
        "cable_result_explanation.required_current_with_margin_a",
        "selected_cable.ib_a",
        "selected_cable.design_current_a",
        "selected_cable.required_current_a",
        "selected_cable.required_current_with_margin_a",
        "optimized_cable.selected.ib_a",
        "optimized_cable.selected.design_current_a",
        "optimized_cable.selected.required_current_a",
        "input_summary.ib_a",
        "input_summary.design_current_a",
        "input_summary.required_current_a",
        "input_summary.required_current_with_margin_a",
        "ib_a",
        "design_current_a",
        "required_current_a",
        "required_current_with_margin_a",
    )
    for path in explicit_paths:
        _h110zi_v3b_set_if_container(root, path, value)
    # Conservative recursive cleanup for scalar fields explicitly named like design current.
    def walk(obj):
        if isinstance(obj, dict):
            for k, v in list(obj.items()):
                lk = str(k).lower()
                if lk in {
                    "ib_a",
                    "design_current_a",
                    "required_current_a",
                    "required_current_with_margin_a",
                    "current_with_margin_a",
                    "retained_current_a",
                }:
                    if isinstance(v, (int, float)):
                        obj[k] = value
                else:
                    walk(v)
        elif isinstance(obj, list):
            for item in obj:
                walk(item)
    walk(root)


def _h110zi_v3b_normalize_ac_current_result(result, kwargs):
    if not _h110zi_v3b_is_ac_current_mode(kwargs, result):
        return result
    input_current = _h110zi_v3b_extract_input_current(kwargs, result)
    if input_current is None:
        return result
    user_margin = _h110zi_v3b_user_margin_percent(kwargs, result)
    target_ib = float(input_current) * (1.0 + float(user_margin) / 100.0)
    previous_ib, previous_ib_path = _h110zi_v3b_extract_previous_ib(result)
    max_drop = _h110zi_v3b_float(kwargs.get("max_voltage_drop_percent", None), None)
    if max_drop is None:
        max_drop = _h110zi_v3b_float(_h110zi_v3b_get_path(result, "input_summary.max_voltage_drop_percent"), None)
    candidate_path, candidate = _h110zi_v3b_select_best_candidate(result, target_ib, max_drop)
    reselected = False
    if candidate is not None:
        reselected = _h110zi_v3b_apply_selected_candidate(result, candidate_path, candidate, target_ib)
    _h110zi_v3b_force_current_fields(result, target_ib)
    _h110zi_v3b_recompute_basic_margins(result, target_ib)
    result["ac_design_current_trace"] = {
        "status": "EXPLICIT_USER_MARGIN_APPLIED",
        "input_mode": "current_a",
        "input_current_a": round(float(input_current), 6),
        "user_margin_percent": round(float(user_margin), 6),
        "design_current_a": round(float(target_ib), 6),
        "formula": "design_current_a = input_current_a * (1 + user_margin_percent / 100)",
        "hidden_margin_policy": "NO_IMPLICIT_ENGINE_MARGIN_ALLOWED",
        "previous_engine_ib_a": round(float(previous_ib), 6) if previous_ib is not None else None,
        "previous_engine_ib_path": previous_ib_path,
        "selected_candidate_path": candidate_path,
        "reselected_candidate": bool(reselected),
    }
    # Keep input summary explicitly traceable for the frontend / report layer.
    if not isinstance(result.get("input_summary"), dict):
        result["input_summary"] = {}
    result["input_summary"]["input_current_a"] = round(float(input_current), 6)
    result["input_summary"]["user_margin_percent"] = round(float(user_margin), 6)
    result["input_summary"]["design_current_a"] = round(float(target_ib), 6)
    result["input_summary"]["design_current_margin_source"] = "explicit_user_margin_only"
    return result


def run_premium_cable_sizing(*args, **kwargs):
    result = _H110ZI_V3B_PREVIOUS_RUN_PREMIUM_CABLE_SIZING(*args, **kwargs)
    try:
        return _h110zi_v3b_normalize_ac_current_result(result, kwargs)
    except Exception as exc:
        if isinstance(result, dict):
            result.setdefault("ac_design_current_trace", {})["h110zi_v3b_error"] = repr(exc)
        return result

# <<< BLOCK4 H1.10ZI V3B AC EXPLICIT USER MARGIN WRAPPER <<<

# >>> BLOCK4 H1.10ZM V1D DESIGN CURRENT POLICY WRAPPER >>>
# Purpose: enforce explicit user margin and correct AC power-mode phase formulas for returned engineering results.
# Policy: no hidden design-current margin. The UI/user margin is the only design-current margin.

_H110ZM_V1D_PREVIOUS_RUN_PREMIUM_CABLE_SIZING = run_premium_cable_sizing


def _h110zm_float(value, default=None):
    try:
        if value is None or value == "":
            return default
        if isinstance(value, bool):
            return default
        return float(value)
    except Exception:
        return default


def _h110zm_str(value):
    try:
        return str(value or "").strip()
    except Exception:
        return ""


def _h110zm_get(root, dotted, default=None):
    cur = root
    for part in str(dotted).split("."):
        if isinstance(cur, dict):
            cur = cur.get(part, default)
        else:
            return default
    return cur


def _h110zm_set(root, dotted, value):
    try:
        cur = root
        parts = str(dotted).split(".")
        for part in parts[:-1]:
            if not isinstance(cur, dict):
                return False
            if part not in cur or not isinstance(cur.get(part), dict):
                cur[part] = {}
            cur = cur[part]
        if isinstance(cur, dict):
            cur[parts[-1]] = value
            return True
    except Exception:
        return False
    return False


def _h110zm_deepcopy(value):
    try:
        import copy as _copy
        return _copy.deepcopy(value)
    except Exception:
        if isinstance(value, dict):
            return dict(value)
        if isinstance(value, list):
            return list(value)
        return value


def _h110zm_input_summary(kwargs, result):
    src = {}
    if isinstance(result, dict) and isinstance(result.get("input_summary"), dict):
        src.update(result.get("input_summary") or {})
    src.update(kwargs or {})
    return src


def _h110zm_user_margin_percent(data):
    for key in (
        "future_margin_percent",
        "design_current_margin_percent",
        "user_margin_percent",
        "margin_percent",
    ):
        value = data.get(key) if isinstance(data, dict) else None
        if value not in (None, ""):
            return _h110zm_float(value, 0.0) or 0.0
    return 0.0


def _h110zm_current_type(data):
    ct = _h110zm_str(data.get("current_type")).upper()
    st = _h110zm_str(data.get("system_type")).lower()
    if ct == "DC" or st == "dc":
        return "DC"
    return "AC"


def _h110zm_is_three_phase(system_type):
    st = _h110zm_str(system_type).lower().replace("-", "_").replace(" ", "_")
    return st in {"three_phase", "three_phase_neutral", "three_phase_n", "3p", "3p_n", "3pn"} or "three" in st or "3" in st


def _h110zm_compute_base_current_a(data):
    """Return (current_a_without_user_margin, formula, reason)."""
    if not isinstance(data, dict):
        return None, None, "NO_DATA"
    import math as _math
    ct = _h110zm_current_type(data)
    mode = _h110zm_str(data.get("input_mode")).lower()
    v = _h110zm_float(data.get("voltage_v"), None)
    pf = _h110zm_float(data.get("power_factor"), 1.0)
    eta = _h110zm_float(data.get("efficiency"), 1.0)
    system_type = data.get("system_type")
    is_three = _h110zm_is_three_phase(system_type)

    if mode in {"current_a", "current", "ampere", "ampere_a"}:
        ca = _h110zm_float(data.get("current_a"), None)
        if ca is not None:
            return ca, "Ibase = current_a", "CURRENT_INPUT"
        return None, None, "CURRENT_A_MISSING"

    if v is None or v <= 0:
        return None, None, "VOLTAGE_MISSING_OR_INVALID"

    if ct == "AC" and mode == "kw":
        pkw = _h110zm_float(data.get("power_kw"), None)
        if pkw is None:
            pkw = _h110zm_float(data.get("kw"), None)
        if pkw is None:
            return None, None, "POWER_KW_MISSING"
        if pf is None or pf <= 0:
            return None, None, "POWER_FACTOR_INVALID"
        if is_three:
            return pkw * 1000.0 / (_math.sqrt(3.0) * v * pf), "Ibase = PkW*1000/(sqrt(3)*U*cosφ)", "AC_KW_THREE_PHASE_OR_THREE_PHASE_NEUTRAL"
        return pkw * 1000.0 / (v * pf), "Ibase = PkW*1000/(U*cosφ)", "AC_KW_SINGLE_PHASE"

    if ct == "AC" and mode == "kva":
        pkva = _h110zm_float(data.get("power_kva"), None)
        if pkva is None:
            pkva = _h110zm_float(data.get("kva"), None)
        if pkva is None:
            return None, None, "POWER_KVA_MISSING"
        if is_three:
            return pkva * 1000.0 / (_math.sqrt(3.0) * v), "Ibase = SkVA*1000/(sqrt(3)*U)", "AC_KVA_THREE_PHASE_OR_THREE_PHASE_NEUTRAL"
        return pkva * 1000.0 / v, "Ibase = SkVA*1000/U", "AC_KVA_SINGLE_PHASE"

    if ct == "DC" and mode == "kw":
        pkw = _h110zm_float(data.get("power_kw"), None)
        if pkw is None:
            pkw = _h110zm_float(data.get("kw"), None)
        if pkw is None:
            return None, None, "DC_POWER_KW_MISSING"
        return pkw * 1000.0 / v, "Ibase = PkW*1000/Udc", "DC_KW"

    if ct == "DC" and mode == "useful_kw":
        useful = _h110zm_float(data.get("useful_power_kw"), None)
        if useful is None:
            useful = _h110zm_float(data.get("useful_kw"), None)
        if useful is None:
            useful = _h110zm_float(data.get("power_kw"), None)
        if useful is None:
            return None, None, "DC_USEFUL_POWER_KW_MISSING"
        if eta is None or eta <= 0:
            return None, None, "EFFICIENCY_INVALID"
        return useful * 1000.0 / (v * eta), "Ibase = Puseful_kW*1000/(Udc*η)", "DC_USEFUL_KW_WITH_EFFICIENCY"

    return None, None, "MODE_NOT_SUPPORTED_BY_H110ZM_POLICY"


def _h110zm_extract_ib(result):
    for path in (
        "cable_result_explanation.ib_a",
        "cable_result_explanation.design_current_a",
        "selected_cable.ib_a",
        "selected_cable.design_current_a",
        "selected_cable.required_current_a",
        "optimized_cable.selected.ib_a",
        "optimized_cable.selected.design_current_a",
        "input_summary.ib_a",
        "input_summary.design_current_a",
        "ib_a",
        "design_current_a",
        "required_current_a",
    ):
        value = _h110zm_float(_h110zm_get(result, path), None)
        if value is not None:
            return value, path
    return None, None


def _h110zm_extract_iz(candidate):
    for path in (
        "corrected_ampacity_total_a",
        "iz_total_a",
        "iz_corrected_a",
        "ampacity_corrected_a",
        "corrected_ampacity_a",
        "thermal.corrected_ampacity_total_a",
        "ampacity.corrected_ampacity_total_a",
        "cable_result_explanation.iz_corrected_a",
    ):
        value = _h110zm_float(_h110zm_get(candidate, path), None)
        if value is not None:
            return value
    return None


def _h110zm_extract_drop(candidate):
    for path in (
        "voltage_drop_percent",
        "voltage_drop_details.voltage_drop_percent",
        "voltage_drop.percent",
        "cable_result_explanation.voltage_drop_percent",
    ):
        value = _h110zm_float(_h110zm_get(candidate, path), None)
        if value is not None:
            return value
    return None


def _h110zm_extract_section(candidate):
    for path in ("section_mm2", "section", "selected_section_mm2", "cable.section_mm2"):
        value = _h110zm_float(_h110zm_get(candidate, path), None)
        if value is not None:
            return value
    return None


def _h110zm_collect_candidates(result):
    candidates = []
    if not isinstance(result, dict):
        return candidates
    for path in ("selected_cable", "optimized_cable.selected"):
        value = _h110zm_get(result, path)
        if isinstance(value, dict):
            candidates.append((path, value))
    for list_path in ("compliant_options", "evaluated_options", "field_ranked_alternatives", "alternatives", "cable_options"):
        arr = _h110zm_get(result, list_path)
        if isinstance(arr, list):
            for i, item in enumerate(arr):
                if isinstance(item, dict):
                    candidates.append((f"{list_path}[{i}]", item))
    return candidates


def _h110zm_best_candidate(result, target_ib, max_drop):
    best = None
    for path, cand in _h110zm_collect_candidates(result):
        section = _h110zm_extract_section(cand)
        iz = _h110zm_extract_iz(cand)
        drop = _h110zm_extract_drop(cand)
        if section is None or iz is None:
            continue
        thermal_ok = iz + 1e-9 >= target_ib
        drop_ok = True if max_drop is None or drop is None else drop <= max_drop + 1e-9
        if not thermal_ok or not drop_ok:
            continue
        rank = (float(section), float(drop if drop is not None else 9999.0), -float(iz))
        if best is None or rank < best[0]:
            best = (rank, path, cand)
    if best is None:
        return None, None
    return best[1], best[2]


def _h110zm_apply_candidate(result, candidate_path, candidate):
    if not isinstance(result, dict) or not isinstance(candidate, dict):
        return False
    selected = _h110zm_deepcopy(candidate)
    if not isinstance(selected, dict):
        return False
    result["selected_cable"] = selected
    if isinstance(result.get("optimized_cable"), dict):
        result["optimized_cable"]["selected"] = _h110zm_deepcopy(selected)
    return True


def _h110zm_recompute_basic_status(result, target_ib, max_drop):
    if not isinstance(result, dict):
        return
    selected = result.get("selected_cable") if isinstance(result.get("selected_cable"), dict) else {}
    iz = _h110zm_extract_iz(selected) if isinstance(selected, dict) else None
    drop = _h110zm_extract_drop(selected) if isinstance(selected, dict) else None
    thermal_ok = None if iz is None else (iz + 1e-9 >= target_ib)
    drop_ok = None if max_drop is None or drop is None else (drop <= max_drop + 1e-9)
    margin = None
    if iz is not None and target_ib and target_ib > 0:
        margin = round(((iz / target_ib) - 1.0) * 100.0, 6)
        for path in (
            "selected_cable.thermal_margin_percent",
            "selected_cable.margin_percent",
            "optimized_cable.selected.thermal_margin_percent",
            "optimized_cable.selected.margin_percent",
            "cable_result_explanation.thermal_margin_percent",
            "thermal_margin_percent",
        ):
            _h110zm_set(result, path, margin)
    if thermal_ok is False or drop_ok is False:
        result["is_compliant"] = False
        result["compliance_status"] = "NON_COMPLIANT"
        result["status"] = "NON_COMPLIANT"
    elif thermal_ok is True and (drop_ok is True or drop_ok is None):
        # Do not force PASS if upstream has another severe non-conformity, but ensure core cable status is clear.
        if _h110zm_str(result.get("status")).upper() not in {"NON_COMPLIANT", "ERROR", "WARNING"}:
            result["status"] = "PASS"
        result.setdefault("is_compliant", True)
    result["h110zm_basic_invariants"] = {
        "thermal_ok": thermal_ok,
        "voltage_drop_ok": drop_ok,
        "selected_iz_a": round(float(iz), 6) if iz is not None else None,
        "selected_voltage_drop_percent": round(float(drop), 6) if drop is not None else None,
        "max_voltage_drop_percent": round(float(max_drop), 6) if max_drop is not None else None,
        "thermal_margin_percent": margin,
    }


def _h110zm_force_current_fields(result, target_ib):
    if not isinstance(result, dict):
        return
    value = round(float(target_ib), 6)
    explicit_paths = (
        "cable_result_explanation.ib_a",
        "cable_result_explanation.design_current_a",
        "cable_result_explanation.required_current_a",
        "cable_result_explanation.required_current_with_margin_a",
        "selected_cable.ib_a",
        "selected_cable.design_current_a",
        "selected_cable.required_current_a",
        "selected_cable.required_current_with_margin_a",
        "optimized_cable.selected.ib_a",
        "optimized_cable.selected.design_current_a",
        "optimized_cable.selected.required_current_a",
        "optimized_cable.selected.required_current_with_margin_a",
        "input_summary.ib_a",
        "input_summary.design_current_a",
        "input_summary.required_current_a",
        "input_summary.required_current_with_margin_a",
        "ib_a",
        "design_current_a",
        "required_current_a",
        "required_current_with_margin_a",
    )
    for path in explicit_paths:
        _h110zm_set(result, path, value)


def _h110zm_prepare_equivalent_current_kwargs(kwargs, target_ib):
    equivalent = dict(kwargs or {})
    equivalent["input_mode"] = "current_a"
    equivalent["current_a"] = float(target_ib)
    # Current already contains the explicit user margin. Prevent any previous wrapper from applying it a second time.
    equivalent["future_margin_percent"] = 0.0
    equivalent["design_current_margin_percent"] = 0.0
    equivalent["user_margin_percent"] = 0.0
    equivalent["margin_percent"] = 0.0
    # Remove power values that may trigger legacy power-mode branches.
    for key in ("power_kw", "power_kva", "kw", "kva", "useful_power_kw", "useful_kw"):
        if key in equivalent:
            equivalent[key] = None
    return equivalent


def _h110zm_preserve_original_input(result, original_data, base_current, target_ib, user_margin, formula, reason, previous_ib, previous_path, rerun_status, equivalent_error=None):
    if not isinstance(result, dict):
        return result
    if not isinstance(result.get("input_summary"), dict):
        result["input_summary"] = {}
    input_summary = result["input_summary"]
    for key in (
        "current_type", "system_type", "input_mode", "current_a", "power_kw", "power_kva",
        "useful_power_kw", "voltage_v", "power_factor", "efficiency", "future_margin_percent",
        "neutral_present", "loaded_conductors"
    ):
        if isinstance(original_data, dict) and key in original_data and original_data.get(key) not in (None, ""):
            input_summary[key] = original_data.get(key)
    input_summary["computed_input_current_a"] = round(float(base_current), 6) if base_current is not None else None
    input_summary["user_margin_percent"] = round(float(user_margin), 6)
    input_summary["design_current_a"] = round(float(target_ib), 6)
    input_summary["design_current_margin_source"] = "explicit_user_margin_only"
    input_summary["input_mode_preserved_after_equivalent_current_rerun"] = True
    result["h110zm_design_current_policy_trace"] = {
        "status": "APPLIED" if rerun_status in {"RERUN_EQUIVALENT_CURRENT", "OUTPUT_NORMALIZED"} else "NO_CHANGE_NEEDED",
        "original_input_mode": _h110zm_str(original_data.get("input_mode")) if isinstance(original_data, dict) else None,
        "current_type": _h110zm_current_type(original_data) if isinstance(original_data, dict) else None,
        "system_type": original_data.get("system_type") if isinstance(original_data, dict) else None,
        "base_current_a_without_margin": round(float(base_current), 6) if base_current is not None else None,
        "user_margin_percent": round(float(user_margin), 6),
        "design_current_a": round(float(target_ib), 6),
        "formula": formula,
        "reason": reason,
        "hidden_margin_policy": "NO_IMPLICIT_ENGINE_MARGIN_ALLOWED",
        "previous_engine_ib_a": round(float(previous_ib), 6) if previous_ib is not None else None,
        "previous_engine_ib_path": previous_path,
        "rerun_status": rerun_status,
        "equivalent_current_rerun_error": equivalent_error,
    }
    _h110zm_force_current_fields(result, target_ib)
    return result


def _h110zm_should_apply(data):
    mode = _h110zm_str(data.get("input_mode")).lower() if isinstance(data, dict) else ""
    return mode in {"current_a", "current", "ampere", "ampere_a", "kw", "kva", "useful_kw"}


def _h110zm_normalize_design_current(result, kwargs):
    if not isinstance(result, dict):
        return result
    data = _h110zm_input_summary(kwargs, result)
    if not _h110zm_should_apply(data):
        return result
    base_current, formula, reason = _h110zm_compute_base_current_a(data)
    if base_current is None:
        return result
    user_margin = _h110zm_user_margin_percent(data)
    target_ib = float(base_current) * (1.0 + float(user_margin) / 100.0)
    previous_ib, previous_path = _h110zm_extract_ib(result)
    max_drop = _h110zm_float(data.get("max_voltage_drop_percent"), None)
    # Tolerance: preserve existing result when already coherent.
    already_ok = previous_ib is not None and abs(float(previous_ib) - target_ib) <= max(0.35, 0.004 * max(abs(target_ib), 1.0))
    original_mode = _h110zm_str(data.get("input_mode")).lower()
    needs_rerun = not already_ok
    # Even if current mode with margin mismatch, equivalent current rerun is the safest way to select section.
    rerun_status = "NO_CHANGE_NEEDED"
    normalized = result
    equivalent_error = None
    if needs_rerun:
        eq_kwargs = _h110zm_prepare_equivalent_current_kwargs(kwargs, target_ib)
        try:
            normalized = _H110ZM_V1D_PREVIOUS_RUN_PREMIUM_CABLE_SIZING(*(), **eq_kwargs)
            if not isinstance(normalized, dict):
                normalized = result
                rerun_status = "RERUN_RETURNED_NON_DICT_FALLBACK_OUTPUT_NORMALIZED"
            else:
                rerun_status = "RERUN_EQUIVALENT_CURRENT"
        except Exception as exc:
            equivalent_error = repr(exc)
            normalized = result
            rerun_status = "RERUN_FAILED_FALLBACK_OUTPUT_NORMALIZED"
            # Try selecting a candidate from the original result when available.
            cand_path, cand = _h110zm_best_candidate(normalized, target_ib, max_drop)
            if cand is not None:
                _h110zm_apply_candidate(normalized, cand_path, cand)
    else:
        # Candidate selection can still be useful if current fields are okay but selected copy is stale.
        cand_path, cand = _h110zm_best_candidate(normalized, target_ib, max_drop)
        if cand is not None:
            _h110zm_apply_candidate(normalized, cand_path, cand)
    _h110zm_preserve_original_input(normalized, data, base_current, target_ib, user_margin, formula, reason, previous_ib, previous_path, rerun_status, equivalent_error)
    _h110zm_recompute_basic_status(normalized, target_ib, max_drop)
    # DC must remain clean from kVA pollution.
    if _h110zm_current_type(data) == "DC":
        if isinstance(normalized.get("input_summary"), dict):
            normalized["input_summary"]["power_kva"] = None
        normalized["power_kva"] = None
    return normalized


def run_premium_cable_sizing(*args, **kwargs):
    result = _H110ZM_V1D_PREVIOUS_RUN_PREMIUM_CABLE_SIZING(*args, **kwargs)
    try:
        return _h110zm_normalize_design_current(result, kwargs)
    except Exception as exc:
        if isinstance(result, dict):
            result.setdefault("h110zm_design_current_policy_trace", {})["normalization_error"] = repr(exc)
        return result

# <<< BLOCK4 H1.10ZM V1D DESIGN CURRENT POLICY WRAPPER <<<


# >>> BLOCK4 H1.10ZT V1C BE SECTION CONTRACT WRAPPER >>>
# Post-processing contract bureau d'etudes:
# - one canonical final section
# - no candidate inferred from assumptions/hypotheses
# - multi-parallel engineering alternatives for large cables
_H110ZT_V1_PREVIOUS_RUN_PREMIUM_CABLE_SIZING = run_premium_cable_sizing


def _h110zt_is_dict(x):
    return isinstance(x, dict)


def _h110zt_float(value, default=None):
    try:
        if value is None or value == "":
            return default
        if isinstance(value, bool):
            return default
        if isinstance(value, (int, float)):
            if math.isfinite(float(value)):
                return float(value)
            return default
        s = str(value).replace(",", ".")
        m = re.search(r"[-+]?\d+(?:\.\d+)?", s)
        if not m:
            return default
        v = float(m.group(0))
        return v if math.isfinite(v) else default
    except Exception:
        return default


def _h110zt_str(value):
    return "" if value is None else str(value)


def _h110zt_get(root, path, default=None):
    cur = root
    for part in str(path).split("."):
        if isinstance(cur, dict):
            cur = cur.get(part, default)
        elif isinstance(cur, list) and part.isdigit():
            idx = int(part)
            cur = cur[idx] if 0 <= idx < len(cur) else default
        else:
            return default
    return cur


def _h110zt_set(root, path, value):
    cur = root
    parts = str(path).split(".")
    for part in parts[:-1]:
        if not isinstance(cur, dict):
            return False
        cur = cur.setdefault(part, {})
    if isinstance(cur, dict):
        cur[parts[-1]] = value
        return True
    return False


def _h110zt_input_data(args, kwargs, result=None):
    data = {}
    if args and isinstance(args[0], dict):
        data.update(args[0])
    if kwargs:
        data.update(kwargs)
    if isinstance(result, dict):
        for k in ("input_summary", "calculation_input", "input", "request"):
            v = result.get(k)
            if isinstance(v, dict):
                merged = dict(v)
                merged.update(data)
                data = merged
                break
    return data


def _h110zt_payload_for_rerun(args, kwargs):
    if args and isinstance(args[0], dict) and not kwargs:
        return dict(args[0])
    return dict(kwargs)


def _h110zt_current_type(data):
    ct = _h110zt_str(data.get("current_type") or data.get("type_courant") or data.get("network_type")).upper()
    st = _h110zt_str(data.get("system_type") or data.get("system") or data.get("phase_system")).lower()
    if ct == "DC" or st == "dc":
        return "DC"
    return "AC"


def _h110zt_system_type(data):
    return _h110zt_str(data.get("system_type") or data.get("system") or data.get("phase_system")).lower()


def _h110zt_parallel(data, default=1):
    return int(_h110zt_float(data.get("parallel_cables", data.get("parallel_count", default)), default) or default)


def _h110zt_max_drop(data, result=None):
    for value in [data.get("max_voltage_drop_percent"), data.get("voltage_drop_limit_percent")]:
        v = _h110zt_float(value, None)
        if v is not None and v > 0:
            return v
    if isinstance(result, dict):
        for p in ["input_summary.max_voltage_drop_percent", "voltage_drop.limit_percent", "voltage_drop_details.limit_percent"]:
            v = _h110zt_float(_h110zt_get(result, p), None)
            if v is not None and v > 0:
                return v
    return 5.0


def _h110zt_extract_ib(result):
    paths = [
        "cable_result_explanation.ib_a", "cable_result_explanation.design_current_a",
        "selected_cable.ib_a", "selected_cable.design_current_a",
        "selected_cable.current_a", "input_summary.design_current_a", "input_summary.current_a",
        "ib_a", "design_current_a", "current_a",
    ]
    for p in paths:
        v = _h110zt_float(_h110zt_get(result, p), None)
        if v is not None and v > 0:
            return v
    return None


def _h110zt_extract_section(obj):
    if not isinstance(obj, dict):
        return None
    keys = ["section_mm2", "section_per_cable_mm2", "selected_section_mm2", "recommended_section_mm2", "conductor_section_mm2", "cross_section_mm2", "cable_section_mm2", "size_mm2"]
    for k in keys:
        v = _h110zt_float(obj.get(k), None)
        if v is not None and v > 0:
            return v
    for k in ["composition", "cable_composition", "label", "description"]:
        s = obj.get(k)
        if isinstance(s, str):
            m = re.search(r"(\d+(?:[.,]\d+)?)\s*mm\s*[²2]", s, re.I)
            if m:
                v = _h110zt_float(m.group(1), None)
                if v is not None and v > 0:
                    return v
    return None


def _h110zt_extract_iz(obj):
    if not isinstance(obj, dict):
        return None
    keys = ["iz_total_a", "corrected_ampacity_total_a", "iz_a", "corrected_ampacity_a", "ampacity_corrected_a", "ampacity_a", "current_capacity_a"]
    for k in keys:
        v = _h110zt_float(obj.get(k), None)
        if v is not None and v > 0:
            return v
    return None


def _h110zt_extract_drop(obj):
    if not isinstance(obj, dict):
        return None
    keys = ["voltage_drop_percent", "drop_percent", "voltage_drop_pct", "delta_u_percent", "du_percent"]
    for k in keys:
        v = _h110zt_float(obj.get(k), None)
        if v is not None and v >= 0:
            return v
    return None


def _h110zt_extract_parallel(obj, default=1):
    if not isinstance(obj, dict):
        return default
    return int(_h110zt_float(obj.get("parallel_cables", obj.get("parallel_count", default)), default) or default)


def _h110zt_bad_status(obj):
    if not isinstance(obj, dict):
        return False
    text = " ".join(_h110zt_str(obj.get(k)) for k in ("status", "compliance_status", "decision", "result", "state", "warning"))
    return bool(re.search(r"non.?conforme|fail|failed|ko|rejet|rejected|violation|unsafe|danger", text, re.I))


def _h110zt_good_status(obj):
    if not isinstance(obj, dict):
        return False
    text = " ".join(_h110zt_str(obj.get(k)) for k in ("status", "compliance_status", "decision", "result", "state"))
    return bool(re.search(r"conforme|compliant|pass|ok|selected|retenu|valid", text, re.I)) and not _h110zt_bad_status(obj)


def _h110zt_walk(obj, path=""):
    if isinstance(obj, dict):
        yield path, obj
        for k, v in obj.items():
            np = f"{path}.{k}" if path else str(k)
            yield from _h110zt_walk(v, np)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            np = f"{path}[{i}]" if path else f"[{i}]"
            yield from _h110zt_walk(v, np)


def _h110zt_is_assumption_path(path):
    p = path.lower()
    return any(x in p for x in ["assumption", "hypoth", "voltage_drop_details.assumptions", "formula", "source", "reference"])


def _h110zt_candidate_from_obj(path, obj, ib, max_drop, requested_parallel=None, allow_status_only=False):
    if not isinstance(obj, dict) or _h110zt_is_assumption_path(path):
        return None
    sec = _h110zt_extract_section(obj)
    if sec is None:
        return None
    par = _h110zt_extract_parallel(obj, requested_parallel or 1)
    iz = _h110zt_extract_iz(obj)
    drop = _h110zt_extract_drop(obj)
    if iz is None or drop is None:
        if not allow_status_only or not _h110zt_good_status(obj):
            return None
    numeric_ok = True
    if iz is not None and ib is not None and iz + 1e-6 < ib:
        numeric_ok = False
    if drop is not None and max_drop is not None and drop - 1e-6 > max_drop:
        numeric_ok = False
    if _h110zt_bad_status(obj):
        numeric_ok = False
    if not numeric_ok:
        return None
    return {
        "path": path,
        "section_mm2": sec,
        "parallel_cables": par,
        "total_equivalent_section_mm2": sec * par,
        "iz_a": iz,
        "voltage_drop_percent": drop,
        "object": obj,
        "source": "complete_numeric_candidate" if (iz is not None and drop is not None) else "status_candidate",
    }


def _h110zt_selected_candidate(result, data):
    ib = _h110zt_extract_ib(result)
    max_drop = _h110zt_max_drop(data, result)
    requested_parallel = _h110zt_parallel(data, 1)
    preferred_paths = [
        "selected_cable", "optimized_cable", "recommended_cable", "calculation_result.selected_cable",
        "cable_result", "cable_result_explanation", "selected", "solution_recommandee", "recommended_solution",
    ]
    for p in preferred_paths:
        obj = _h110zt_get(result, p)
        if isinstance(obj, dict):
            sec = _h110zt_extract_section(obj)
            if sec is not None:
                par = _h110zt_extract_parallel(obj, requested_parallel)
                return {
                    "path": p,
                    "section_mm2": sec,
                    "parallel_cables": par,
                    "total_equivalent_section_mm2": sec * par,
                    "iz_a": _h110zt_extract_iz(obj) or _h110zt_extract_iz(_h110zt_get(result, "selected_cable") or {}),
                    "voltage_drop_percent": _h110zt_extract_drop(obj) or _h110zt_extract_drop(_h110zt_get(result, "selected_cable") or {}),
                    "object": obj,
                    "source": "preferred_selected_path",
                    "ib_a": ib,
                    "max_drop": max_drop,
                }
    # Fallback top-level fields
    sec = _h110zt_float(result.get("selected_section_mm2", result.get("section_mm2")), None) if isinstance(result, dict) else None
    if sec is not None and sec > 0:
        return {"path": "top_level", "section_mm2": sec, "parallel_cables": requested_parallel, "total_equivalent_section_mm2": sec*requested_parallel, "iz_a": None, "voltage_drop_percent": None, "object": result, "source": "top_level", "ib_a": ib, "max_drop": max_drop}
    return None


def _h110zt_best_complete_candidate(result, data, selected):
    ib = _h110zt_extract_ib(result)
    max_drop = _h110zt_max_drop(data, result)
    requested_parallel = int((selected or {}).get("parallel_cables") or _h110zt_parallel(data, 1))
    candidates = []
    for path, obj in _h110zt_walk(result):
        if not any(anchor in path.lower() for anchor in ["evaluated", "alternative", "compliant", "option", "candidate"]):
            continue
        cand = _h110zt_candidate_from_obj(path, obj, ib, max_drop, requested_parallel=requested_parallel)
        if cand is None:
            continue
        # For the canonical selected result, do not auto-switch parallel count silently.
        if cand["parallel_cables"] != requested_parallel:
            continue
        candidates.append(cand)
    if not candidates:
        return None
    candidates.sort(key=lambda c: (c["section_mm2"], c["voltage_drop_percent"] if c["voltage_drop_percent"] is not None else 999, -(c["iz_a"] or 0)))
    if not selected:
        return candidates[0]
    # Only replace if genuinely smaller and fully numeric compliant.
    if candidates[0]["section_mm2"] + 1e-9 < selected["section_mm2"]:
        return candidates[0]
    return None


def _h110zt_format_section(sec):
    if sec is None:
        return ""
    if abs(sec - round(sec)) < 1e-9:
        return str(int(round(sec)))
    return ("%.2f" % sec).rstrip("0").rstrip(".")


def _h110zt_make_composition(data, section, parallel):
    current_type = _h110zt_current_type(data)
    system_type = _h110zt_system_type(data)

    material = _h110zt_str(
        data.get("conductor_material")
        or data.get("material")
        or "Cuivre"
    )

    insulation = _h110zt_str(
        data.get("insulation_type")
        or data.get("insulation")
        or "XLPE"
    ).upper()

    mat = "Al" if re.search(r"al", material, re.I) else "Cu"
    sec = _h110zt_format_section(section)

    # BLOCK4_CANONICAL_TOPOLOGY_NEUTRAL_V3
    neutral_raw = data.get("neutral_present")

    neutral_present = (
        neutral_raw is True
        or str(neutral_raw).strip().lower()
        in {"true", "1", "yes", "oui"}
    )

    st = str(system_type or "").strip().lower()

    is_single_phase = (
        "single" in st
        or st in {
            "1p",
            "1p+n",
            "1p_n",
            "single_phase",
            "single_phase_neutral",
        }
    )

    is_three_phase = (
        "three" in st
        or st in {
            "3p",
            "3pn",
            "3p+n",
            "three_phase",
            "three_phase_neutral",
        }
    )

    explicit_three_phase_neutral = (
        st in {
            "three_phase_neutral",
            "3pn",
            "3p+n",
        }
        or (
            is_three_phase
            and (
                "neutral" in st
                or "+n" in st
            )
        )
    )

    if current_type == "DC":
        return (
            f"{parallel} circuit DC : conducteur + / conducteur - = "
            f"2 \u00d7 1C \u00d7 {sec} mm\u00b2 {mat} {insulation}"
        )

    # Important : le monophas? est ?valu? AVANT
    # le test g?n?rique de pr?sence du neutre.
    if is_single_phase:
        return (
            f"{parallel} circuit : "
            f"2 \u00d7 1C \u00d7 {sec} mm\u00b2 "
            f"{mat} {insulation} (1P+N)"
        )

    if (
        (is_three_phase and neutral_present)
        or explicit_three_phase_neutral
    ):
        return (
            f"{parallel} circuit : "
            f"4 \u00d7 1C \u00d7 {sec} mm\u00b2 "
            f"{mat} {insulation} (3P+N)"
        )

    return (
        f"{parallel} circuit : "
        f"3 \u00d7 1C \u00d7 {sec} mm\u00b2 "
        f"{mat} {insulation} (3P)"
    )


def _h110zt_append_warning(result, message):
    if not isinstance(result, dict):
        return
    for key in ["warnings", "alerts", "technical_alerts"]:
        arr = result.get(key)
        if not isinstance(arr, list):
            arr = []
        if message not in [str(x) for x in arr]:
            arr.append(message)
        result[key] = arr


def _h110zt_mark_controlled_noncompliance(result, contract):
    if not isinstance(result, dict) or not isinstance(contract, dict):
        return contract
    ib = _h110zt_float(contract.get("ib_a"), None)
    iz = _h110zt_float(contract.get("iz_a"), None)
    du = _h110zt_float(contract.get("voltage_drop_percent"), None)
    max_du = _h110zt_float(contract.get("max_voltage_drop_percent"), 5.0)
    issues = []
    if ib is not None and iz is not None and iz + 1e-6 < ib:
        issues.append("THERMAL_LIMIT_VIOLATION")
    if du is not None and max_du is not None and du - 1e-6 > max_du:
        issues.append("VOLTAGE_DROP_LIMIT_VIOLATION")
    if issues:
        contract["compliance_status"] = "NON_COMPLIANT_CONTROLLED"
        contract["is_compliant"] = False
        contract["controlled_noncompliance"] = True
        contract["issues"] = issues
        contract["limiting_constraint"] = "VOLTAGE_DROP" if "VOLTAGE_DROP_LIMIT_VIOLATION" in issues else "THERMAL"
        result["status"] = "NON_COMPLIANT_CONTROLLED"
        result["compliance_status"] = "NON_CONFORME_CONTROLE"
        result["is_compliant"] = False
        msg = "warning violation controlee: section maximale ou configuration demandee non conforme aux contraintes Iz/Ib ou chute de tension"
        _h110zt_append_warning(result, msg)
        sc = result.get("selected_cable")
        if isinstance(sc, dict):
            sc["status"] = "NON_COMPLIANT_CONTROLLED"
            sc["compliance_status"] = "NON_CONFORME_CONTROLE"
            sc["is_compliant"] = False
            sc["controlled_noncompliance"] = True
            sc["issues"] = issues
    else:
        contract.setdefault("compliance_status", "COMPLIANT_OR_CONTROLLED_BY_ENGINE")
        contract.setdefault("is_compliant", True)
    return contract


def _h110zt_minimal_no_section_contract(result, data):
    if not isinstance(result, dict):
        return result
    contract = {
        "section_per_cable_mm2": None,
        "section_mm2": None,
        "parallel_cables": _h110zt_parallel(data, 1),
        "total_equivalent_section_mm2": None,
        "ib_a": _h110zt_extract_ib(result),
        "iz_a": None,
        "voltage_drop_percent": None,
        "max_voltage_drop_percent": _h110zt_max_drop(data, result),
        "composition": None,
        "canonical_source_path": None,
        "canonical_source_type": "no_complete_selected_section_available",
        "policy": "ONE_CANONICAL_SECTION_FOR_ENGINE_AND_UI",
        "compliance_status": "NO_FINAL_SECTION_AVAILABLE",
        "is_compliant": False,
        "controlled_noncompliance": True,
    }
    result["h110zt_section_contract"] = contract
    result.setdefault("status", "NO_FINAL_SECTION_AVAILABLE")
    result.setdefault("compliance_status", "NON_CONFORME_CONTROLE")
    _h110zt_append_warning(result, "warning controlee: aucune section finale exploitable n'a ete determinee pour ce payload")
    return result



def _h110zt_sync_contract(result, data, selected, replacement=None):
    if not isinstance(result, dict):
        return result
    source = replacement or selected
    if not source:
        return _h110zt_minimal_no_section_contract(result, data)
    section = float(source["section_mm2"])
    parallel = int(source.get("parallel_cables") or _h110zt_parallel(data, 1) or 1)
    ib = _h110zt_extract_ib(result)
    iz = source.get("iz_a") or _h110zt_extract_iz(_h110zt_get(result, "selected_cable") or {})
    drop = source.get("voltage_drop_percent") or _h110zt_extract_drop(_h110zt_get(result, "selected_cable") or {})
    max_drop = _h110zt_max_drop(data, result)
    # BLOCK4_CANONICAL_TOPOLOGY_NEUTRAL_V3
    composition = None

    obj = source.get("object") if isinstance(source, dict) else None

    if isinstance(obj, dict):
        composition = (
            obj.get("composition")
            or obj.get("cable_composition")
            or obj.get("label")
        )

    composition_text = str(composition or "")

    current_type = _h110zt_current_type(data)
    system_type = _h110zt_system_type(data)

    st = str(system_type or "").strip().lower()

    neutral_raw = data.get("neutral_present")

    neutral_present = (
        neutral_raw is True
        or str(neutral_raw).strip().lower()
        in {"true", "1", "yes", "oui"}
    )

    neutral_explicit_false = (
        neutral_raw is False
        or str(neutral_raw).strip().lower()
        in {"false", "0", "no", "non"}
    )

    is_single_phase = (
        "single" in st
        or st in {
            "1p",
            "1p+n",
            "1p_n",
            "single_phase",
            "single_phase_neutral",
        }
    )

    is_three_phase = (
        "three" in st
        or st in {
            "3p",
            "3pn",
            "3p+n",
            "three_phase",
            "three_phase_neutral",
        }
    )

    explicit_three_phase_neutral = (
        st in {
            "three_phase_neutral",
            "3pn",
            "3p+n",
        }
        or (
            is_three_phase
            and (
                "neutral" in st
                or "+n" in st
            )
        )
    )

    requested_three_phase_neutral = (
        is_three_phase
        and (
            neutral_present
            or explicit_three_phase_neutral
        )
    )

    has_section_text = bool(
        re.search(
            r"(\d+(?:[.,]\d+)?)\s*mm\s*(?:\u00b2|\u00c2\u00b2|2)",
            composition_text,
            re.I,
        )
    )

    composition_has_3pn = bool(
        re.search(
            r"3\s*P\s*\+\s*N|3P\+N|neutral|neutre",
            composition_text,
            re.I,
        )
    )

    composition_has_1pn = bool(
        re.search(
            r"1\s*P\s*\+\s*N|1P\+N",
            composition_text,
            re.I,
        )
    )

    composition_has_dc = (
        "conducteur +" in composition_text.lower()
        and "conducteur -" in composition_text.lower()
    )

    topology_mismatch = False

    if composition_text:

        if current_type == "DC":
            topology_mismatch = not composition_has_dc

        elif is_single_phase:
            topology_mismatch = not composition_has_1pn

        elif requested_three_phase_neutral:
            topology_mismatch = not composition_has_3pn

        elif is_three_phase and neutral_explicit_false:
            topology_mismatch = composition_has_3pn

    if (
        not composition
        or not has_section_text
        or topology_mismatch
    ):
        composition = _h110zt_make_composition(
            data,
            section,
            parallel,
        )

    else:
        composition = re.sub(
            r"(\d+(?:[.,]\d+)?)\s*mm\s*(?:\u00b2|\u00c2\u00b2|2)",
            f"{_h110zt_format_section(section)} mm\u00b2",
            str(composition),
            count=1,
            flags=re.I,
        )

    contract = {
        "section_per_cable_mm2": section,
        "section_mm2": section,
        "parallel_cables": parallel,
        "total_equivalent_section_mm2": round(section * parallel, 6),
        "ib_a": ib,
        "iz_a": iz,
        "voltage_drop_percent": drop,
        "max_voltage_drop_percent": max_drop,
        "composition": composition,
        "canonical_source_path": source.get("path"),
        "canonical_source_type": source.get("source"),
        "policy": "ONE_CANONICAL_SECTION_FOR_ENGINE_AND_UI",
    }
    contract = _h110zt_mark_controlled_noncompliance(result, contract)
    result["h110zt_section_contract"] = contract
    result["canonical_selected_section_mm2"] = section
    result["section_per_cable_mm2"] = section
    result["selected_section_mm2"] = section
    result["recommended_section_mm2"] = section
    result["parallel_cables"] = parallel
    result["composition"] = composition
    for p in ["selected_cable", "optimized_cable", "recommended_cable", "cable_result_explanation", "calculation_result.selected_cable"]:
        obj = _h110zt_get(result, p)
        if isinstance(obj, dict):
            obj["section_mm2"] = section
            obj["section_per_cable_mm2"] = section
            obj["selected_section_mm2"] = section
            obj["recommended_section_mm2"] = section
            obj["parallel_cables"] = parallel
            obj["total_equivalent_section_mm2"] = round(section * parallel, 6)
            obj["composition"] = composition
            if ib is not None:
                obj["ib_a"] = ib
                obj["design_current_a"] = ib
            if iz is not None:
                obj.setdefault("iz_total_a", iz)
                obj.setdefault("corrected_ampacity_total_a", iz)
            if drop is not None:
                obj.setdefault("voltage_drop_percent", drop)
    return result


def _h110zt_parallel_payload(payload, par):
    p = dict(payload)
    p["parallel_cables"] = par
    p["parallel_count"] = par
    return p


def _h110zt_generate_parallel_alternatives(result, args, kwargs, data, selected):
    if not isinstance(result, dict) or not selected:
        return []
    section = float(selected.get("section_mm2") or 0)
    current = _h110zt_extract_ib(result) or 0
    current_parallel = int(selected.get("parallel_cables") or _h110zt_parallel(data, 1) or 1)
    # Trigger only when BE-relevant: high section/current, not every small feeder.
    if section < 240 and current < 250:
        result.setdefault("engineering_parallel_alternatives", [])
        return []
    payload = _h110zt_payload_for_rerun(args, kwargs)
    if not payload:
        result.setdefault("engineering_parallel_alternatives", [])
        return []
    max_drop = _h110zt_max_drop(data, result)
    alternatives = []
    for par in [2, 3, 4]:
        if par == current_parallel:
            continue
        try:
            raw = _H110ZT_V1_PREVIOUS_RUN_PREMIUM_CABLE_SIZING(**_h110zt_parallel_payload(payload, par))
            if not isinstance(raw, dict):
                continue
            alt_data = _h110zt_input_data((), _h110zt_parallel_payload(payload, par), raw)
            alt_sel = _h110zt_selected_candidate(raw, alt_data)
            if not alt_sel:
                continue
            alt_sec = float(alt_sel.get("section_mm2") or 0)
            alt_iz = alt_sel.get("iz_a") or _h110zt_extract_iz(_h110zt_get(raw, "selected_cable") or {})
            alt_drop = alt_sel.get("voltage_drop_percent") or _h110zt_extract_drop(_h110zt_get(raw, "selected_cable") or {})
            alt_ib = _h110zt_extract_ib(raw) or current
            if alt_sec <= 0:
                continue
            if alt_iz is not None and alt_ib is not None and alt_iz + 1e-6 < alt_ib:
                continue
            if alt_drop is not None and max_drop is not None and alt_drop - 1e-6 > max_drop:
                continue
            total_ratio = (alt_sec * par) / (section * max(current_parallel, 1)) if section > 0 else None
            # Keep all numerically compliant parallel alternatives.
            # Bureau d'etudes policy: expose feasibility even when total copper/aluminum is higher;
            # the user/engineer chooses CAPEX, routing, installation and maintainability trade-offs.
            alternatives.append({
                    "parallel_cables": par,
                    "section_per_cable_mm2": alt_sec,
                    "section_mm2": alt_sec,
                    "total_equivalent_section_mm2": round(alt_sec * par, 6),
                    "total_section_ratio_vs_selected": round(total_ratio, 6) if total_ratio is not None else None,
                    "ib_a": alt_ib,
                    "iz_a": alt_iz,
                    "voltage_drop_percent": alt_drop,
                    "composition": _h110zt_make_composition(alt_data, alt_sec, par),
                    "status": "BE_PARALLEL_ALTERNATIVE_COMPLIANT",
                    "selection_policy": "alternative_only_user_or_engineer_choice_required",
                })
        except Exception as exc:
            alternatives.append({"parallel_cables": par, "status": "BE_PARALLEL_PROBE_FAILED", "error": repr(exc)})
    # Dedupe and sort useful alternatives first.
    seen = set()
    clean = []
    for a in alternatives:
        key = (a.get("parallel_cables"), a.get("section_per_cable_mm2"), a.get("status"))
        if key in seen:
            continue
        seen.add(key)
        clean.append(a)
    clean.sort(key=lambda a: (0 if a.get("status") == "BE_PARALLEL_ALTERNATIVE_COMPLIANT" else 1, a.get("total_section_ratio_vs_selected") if a.get("total_section_ratio_vs_selected") is not None else 999, a.get("section_per_cable_mm2") or 9999))
    result["engineering_parallel_alternatives"] = clean
    result["multi_parallel_alternatives"] = clean
    # Add concise alternatives into compliant_alternatives without deleting existing ones.
    if clean:
        arr = result.get("compliant_alternatives")
        if not isinstance(arr, list):
            arr = []
        for alt in clean:
            if alt.get("status") == "BE_PARALLEL_ALTERNATIVE_COMPLIANT":
                arr.append({
                    "section_mm2": alt["section_mm2"],
                    "section_per_cable_mm2": alt["section_per_cable_mm2"],
                    "parallel_cables": alt["parallel_cables"],
                    "total_equivalent_section_mm2": alt["total_equivalent_section_mm2"],
                    "composition": alt["composition"],
                    "voltage_drop_percent": alt.get("voltage_drop_percent"),
                    "iz_total_a": alt.get("iz_a"),
                    "status": "Alternative parallèle conforme",
                    "origin": "H1.10ZT_BE_MULTI_PARALLEL_STRATEGY",
                })
        result["compliant_alternatives"] = arr
    return clean


def _h110zt_normalize_section_contract(result, args, kwargs):
    if not isinstance(result, dict):
        return result
    data = _h110zt_input_data(args, kwargs, result)
    selected = _h110zt_selected_candidate(result, data)
    replacement = _h110zt_best_complete_candidate(result, data, selected)
    if replacement is not None:
        result.setdefault("h110zt_section_contract_trace", {})["selected_replaced_by_smaller_complete_candidate"] = {
            "previous": {k: selected.get(k) for k in ["path", "section_mm2", "parallel_cables"]} if selected else None,
            "replacement": {k: replacement.get(k) for k in ["path", "section_mm2", "parallel_cables", "iz_a", "voltage_drop_percent"]},
            "policy": "only_complete_numeric_compliant_candidates_are_allowed",
        }
        selected = replacement
    _h110zt_sync_contract(result, data, selected, replacement=None)
    _h110zt_generate_parallel_alternatives(result, args, kwargs, data, selected)
    # Ensure the contract is still last-write-wins after adding alternatives.
    _h110zt_sync_contract(result, data, selected, replacement=None)
    return result


def run_premium_cable_sizing(*args, **kwargs):
    result = _H110ZT_V1_PREVIOUS_RUN_PREMIUM_CABLE_SIZING(*args, **kwargs)
    try:
        return _h110zt_normalize_section_contract(result, args, kwargs)
    except Exception as exc:
        if isinstance(result, dict):
            result.setdefault("h110zt_section_contract_trace", {})["normalization_error"] = repr(exc)
        return result

# <<< BLOCK4 H1.10ZT V1C BE SECTION CONTRACT WRAPPER <<<

# >>> BLOCK4 H1.10ZT V1D BE PARALLEL BOUNDARY ALTERNATIVES >>>
# Complement BE: if a large-section result has no compliant 2/3/4 alternative,
# expose a numeric boundary parallel alternative instead of leaving the user with no strategy.
_H110ZT_V1D_PREVIOUS_RUN_PREMIUM_CABLE_SIZING = run_premium_cable_sizing


def _h110zt_v1d_float(value, default=None):
    try:
        if value is None or value == "" or isinstance(value, bool):
            return default
        if isinstance(value, (int, float)):
            v = float(value)
            return v if math.isfinite(v) else default
        m = re.search(r"[-+]?\d+(?:[\.,]\d+)?", str(value))
        if not m:
            return default
        v = float(m.group(0).replace(",", "."))
        return v if math.isfinite(v) else default
    except Exception:
        return default


def _h110zt_v1d_get(root, path, default=None):
    cur = root
    for part in str(path).split("."):
        if isinstance(cur, dict):
            cur = cur.get(part, default)
        elif isinstance(cur, list) and part.isdigit():
            idx = int(part)
            cur = cur[idx] if 0 <= idx < len(cur) else default
        else:
            return default
    return cur


def _h110zt_v1d_parallel(value, default=1):
    v = _h110zt_v1d_float(value, default)
    try:
        return max(1, int(round(v)))
    except Exception:
        return default


def _h110zt_v1d_current_type(result, args, kwargs):
    data = {}
    if args and isinstance(args[0], dict):
        data.update(args[0])
    data.update(kwargs)
    ct = str(data.get("current_type") or _h110zt_v1d_get(result, "input_summary.current_type") or "").upper()
    st = str(data.get("system_type") or _h110zt_v1d_get(result, "input_summary.system_type") or "").lower()
    if ct == "DC" or st == "dc":
        return "DC"
    return "AC"


def _h110zt_v1d_material(result, args, kwargs):
    data = {}
    if args and isinstance(args[0], dict):
        data.update(args[0])
    data.update(kwargs)
    mat = str(data.get("conductor_material") or _h110zt_v1d_get(result, "input_summary.conductor_material") or "copper")
    return "Al" if re.search(r"al", mat, re.I) else "Cu"


def _h110zt_v1d_insulation(result, args, kwargs):
    data = {}
    if args and isinstance(args[0], dict):
        data.update(args[0])
    data.update(kwargs)
    return str(data.get("insulation_type") or _h110zt_v1d_get(result, "input_summary.insulation_type") or "XLPE").upper()


def _h110zt_v1d_system(result, args, kwargs):
    data = {}
    if args and isinstance(args[0], dict):
        data.update(args[0])
    data.update(kwargs)
    return str(data.get("system_type") or _h110zt_v1d_get(result, "input_summary.system_type") or "").lower()


def _h110zt_v1d_section_label(sec):
    if sec is None:
        return ""
    if abs(sec - round(sec)) < 1e-9:
        return str(int(round(sec)))
    return ("%.2f" % sec).rstrip("0").rstrip(".")


def _h110zt_v1d_composition(result, args, kwargs, section, parallel):
    ct = _h110zt_v1d_current_type(result, args, kwargs)
    sys_type = _h110zt_v1d_system(result, args, kwargs)
    mat = _h110zt_v1d_material(result, args, kwargs)
    ins = _h110zt_v1d_insulation(result, args, kwargs)
    s = _h110zt_v1d_section_label(section)

    # BLOCK4_3PN_NEUTRAL_COMPOSITION_FIX_V2B
    neutral_raw = None

    if args and isinstance(args[0], dict):
        neutral_raw = args[0].get("neutral_present")

    if neutral_raw is None and isinstance(kwargs, dict):
        neutral_raw = kwargs.get("neutral_present")

    if neutral_raw is None:
        neutral_raw = _h110zt_v1d_get(result, "neutral_present")

    if neutral_raw is None:
        neutral_raw = _h110zt_v1d_get(result, "input_summary.neutral_present")

    if neutral_raw is None:
        neutral_raw = _h110zt_v1d_get(result, "input_payload.neutral_present")

    neutral_present = (
        neutral_raw is True
        or str(neutral_raw).strip().lower() in {"true", "1", "yes", "oui"}
    )

    st = str(sys_type or "").strip().lower()

    is_single_phase = (
        "single" in st
        or st in {
            "1p",
            "1p+n",
            "1p_n",
            "single_phase",
            "single_phase_neutral",
        }
    )

    is_three_phase = (
        "three" in st
        or st in {
            "3p",
            "3pn",
            "3p+n",
            "three_phase",
            "three_phase_neutral",
        }
    )

    if ct == "DC":
        return f"{parallel} circuit DC : conducteur + / conducteur - = 2 \u00d7 1C \u00d7 {s} mm\u00b2 {mat} {ins}"

    if is_single_phase:
        return f"{parallel} circuit : 2 \u00d7 1C \u00d7 {s} mm\u00b2 {mat} {ins} (1P+N)"

    if (
        (is_three_phase and neutral_present)
        or st in {"three_phase_neutral", "3pn", "3p+n"}
        or (is_three_phase and ("+n" in st or "neutral" in st))
    ):
        return f"{parallel} circuit : 4 \u00d7 1C \u00d7 {s} mm\u00b2 {mat} {ins} (3P+N)"

    return f"{parallel} circuit : 3 \u00d7 1C \u00d7 {s} mm\u00b2 {mat} {ins} (3P)"


def _h110zt_v1d_append_warning(result, message):
    if not isinstance(result, dict):
        return
    for key in ("warnings", "alerts", "technical_alerts"):
        arr = result.get(key)
        if not isinstance(arr, list):
            arr = []
        if message not in [str(x) for x in arr]:
            arr.append(message)
        result[key] = arr


def _h110zt_v1d_existing_good_alts(result):
    arr = result.get("engineering_parallel_alternatives")
    if not isinstance(arr, list):
        return []
    return [a for a in arr if isinstance(a, dict) and a.get("status") == "BE_PARALLEL_ALTERNATIVE_COMPLIANT"]


def _h110zt_v1d_add_good_alt(result, alt):
    for key in ("engineering_parallel_alternatives", "multi_parallel_alternatives"):
        arr = result.get(key)
        if not isinstance(arr, list):
            arr = []
        sig = (alt.get("parallel_cables"), alt.get("section_per_cable_mm2"), alt.get("status"))
        exists = False
        for old in arr:
            if isinstance(old, dict) and (old.get("parallel_cables"), old.get("section_per_cable_mm2"), old.get("status")) == sig:
                exists = True
                break
        if not exists:
            arr.append(dict(alt))
        result[key] = arr
    arr = result.get("compliant_alternatives")
    if not isinstance(arr, list):
        arr = []
    sig = (alt.get("parallel_cables"), alt.get("section_per_cable_mm2"), "H1.10ZT_BE_BOUNDARY_PARALLEL_STRATEGY")
    exists = False
    for old in arr:
        if isinstance(old, dict) and (old.get("parallel_cables"), old.get("section_per_cable_mm2"), old.get("origin")) == sig:
            exists = True
            break
    if not exists:
        arr.append({
            "section_mm2": alt.get("section_mm2"),
            "section_per_cable_mm2": alt.get("section_per_cable_mm2"),
            "parallel_cables": alt.get("parallel_cables"),
            "total_equivalent_section_mm2": alt.get("total_equivalent_section_mm2"),
            "composition": alt.get("composition"),
            "voltage_drop_percent": alt.get("voltage_drop_percent"),
            "iz_total_a": alt.get("iz_a"),
            "status": "Alternative parallèle BE conforme",
            "origin": "H1.10ZT_BE_BOUNDARY_PARALLEL_STRATEGY",
            "selection_policy": alt.get("selection_policy"),
        })
    result["compliant_alternatives"] = arr


def _h110zt_v1d_enrich_parallel_boundary(result, args, kwargs):
    if not isinstance(result, dict):
        return result
    contract = result.get("h110zt_section_contract")
    if not isinstance(contract, dict):
        return result
    section = _h110zt_v1d_float(contract.get("section_mm2") or contract.get("section_per_cable_mm2"), None)
    selected_parallel = _h110zt_v1d_parallel(contract.get("parallel_cables") or result.get("parallel_cables") or 1, 1)
    ib = _h110zt_v1d_float(contract.get("ib_a") or _h110zt_v1d_get(result, "cable_result_explanation.ib_a"), None)
    iz = _h110zt_v1d_float(contract.get("iz_a") or _h110zt_v1d_get(result, "selected_cable.iz_total_a") or _h110zt_v1d_get(result, "selected_cable.corrected_ampacity_total_a"), None)
    du = _h110zt_v1d_float(contract.get("voltage_drop_percent") or _h110zt_v1d_get(result, "selected_cable.voltage_drop_percent"), None)
    max_du = _h110zt_v1d_float(contract.get("max_voltage_drop_percent") or result.get("max_voltage_drop_percent"), 5.0)
    if section is None or section <= 0 or selected_parallel != 1:
        return result
    if section < 240 and (ib or 0) < 250:
        return result
    if _h110zt_v1d_existing_good_alts(result):
        return result

    # Determine the minimum number of parallel cables required if keeping the selected per-cable section.
    # This is a boundary strategy: it is not auto-selected; it tells the engineer/user when 2/3/4 are not enough.
    required_by_du = 2
    if du is not None and max_du and max_du > 0:
        required_by_du = max(2, int(math.ceil((du * selected_parallel) / max_du)))
    required_by_thermal = 2
    if ib is not None and iz is not None and iz > 0:
        required_by_thermal = max(2, int(math.ceil((ib * selected_parallel) / iz)))
    par = max(required_by_du, required_by_thermal, 2)
    # keep a defensible BE ceiling; above this, topology/voltage/location must be redesigned.
    if par > 24:
        result["h110zt_parallel_boundary"] = {
            "status": "NO_PRACTICAL_PARALLEL_ALTERNATIVE_WITHIN_24",
            "required_parallel_estimate": par,
            "section_per_cable_mm2": section,
            "reason": "voltage_drop_or_thermal_limit_exceeds_practical_parallel_boundary",
            "recommendations": [
                "augmenter la tension de distribution",
                "réduire la longueur du départ",
                "déplacer l'alimentation ou créer un départ intermédiaire",
                "étudier jeux de barres/canalisations préfabriquées/architecture différente",
            ],
        }
        _h110zt_v1d_append_warning(result, "warning BE: aucune alternative parallèle réaliste <= 24 câbles ne respecte les contraintes; revoir architecture/tension/longueur")
        return result
    alt_iz = (iz / selected_parallel * par) if iz is not None else None
    alt_du = (du * selected_parallel / par) if du is not None else None
    # If computed boundary does not satisfy numerically because of missing data, do not claim compliance.
    if ib is not None and alt_iz is not None and alt_iz + 1e-6 < ib:
        return result
    if alt_du is not None and max_du is not None and alt_du - 1e-6 > max_du:
        return result
    alt = {
        "parallel_cables": par,
        "section_per_cable_mm2": section,
        "section_mm2": section,
        "total_equivalent_section_mm2": round(section * par, 6),
        "total_section_ratio_vs_selected": round((section * par) / max(section * selected_parallel, 1e-9), 6),
        "ib_a": ib,
        "iz_a": round(alt_iz, 6) if isinstance(alt_iz, (int, float)) else alt_iz,
        "voltage_drop_percent": round(alt_du, 6) if isinstance(alt_du, (int, float)) else alt_du,
        "max_voltage_drop_percent": max_du,
        "composition": _h110zt_v1d_composition(result, args, kwargs, section, par),
        "status": "BE_PARALLEL_ALTERNATIVE_COMPLIANT",
        "selection_policy": "alternative_only_user_or_engineer_choice_required",
        "engineering_review_required": True,
        "practicality_note": "alternative de frontière calculée; valider encombrement, cheminement, protections, raccordement, équilibrage, échauffement, sélectivité et coût avant exécution",
        "origin": "H1.10ZT_V1D_BOUNDARY_PARALLEL_ALTERNATIVE",
    }
    _h110zt_v1d_add_good_alt(result, alt)
    result["h110zt_parallel_boundary"] = {
        "status": "BOUNDARY_PARALLEL_ALTERNATIVE_ADDED",
        "required_parallel_cables": par,
        "section_per_cable_mm2": section,
        "computed_voltage_drop_percent": alt.get("voltage_drop_percent"),
        "computed_iz_a": alt.get("iz_a"),
        "policy": "do_not_auto_select_boundary_alternative",
    }
    _h110zt_v1d_append_warning(result, "info BE: alternative parallèle de frontière ajoutée; choix final à valider par l'ingénieur")
    return result


def run_premium_cable_sizing(*args, **kwargs):
    result = _H110ZT_V1D_PREVIOUS_RUN_PREMIUM_CABLE_SIZING(*args, **kwargs)
    try:
        return _h110zt_v1d_enrich_parallel_boundary(result, args, kwargs)
    except Exception as exc:
        if isinstance(result, dict):
            result.setdefault("h110zt_parallel_boundary", {})["error"] = repr(exc)
        return result

# <<< BLOCK4 H1.10ZT V1D BE PARALLEL BOUNDARY ALTERNATIVES <<<

# >>> BLOCK4 H1.10ZV V1B WORLD CLASS AC SINGLE PHASE REROUTE + BE POLICY >>>
# World-class post-wrapper:
# 1) normalize AC single_phase aliases before the engine chain so kW/kVA use Uphase, not a 400 V fallback.
# 2) expose BE-grade parallel/architecture strategy for large/high-current feeders.
_H110ZV_V1B_PREVIOUS_RUN_PREMIUM_CABLE_SIZING = run_premium_cable_sizing


def _h110zv_float(value, default=None):
    try:
        if value is None or value == "" or isinstance(value, bool):
            return default
        if isinstance(value, (int, float)):
            v = float(value)
            return v if math.isfinite(v) else default
        m = re.search(r"[-+]?\d+(?:[\.,]\d+)?", str(value))
        if not m:
            return default
        v = float(m.group(0).replace(",", "."))
        return v if math.isfinite(v) else default
    except Exception:
        return default


def _h110zv_get(root, path, default=None):
    cur = root
    for part in str(path).split("."):
        if isinstance(cur, dict):
            cur = cur.get(part, default)
        elif isinstance(cur, list) and part.isdigit():
            idx = int(part)
            cur = cur[idx] if 0 <= idx < len(cur) else default
        else:
            return default
    return cur


def _h110zv_collect_input(args, kwargs):
    if args and isinstance(args[0], dict):
        data = dict(args[0])
        data.update(kwargs)
        return data
    return dict(kwargs)


def _h110zv_rebuild_call(args, kwargs, data):
    # The engine has historically accepted kwargs in the tests and UI backend adapter.
    # Preserve dict-call style only when it was the sole positional input.
    if args and isinstance(args[0], dict) and len(args) == 1 and not kwargs:
        return (data,), {}
    return (), data


def _h110zv_current_type(data):
    ct = str(data.get("current_type") or data.get("type_courant") or "").upper()
    st = str(data.get("system_type") or "").lower()
    if ct == "DC" or st == "dc":
        return "DC"
    return "AC"


def _h110zv_normalize_input(data):
    out = dict(data)
    if _h110zv_current_type(out) != "AC":
        return out, []
    system_type = str(out.get("system_type") or "").strip().lower().replace("-", "_").replace(" ", "_")
    aliases = {"single", "single_phase", "singlephase", "single_phase_2wire", "1p", "1p_n", "1p+n", "mono", "monophase", "monophasé", "phase_neutral"}
    if system_type in aliases:
        out["system_type"] = "single_phase_neutral"
        out["neutral_present"] = True
        return out, ["AC_SINGLE_PHASE_ALIAS_NORMALIZED_TO_SINGLE_PHASE_NEUTRAL"]
    return out, []


def _h110zv_input_mode(data):
    return str(data.get("input_mode") or data.get("mode_entree") or "").strip().lower().replace(" ", "_").replace("-", "_")


def _h110zv_is_single_phase_ac(data):
    if _h110zv_current_type(data) != "AC":
        return False
    st = str(data.get("system_type") or "").strip().lower().replace("-", "_").replace(" ", "_")
    aliases = {"single", "single_phase", "singlephase", "single_phase_2wire", "single_phase_neutral", "1p", "1p_n", "1p+n", "mono", "monophase", "monophasé", "phase_neutral"}
    return st in aliases


def _h110zv_get_power_value(data, keys):
    for key in keys:
        v = _h110zv_float(data.get(key), None)
        if v is not None:
            return v
    return None


def _h110zv_single_phase_power_current(data):
    """Return (base_current_without_margin, design_current_with_margin, reason) for AC 1P power modes."""
    if not _h110zv_is_single_phase_ac(data):
        return None, None, None
    mode = _h110zv_input_mode(data)
    voltage = _h110zv_float(data.get("voltage") or data.get("voltage_v") or data.get("u_v"), None)
    if voltage is None or voltage <= 0:
        return None, None, None
    margin = _h110zv_float(data.get("future_margin_percent") or data.get("margin_percent") or 0, 0.0) or 0.0
    if mode in {"kw", "power_kw", "active_power_kw", "p_kw"}:
        p_kw = _h110zv_get_power_value(data, ["power_kw", "kw", "active_power_kw", "p_kw", "load_power_kw"])
        pf = _h110zv_float(data.get("power_factor") or data.get("cos_phi") or data.get("cosphi"), 1.0)
        if p_kw is None or p_kw < 0 or pf is None or pf <= 0:
            return None, None, None
        base = p_kw * 1000.0 / (voltage * pf)
        return base, base * (1.0 + margin / 100.0), "AC_SINGLE_PHASE_KW_REROUTED_TO_CURRENT_MODE_WITH_U_PHASE_AND_COSPHI"
    if mode in {"kva", "power_kva", "apparent_power_kva", "s_kva"}:
        s_kva = _h110zv_get_power_value(data, ["power_kva", "kva", "apparent_power_kva", "s_kva", "load_power_kva"])
        if s_kva is None or s_kva < 0:
            return None, None, None
        base = s_kva * 1000.0 / voltage
        return base, base * (1.0 + margin / 100.0), "AC_SINGLE_PHASE_KVA_REROUTED_TO_CURRENT_MODE_WITH_U_PHASE_NO_COSPHI"
    return None, None, None


def _h110zv_payload_for_current_mode(data, base_current):
    p = dict(data)
    p["current_type"] = "AC"
    p["system_type"] = "single_phase_neutral"
    p["neutral_present"] = True
    p["input_mode"] = "current_a"
    p["current_a"] = base_current
    # Avoid stale power-mode branches in older wrappers while preserving trace below.
    p.pop("power_kw", None); p.pop("kw", None); p.pop("active_power_kw", None); p.pop("p_kw", None); p.pop("load_power_kw", None)
    p.pop("power_kva", None); p.pop("kva", None); p.pop("apparent_power_kva", None); p.pop("s_kva", None); p.pop("load_power_kva", None)
    return p


def _h110zv_force_design_current(result, expected_ib):
    if not isinstance(result, dict) or expected_ib is None:
        return
    for key in ("ib_a", "design_current_a", "calculated_current_a"):
        result[key] = expected_ib
    c = result.get("h110zt_section_contract")
    if isinstance(c, dict):
        c["ib_a"] = expected_ib
        c["design_current_a"] = expected_ib
    sc = result.get("selected_cable")
    if isinstance(sc, dict):
        sc["ib_a"] = expected_ib
        sc["design_current_a"] = expected_ib
    ce = result.get("cable_result_explanation")
    if isinstance(ce, dict):
        ce["ib_a"] = expected_ib
        ce["design_current_a"] = expected_ib


def _h110zv_num_path(result, paths, default=None):
    for p in paths:
        v = _h110zv_float(_h110zv_get(result, p), None)
        if v is not None:
            return v
    return default


def _h110zv_contract(result):
    c = result.get("h110zt_section_contract") if isinstance(result, dict) else None
    return c if isinstance(c, dict) else {}


def _h110zv_section(result):
    c = _h110zv_contract(result)
    return _h110zv_float(c.get("section_per_cable_mm2") or c.get("section_mm2") or result.get("selected_section_mm2") if isinstance(result, dict) else None, None)


def _h110zv_ib(result):
    return _h110zv_num_path(result, [
        "h110zt_section_contract.ib_a", "selected_cable.ib_a", "selected_cable.design_current_a",
        "cable_result_explanation.ib_a", "ib_a", "design_current_a", "current_a",
    ], None)


def _h110zv_iz(result):
    return _h110zv_num_path(result, [
        "h110zt_section_contract.iz_a", "selected_cable.corrected_ampacity_total_a", "selected_cable.iz_total_a",
        "selected_cable.corrected_ampacity_a", "selected_cable.iz_a", "iz_a",
    ], None)


def _h110zv_du(result):
    return _h110zv_num_path(result, [
        "h110zt_section_contract.voltage_drop_percent", "selected_cable.voltage_drop_percent",
        "voltage_drop.percent", "voltage_drop_percent",
    ], None)


def _h110zv_max_du(result, data):
    v = _h110zv_float(data.get("max_voltage_drop_percent") or data.get("voltage_drop_limit_percent"), None)
    if v is not None and v > 0:
        return v
    return _h110zv_float(_h110zv_get(result, "h110zt_section_contract.max_voltage_drop_percent"), 5.0) or 5.0


def _h110zv_parallel(result, data):
    v = _h110zv_float(_h110zv_get(result, "h110zt_section_contract.parallel_cables") or result.get("parallel_cables") or data.get("parallel_cables"), 1)
    try:
        return max(1, int(round(v)))
    except Exception:
        return 1


def _h110zv_good_alts(result):
    out = []
    if not isinstance(result, dict):
        return out
    for key in ("engineering_parallel_alternatives", "multi_parallel_alternatives", "compliant_alternatives"):
        arr = result.get(key)
        if isinstance(arr, list):
            for item in arr:
                if isinstance(item, dict):
                    status = str(item.get("status") or item.get("compliance_status") or "").lower()
                    if "parallel" in status and ("conform" in status or "compliant" in status):
                        out.append(item)
    return out


def _h110zv_composition(data, result, section, par):
    ct = _h110zv_current_type(data)
    sys_type = str(data.get("system_type") or "").lower()

    mat_raw = str(
        data.get("conductor_material")
        or _h110zv_get(result, "input_summary.conductor_material")
        or "copper"
    )
    mat = "Al" if re.search(r"al", mat_raw, re.I) else "Cu"

    ins = str(
        data.get("insulation_type")
        or _h110zv_get(result, "input_summary.insulation_type")
        or "XLPE"
    ).upper()

    sec = (
        str(int(section))
        if abs(section - round(section)) < 1e-9
        else ("%.2f" % section).rstrip("0").rstrip(".")
    )

    # BLOCK4_3PN_NEUTRAL_COMPOSITION_FIX_V2B
    neutral_raw = data.get("neutral_present")

    if neutral_raw is None:
        neutral_raw = _h110zv_get(result, "neutral_present")

    if neutral_raw is None:
        neutral_raw = _h110zv_get(result, "input_summary.neutral_present")

    if neutral_raw is None:
        neutral_raw = _h110zv_get(result, "input_payload.neutral_present")

    neutral_present = (
        neutral_raw is True
        or str(neutral_raw).strip().lower() in {"true", "1", "yes", "oui"}
    )

    st = str(sys_type or "").strip().lower()

    is_single_phase = (
        "single" in st
        or st in {
            "1p",
            "1p+n",
            "1p_n",
            "single_phase",
            "single_phase_neutral",
        }
    )

    is_three_phase = (
        "three" in st
        or st in {
            "3p",
            "3pn",
            "3p+n",
            "three_phase",
            "three_phase_neutral",
        }
    )

    if ct == "DC":
        return f"{par} circuit DC : conducteur + / conducteur - = 2 \u00d7 1C \u00d7 {sec} mm\u00b2 {mat} {ins}"

    if is_single_phase:
        return f"{par} circuit : 2 \u00d7 1C \u00d7 {sec} mm\u00b2 {mat} {ins} (1P+N)"

    if (
        (is_three_phase and neutral_present)
        or st in {"three_phase_neutral", "3pn", "3p+n"}
        or (is_three_phase and ("+n" in st or "neutral" in st))
    ):
        return f"{par} circuit : 4 \u00d7 1C \u00d7 {sec} mm\u00b2 {mat} {ins} (3P+N)"

    return f"{par} circuit : 3 \u00d7 1C \u00d7 {sec} mm\u00b2 {mat} {ins} (3P)"


def _h110zv_add_warning(result, msg):
    if not isinstance(result, dict):
        return
    for key in ("warnings", "alerts", "technical_alerts"):
        arr = result.get(key)
        if not isinstance(arr, list):
            arr = []
        if msg not in [str(x) for x in arr]:
            arr.append(msg)
        result[key] = arr


def _h110zv_add_alt(result, alt):
    if not isinstance(result, dict):
        return
    for key in ("engineering_parallel_alternatives", "multi_parallel_alternatives"):
        arr = result.get(key)
        if not isinstance(arr, list):
            arr = []
        sig = (alt.get("parallel_cables"), alt.get("section_per_cable_mm2"), alt.get("origin"), alt.get("status"))
        if not any(isinstance(old, dict) and (old.get("parallel_cables"), old.get("section_per_cable_mm2"), old.get("origin"), old.get("status")) == sig for old in arr):
            arr.append(dict(alt))
        result[key] = arr
    arr = result.get("compliant_alternatives")
    if not isinstance(arr, list):
        arr = []
    if alt.get("status") == "BE_PARALLEL_ALTERNATIVE_COMPLIANT":
        arr.append({
            "section_mm2": alt.get("section_mm2"),
            "section_per_cable_mm2": alt.get("section_per_cable_mm2"),
            "parallel_cables": alt.get("parallel_cables"),
            "total_equivalent_section_mm2": alt.get("total_equivalent_section_mm2"),
            "composition": alt.get("composition"),
            "voltage_drop_percent": alt.get("voltage_drop_percent"),
            "iz_total_a": alt.get("iz_a"),
            "status": "Alternative parallèle BE conforme",
            "origin": "H1.10ZV_BE_PARALLEL_POLICY",
        })
        result["compliant_alternatives"] = arr


def _h110zv_run_parallel_probe(data, par):
    p = dict(data)
    p["parallel_cables"] = par
    p["parallel_count"] = par
    return _H110ZV_V1B_PREVIOUS_RUN_PREMIUM_CABLE_SIZING(**p)


def _h110zv_enrich_parallel_policy(result, normalized_data):
    if not isinstance(result, dict):
        return result
    section = _h110zv_section(result)
    ib = _h110zv_ib(result)
    iz = _h110zv_iz(result)
    du = _h110zv_du(result)
    maxdu = _h110zv_max_du(result, normalized_data)
    par0 = _h110zv_parallel(result, normalized_data)
    if par0 != 1:
        return result
    large_or_high = (section is not None and section >= 150) or (ib is not None and ib >= 250)
    no_section_high = section is None and ib is not None and ib >= 250
    if not large_or_high and not no_section_high:
        return result
    if _h110zv_good_alts(result):
        return result

    # Try practical 2/3/4 alternatives first.
    if section is not None:
        for par in (2, 3, 4):
            try:
                alt_res = _h110zv_run_parallel_probe(normalized_data, par)
                if not isinstance(alt_res, dict):
                    continue
                alt_c = _h110zv_contract(alt_res)
                alt_sec = _h110zv_float(alt_c.get("section_per_cable_mm2") or alt_c.get("section_mm2") or alt_res.get("selected_section_mm2"), None)
                alt_ib = _h110zv_ib(alt_res) or ib
                alt_iz = _h110zv_iz(alt_res)
                alt_du = _h110zv_du(alt_res)
                if alt_sec is None or alt_sec <= 0:
                    continue
                if alt_iz is not None and alt_ib is not None and alt_iz + 1e-6 < alt_ib:
                    continue
                if alt_du is not None and maxdu is not None and alt_du - 1e-6 > maxdu:
                    continue
                _h110zv_add_alt(result, {
                    "parallel_cables": par,
                    "section_per_cable_mm2": alt_sec,
                    "section_mm2": alt_sec,
                    "total_equivalent_section_mm2": round(alt_sec * par, 6),
                    "total_section_ratio_vs_selected": round((alt_sec * par) / max(section * par0, 1e-9), 6) if section else None,
                    "ib_a": alt_ib,
                    "iz_a": alt_iz,
                    "voltage_drop_percent": alt_du,
                    "max_voltage_drop_percent": maxdu,
                    "composition": _h110zv_composition(normalized_data, alt_res, alt_sec, par),
                    "status": "BE_PARALLEL_ALTERNATIVE_COMPLIANT",
                    "selection_policy": "alternative_only_user_or_engineer_choice_required",
                    "engineering_review_required": False,
                    "origin": "H1.10ZV_V1B_PRACTICAL_PARALLEL_ALTERNATIVE",
                })
            except Exception:
                continue
        if _h110zv_good_alts(result):
            return result

    # If no practical parallel solution is available or there is no final section,
    # expose architecture review explicitly. This is not a compliant cable alternative.
    required_by_du = None
    if section is not None and du is not None and maxdu and maxdu > 0:
        required_by_du = int(math.ceil(max(du / maxdu, 0)))
    required_by_thermal = None
    if section is not None and ib is not None and iz is not None and iz > 0:
        required_by_thermal = int(math.ceil(max(ib / iz, 0)))
    required_estimate = max([x for x in [required_by_du, required_by_thermal, 2] if x is not None])
    result["h110zv_architecture_review"] = {
        "status": "ARCHITECTURE_REVIEW_REQUIRED",
        "reason": "no_practical_2_3_4_parallel_cable_solution_or_no_final_section",
        "estimated_parallel_cables_if_same_section": required_estimate if section is not None else None,
        "section_per_cable_mm2": section,
        "ib_a": ib,
        "iz_a": iz,
        "voltage_drop_percent": du,
        "max_voltage_drop_percent": maxdu,
        "recommendations": [
            "augmenter la tension de distribution",
            "réduire la longueur du départ",
            "rapprocher la source ou créer un départ intermédiaire",
            "étudier jeux de barres, canalisation préfabriquée ou architecture différente",
            "valider protections, sélectivité, raccordement, cheminement, échauffement et coût",
        ],
        "selection_policy": "do_not_auto_select_architecture_review",
        "origin": "H1.10ZV_V1B_WORLD_CLASS_BE_POLICY",
    }
    # Keep one non-compliant architecture item in the alternatives arrays so UI/PDF can display a BE strategy.
    _h110zv_add_alt(result, {
        "parallel_cables": required_estimate if section is not None else None,
        "section_per_cable_mm2": section,
        "section_mm2": section,
        "total_equivalent_section_mm2": round(section * required_estimate, 6) if section is not None and required_estimate else None,
        "ib_a": ib,
        "iz_a": iz,
        "voltage_drop_percent": du,
        "max_voltage_drop_percent": maxdu,
        "composition": _h110zv_composition(normalized_data, result, section, required_estimate) if section is not None else None,
        "status": "BE_ARCHITECTURE_REVIEW_REQUIRED_NOT_AUTO_COMPLIANT",
        "selection_policy": "architecture_review_only_not_a_validated_cable_selection",
        "engineering_review_required": True,
        "origin": "H1.10ZV_V1B_ARCHITECTURE_REVIEW_BOUNDARY",
    })
    _h110zv_add_warning(result, "warning BE: architecture à revoir; la solution câble parallèle pratique n'est pas automatiquement validée")
    return result


def run_premium_cable_sizing(*args, **kwargs):
    incoming = _h110zv_collect_input(args, kwargs)
    normalized, notes = _h110zv_normalize_input(incoming)
    base_current, expected_ib, reroute_reason = _h110zv_single_phase_power_current(normalized)
    call_data = _h110zv_payload_for_current_mode(normalized, base_current) if base_current is not None and expected_ib is not None else normalized
    new_args, new_kwargs = _h110zv_rebuild_call(args, kwargs, call_data)
    result = _H110ZV_V1B_PREVIOUS_RUN_PREMIUM_CABLE_SIZING(*new_args, **new_kwargs)
    try:
        if isinstance(result, dict):
            if notes or reroute_reason:
                norm = result.setdefault("h110zv_input_normalization", {})
                if notes:
                    norm["notes"] = notes
                    norm["original_system_type"] = incoming.get("system_type")
                    norm["normalized_system_type"] = normalized.get("system_type")
                if reroute_reason:
                    norm["power_mode_reroute"] = reroute_reason
                    norm["original_input_mode"] = incoming.get("input_mode")
                    norm["current_mode_base_current_a"] = base_current
                    norm["expected_design_current_a"] = expected_ib
                    result["h110zv_original_power_input"] = {
                        "input_mode": incoming.get("input_mode"),
                        "power_kw": incoming.get("power_kw"),
                        "power_kva": incoming.get("power_kva"),
                        "voltage": incoming.get("voltage"),
                        "power_factor": incoming.get("power_factor"),
                        "future_margin_percent": incoming.get("future_margin_percent"),
                    }
                    _h110zv_force_design_current(result, expected_ib)
            result = _h110zv_enrich_parallel_policy(result, call_data)
        return result
    except Exception as exc:
        if isinstance(result, dict):
            result.setdefault("h110zv_world_class_policy", {})["error"] = repr(exc)
        return result

# <<< BLOCK4 H1.10ZV V1B WORLD CLASS AC SINGLE PHASE REROUTE + BE POLICY <<<

# >>> BLOCK4 H1.10ZX V1 CERTIFICATION GRADE FAIL CLOSED INPUT VALIDATION >>>
# Certification-grade pre-wrapper:
# Invalid/non-physical inputs must fail closed before any section is produced.
# This intentionally raises ValueError so API/adapters can reject the request instead of
# returning a clean compliant result from sanitized/default values.
import math as _h110zx_math
import re as _h110zx_re

_H110ZX_V1_PREVIOUS_RUN_PREMIUM_CABLE_SIZING = run_premium_cable_sizing


def _h110zx_float(value, default=None):
    try:
        if value is None or value == "" or isinstance(value, bool):
            return default
        if isinstance(value, (int, float)):
            v = float(value)
            return v if _h110zx_math.isfinite(v) else default
        m = _h110zx_re.search(r"[-+]?\d+(?:[\.,]\d+)?", str(value))
        if not m:
            return default
        v = float(m.group(0).replace(",", "."))
        return v if _h110zx_math.isfinite(v) else default
    except Exception:
        return default


def _h110zx_collect_input(args, kwargs):
    if args and isinstance(args[0], dict):
        data = dict(args[0])
        data.update(kwargs)
        return data
    return dict(kwargs)


def _h110zx_mode(data):
    return str(data.get("input_mode") or data.get("mode_entree") or "").strip().lower().replace(" ", "_").replace("-", "_")


def _h110zx_current_type(data):
    raw = data.get("current_type", data.get("type_courant", None))
    if raw is None:
        st = str(data.get("system_type") or "").lower()
        return "DC" if st == "dc" else "AC"
    return str(raw).strip().upper()


def _h110zx_power_value(data, keys):
    for key in keys:
        v = _h110zx_float(data.get(key), None)
        if v is not None:
            return v
    return None


def _h110zx_has(data, *keys):
    return any(k in data and data.get(k) is not None and data.get(k) != "" for k in keys)


def _h110zx_validate_fail_closed(data):
    errors = []
    ct = _h110zx_current_type(data)
    mode = _h110zx_mode(data)

    if ct not in {"AC", "DC"}:
        errors.append(f"current_type_invalid:{ct or 'missing'}")

    if mode not in {"current_a", "current", "a", "kw", "power_kw", "active_power_kw", "p_kw", "kva", "power_kva", "apparent_power_kva", "s_kva", "useful_kw", "useful_power_kw"}:
        errors.append(f"input_mode_invalid:{mode or 'missing'}")

    voltage = _h110zx_float(data.get("voltage") or data.get("voltage_v") or data.get("u_v"), None)
    if voltage is None or voltage <= 0:
        errors.append("voltage_must_be_positive")

    length = _h110zx_float(data.get("length_m") or data.get("length") or data.get("cable_length_m"), None)
    if length is None or length < 0:
        errors.append("length_must_be_non_negative")

    max_du = _h110zx_float(data.get("max_voltage_drop_percent") or data.get("voltage_drop_limit_percent"), None)
    if max_du is None or max_du <= 0:
        errors.append("max_voltage_drop_percent_must_be_positive")

    par = _h110zx_float(data.get("parallel_cables", data.get("parallel_count", 1)), 1)
    if par is None or par < 1:
        errors.append("parallel_cables_must_be_at_least_1")

    grouping = _h110zx_float(data.get("grouping_circuits"), 1)
    if grouping is not None and grouping < 1:
        errors.append("grouping_circuits_must_be_at_least_1")

    margin = _h110zx_float(data.get("future_margin_percent") or data.get("margin_percent") or 0, 0)
    if margin is not None and margin < 0:
        errors.append("future_margin_percent_must_be_non_negative")

    normalized_mode = mode
    if normalized_mode in {"current", "a"}:
        normalized_mode = "current_a"
    elif normalized_mode in {"power_kw", "active_power_kw", "p_kw"}:
        normalized_mode = "kw"
    elif normalized_mode in {"power_kva", "apparent_power_kva", "s_kva"}:
        normalized_mode = "kva"
    elif normalized_mode == "useful_power_kw":
        normalized_mode = "useful_kw"

    if normalized_mode == "current_a":
        current = _h110zx_float(data.get("current_a") or data.get("current") or data.get("ib_a"), None)
        if current is None or current <= 0:
            errors.append("current_a_must_be_positive")

    if normalized_mode == "kw":
        p_kw = _h110zx_power_value(data, ["power_kw", "kw", "active_power_kw", "p_kw", "load_power_kw"])
        if p_kw is None or p_kw <= 0:
            errors.append("power_kw_must_be_positive")
        if ct == "AC":
            pf = _h110zx_float(data.get("power_factor") or data.get("cos_phi") or data.get("cosphi"), None)
            if pf is None or pf <= 0 or pf > 1:
                errors.append("ac_kw_power_factor_must_be_in_0_1_interval")

    if normalized_mode == "kva":
        s_kva = _h110zx_power_value(data, ["power_kva", "kva", "apparent_power_kva", "s_kva", "load_power_kva"])
        if s_kva is None or s_kva <= 0:
            errors.append("power_kva_must_be_positive")
        # cosphi is intentionally not validated/applied for kVA; it is not part of the apparent-power current formula.

    if normalized_mode == "useful_kw":
        if ct != "DC":
            errors.append("useful_kw_mode_supported_only_for_dc")
        p_useful = _h110zx_power_value(data, ["useful_power_kw", "useful_kw", "power_kw", "kw"])
        if p_useful is None or p_useful <= 0:
            errors.append("useful_power_kw_must_be_positive")
        eff = _h110zx_float(data.get("efficiency"), 1.0)
        if eff is None or eff <= 0 or eff > 1:
            errors.append("efficiency_must_be_in_0_1_interval")

    # DC does not use cosphi; if provided it must not be negative when it leaks from UI payloads.
    if ct == "DC" and _h110zx_has(data, "power_factor", "cos_phi", "cosphi"):
        pf_dc = _h110zx_float(data.get("power_factor") or data.get("cos_phi") or data.get("cosphi"), 1.0)
        if pf_dc is None or pf_dc < 0:
            errors.append("dc_power_factor_placeholder_must_not_be_negative")

    if errors:
        raise ValueError("INVALID_INPUT_FAIL_CLOSED: " + "; ".join(errors))


def run_premium_cable_sizing(*args, **kwargs):
    data = _h110zx_collect_input(args, kwargs)
    _h110zx_validate_fail_closed(data)
    return _H110ZX_V1_PREVIOUS_RUN_PREMIUM_CABLE_SIZING(*args, **kwargs)

# <<< BLOCK4 H1.10ZX V1 CERTIFICATION GRADE FAIL CLOSED INPUT VALIDATION <<<

# === H1.10ZZB_V1B_MULTICABLE_PER_CONDUCTOR_VISIBLE_SOLUTIONS START ===
# Certification-grade BE UI support:
# expose canonical multi-cable-per-conductor alternatives without changing the selected cable.
try:
    _H110ZZB_V1B_PREVIOUS_RUN_PREMIUM_CABLE_SIZING = run_premium_cable_sizing
except NameError:  # pragma: no cover
    _H110ZZB_V1B_PREVIOUS_RUN_PREMIUM_CABLE_SIZING = None


def _h110zzb_v1b_to_float(value):
    try:
        if value is None or value == "":
            return None
        return float(value)
    except Exception:
        return None


def _h110zzb_v1b_to_int(value):
    number = _h110zzb_v1b_to_float(value)
    if number is None:
        return None
    try:
        return int(round(number))
    except Exception:
        return None


def _h110zzb_v1b_record(value):
    return value if isinstance(value, dict) else {}


def _h110zzb_v1b_list(value):
    return value if isinstance(value, list) else []


def _h110zzb_v1b_first_number(records, keys):
    for rec in records:
        if not isinstance(rec, dict):
            continue
        for key in keys:
            if key in rec:
                number = _h110zzb_v1b_to_float(rec.get(key))
                if number is not None:
                    return number
    return None


def _h110zzb_v1b_first_text(records, keys):
    for rec in records:
        if not isinstance(rec, dict):
            continue
        for key in keys:
            value = rec.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
    return None


def _h110zzb_v1b_context(result):
    result_rec = _h110zzb_v1b_record(result)
    contract = _h110zzb_v1b_record(
        result_rec.get("h110zt_section_contract")
        or result_rec.get("section_contract")
        or result_rec.get("canonical_section_contract")
    )
    selected = _h110zzb_v1b_record(
        result_rec.get("selected_cable")
        or result_rec.get("optimized_cable", {}).get("selected") if isinstance(result_rec.get("optimized_cable"), dict) else None
    )
    return result_rec, contract, selected


def _h110zzb_v1b_current_kind(result):
    result_rec = _h110zzb_v1b_record(result)
    raw = result_rec.get("current_type") or result_rec.get("type_courant")
    if raw is None:
        raw = _h110zzb_v1b_record(result_rec.get("input_payload")).get("current_type")
    kind = str(raw or "").strip().upper()
    if kind == "DC":
        return "DC"
    return "AC"


def _h110zzb_v1b_per_conductor_label(result):
    return "polarité" if _h110zzb_v1b_current_kind(result) == "DC" else "phase"


def _h110zzb_v1b_candidate_lists(result):
    result_rec = _h110zzb_v1b_record(result)
    ordered_keys = [
        "be_multicable_solutions",
        "multicable_solutions",
        "parallel_multicable_solutions",
        "engineering_parallel_alternatives",
        "be_parallel_alternatives",
        "parallel_alternatives",
        "h110zt_parallel_alternatives",
        "field_parallel_alternatives",
        "parallel_cable_alternatives",
    ]
    out = []
    for key in ordered_keys:
        values = _h110zzb_v1b_list(result_rec.get(key))
        if values:
            out.append((key, values))
    return out


def _h110zzb_v1b_solution_from_item(item, source_key, result):
    if not isinstance(item, dict):
        return None
    parallel = _h110zzb_v1b_to_int(
        item.get("parallel_cables")
        if item.get("parallel_cables") is not None
        else item.get("parallel_count")
        if item.get("parallel_count") is not None
        else item.get("parallel")
    )
    section = _h110zzb_v1b_to_float(
        item.get("section_per_cable_mm2")
        if item.get("section_per_cable_mm2") is not None
        else item.get("section_mm2")
        if item.get("section_mm2") is not None
        else item.get("cable_section_mm2")
    )
    if parallel is None or parallel <= 1 or section is None or section <= 0:
        return None

    equivalent = _h110zzb_v1b_to_float(
        item.get("equivalent_section_per_conductor_mm2")
        if item.get("equivalent_section_per_conductor_mm2") is not None
        else item.get("total_equivalent_section_mm2")
        if item.get("total_equivalent_section_mm2") is not None
        else item.get("equivalent_section_mm2")
    )
    if equivalent is None:
        equivalent = round(parallel * section, 6)

    iz = _h110zzb_v1b_to_float(
        item.get("iz_total_a")
        if item.get("iz_total_a") is not None
        else item.get("iz_a")
        if item.get("iz_a") is not None
        else item.get("corrected_ampacity_total_a")
        if item.get("corrected_ampacity_total_a") is not None
        else item.get("ampacity_a")
    )
    voltage_drop = _h110zzb_v1b_to_float(
        item.get("voltage_drop_percent")
        if item.get("voltage_drop_percent") is not None
        else item.get("du_percent")
        if item.get("du_percent") is not None
        else item.get("voltage_drop_pct")
    )
    ib = _h110zzb_v1b_to_float(
        item.get("ib_a")
        if item.get("ib_a") is not None
        else item.get("design_current_a")
        if item.get("design_current_a") is not None
        else item.get("required_current_a")
    )
    max_du = _h110zzb_v1b_to_float(item.get("max_voltage_drop_percent") or item.get("voltage_drop_limit_percent"))
    review = bool(item.get("engineering_review_required") or item.get("architecture_review_required"))
    label = _h110zzb_v1b_per_conductor_label(result)
    composition = _h110zzb_v1b_first_text([item], ["composition_display", "cable_composition_display", "composition"])
    if not composition:
        composition = f"{parallel} câbles en parallèle par {label} · {section:g} mm² par câble"

    status = "Revue architecture BE requise" if review or parallel >= 5 else "Alternative BE à valider"
    return {
        "solution_kind": "MULTICABLE_PER_CONDUCTOR",
        "source": source_key,
        "parallel_cables_per_conductor": parallel,
        "parallel_cables": parallel,
        "section_per_cable_mm2": section,
        "section_mm2": section,
        "equivalent_section_per_conductor_mm2": equivalent,
        "total_equivalent_section_mm2": equivalent,
        "ib_a": ib,
        "iz_total_a": iz,
        "iz_a": iz,
        "voltage_drop_percent": voltage_drop,
        "max_voltage_drop_percent": max_du,
        "engineering_review_required": review or parallel >= 5,
        "auto_selected": False,
        "selection_policy": "Alternative d'ingénierie non sélectionnée automatiquement; validation BE requise avant application.",
        "status_label": status,
        "per_conductor_label": label,
        "display_label": f"{parallel} câbles en parallèle par {label} · {section:g} mm² par câble",
        "composition_display": composition,
    }


def _h110zzb_v1b_enrich_multicable_solutions(result):
    if not isinstance(result, dict):
        return result
    # Mutate only top-level result copy if caller returns dict. Existing selected solution is preserved.
    solutions = []
    seen = set()
    for source_key, values in _h110zzb_v1b_candidate_lists(result):
        for item in values:
            solution = _h110zzb_v1b_solution_from_item(item, source_key, result)
            if not solution:
                continue
            key = (
                solution.get("parallel_cables_per_conductor"),
                solution.get("section_per_cable_mm2"),
                round(float(solution.get("voltage_drop_percent") or -1), 6),
            )
            if key in seen:
                continue
            seen.add(key)
            solutions.append(solution)

    solutions.sort(
        key=lambda row: (
            int(bool(row.get("engineering_review_required"))),
            row.get("parallel_cables_per_conductor") or 999,
            row.get("section_per_cable_mm2") or 999999,
        )
    )

    result["be_multicable_solutions"] = solutions[:8]
    result["multicable_solutions"] = solutions[:8]
    result["parallel_multicable_solutions"] = solutions[:8]
    result["h110zzb_multicable_policy"] = {
        "enabled": True,
        "marker": "H1.10ZZB_V1B_MULTICABLE_PER_CONDUCTOR_VISIBLE_SOLUTIONS",
        "auto_selection": False,
        "visible_ui_contract": "Solutions multi-câbles par conducteur are alternatives only; canonical selected section remains unchanged.",
        "solutions_count": len(solutions[:8]),
    }
    return result


def run_premium_cable_sizing(*args, **kwargs):
    if _H110ZZB_V1B_PREVIOUS_RUN_PREMIUM_CABLE_SIZING is None:
        raise RuntimeError("H1.10ZZB V1B cannot wrap run_premium_cable_sizing: previous function missing")
    result = _H110ZZB_V1B_PREVIOUS_RUN_PREMIUM_CABLE_SIZING(*args, **kwargs)
    return _h110zzb_v1b_enrich_multicable_solutions(result)
# === H1.10ZZB_V1B_MULTICABLE_PER_CONDUCTOR_VISIBLE_SOLUTIONS END ===

# === H1.10ZZC_V1_MULTICABLE_DC_AC_LABEL_SEMANTIC_FIX START ===
# Semantic label lock for multi-cable alternatives:
# - DC must be displayed as parallel cables per polarity (+ / -), not per phase.
# - AC must be displayed as parallel cables per phase.
# - Alternatives remain engineering options and never replace the canonical selected cable.
try:
    _H110ZZC_V1_PREVIOUS_RUN_PREMIUM_CABLE_SIZING = run_premium_cable_sizing
except NameError:  # pragma: no cover
    _H110ZZC_V1_PREVIOUS_RUN_PREMIUM_CABLE_SIZING = None


def _h110zzc_v1_record(value):
    return value if isinstance(value, dict) else {}


def _h110zzc_v1_list(value):
    return value if isinstance(value, list) else []


def _h110zzc_v1_float(value):
    try:
        if value is None or value == "":
            return None
        return float(value)
    except Exception:
        return None


def _h110zzc_v1_int(value):
    number = _h110zzc_v1_float(value)
    if number is None:
        return None
    try:
        return int(round(number))
    except Exception:
        return None


def _h110zzc_v1_format_mm2(value):
    number = _h110zzc_v1_float(value)
    if number is None:
        return "-"
    if abs(number - round(number)) < 1e-9:
        return str(int(round(number)))
    return ("%.3f" % number).rstrip("0").rstrip(".")


def _h110zzc_v1_collect_texts(result):
    rec = _h110zzc_v1_record(result)
    texts = []
    def add(value):
        if isinstance(value, str) and value.strip():
            texts.append(value.strip())
    for key in ("current_type", "system_type", "type_courant", "network_type", "circuit_type"):
        add(rec.get(key))
    payload = _h110zzc_v1_record(rec.get("input_payload") or rec.get("payload") or rec.get("request_payload"))
    for key in ("current_type", "system_type", "type_courant", "network_type", "circuit_type"):
        add(payload.get(key))
    for top_key in ("h110zt_section_contract", "section_contract", "canonical_section_contract", "selected_cable", "optimized_cable", "cable_circuit_composition"):
        obj = _h110zzc_v1_record(rec.get(top_key))
        for key in ("current_type", "system_type", "composition_display", "cable_composition_display", "composition", "circuit_type", "phase_configuration"):
            add(obj.get(key))
        selected = _h110zzc_v1_record(obj.get("selected"))
        for key in ("current_type", "system_type", "composition_display", "cable_composition_display", "composition", "circuit_type", "phase_configuration"):
            add(selected.get(key))
    for key in ("be_multicable_solutions", "multicable_solutions", "parallel_multicable_solutions", "engineering_parallel_alternatives"):
        for item in _h110zzc_v1_list(rec.get(key))[:3]:
            item_rec = _h110zzc_v1_record(item)
            for item_key in ("display_label", "composition_display", "composition", "per_conductor_label"):
                add(item_rec.get(item_key))
    return " | ".join(texts).lower()


def _h110zzc_v1_current_kind(result):
    text = _h110zzc_v1_collect_texts(result)
    dc_tokens = ("dc", "courant continu", "conducteur +", "polarité", "polarite", "system_type:dc")
    if any(token in text for token in dc_tokens):
        return "DC"
    return "AC"


def _h110zzc_v1_solution_lists(result):
    rec = _h110zzc_v1_record(result)
    keys = [
        "be_multicable_solutions",
        "multicable_solutions",
        "parallel_multicable_solutions",
        "engineering_parallel_alternatives",
        "be_parallel_alternatives",
        "parallel_alternatives",
        "h110zt_parallel_alternatives",
    ]
    return [(key, _h110zzc_v1_list(rec.get(key))) for key in keys if isinstance(rec.get(key), list)]


def _h110zzc_v1_normalize_solution(solution, current_kind):
    if not isinstance(solution, dict):
        return solution
    parallel = _h110zzc_v1_int(
        solution.get("parallel_cables_per_conductor")
        if solution.get("parallel_cables_per_conductor") is not None
        else solution.get("parallel_cables")
        if solution.get("parallel_cables") is not None
        else solution.get("parallel_count")
        if solution.get("parallel_count") is not None
        else solution.get("parallel")
    )
    section = _h110zzc_v1_float(
        solution.get("section_per_cable_mm2")
        if solution.get("section_per_cable_mm2") is not None
        else solution.get("section_mm2")
        if solution.get("section_mm2") is not None
        else solution.get("cable_section_mm2")
    )
    if parallel is None or parallel <= 1 or section is None or section <= 0:
        return solution

    label = "polarité" if current_kind == "DC" else "phase"
    section_label = _h110zzc_v1_format_mm2(section)
    solution["per_conductor_label"] = label
    solution["parallel_cables_per_conductor"] = parallel
    solution["parallel_cables"] = parallel
    solution["section_per_cable_mm2"] = section
    solution["section_mm2"] = section
    solution["auto_selected"] = False
    solution["selection_policy"] = "Alternative d'ingénierie non sélectionnée automatiquement; validation BE requise avant application."
    solution["display_label"] = f"{parallel} câbles en parallèle par {label} · {section_label} mm² par câble"

    if current_kind == "DC":
        total_1c = parallel * 2
        solution["composition_display"] = (
            f"{parallel} câbles en parallèle par polarité · + : {parallel} × 1C × {section_label} mm² · "
            f"- : {parallel} × 1C × {section_label} mm² · total : {total_1c} × 1C"
        )
    else:
        solution["composition_display"] = f"{parallel} câbles en parallèle par phase · {section_label} mm² par câble"

    review = bool(solution.get("engineering_review_required") or solution.get("architecture_review_required") or parallel >= 5)
    solution["engineering_review_required"] = review
    solution["status_label"] = "Revue architecture BE requise" if review else "Alternative BE à valider"
    solution["h110zzc_semantic_label_lock"] = True
    return solution


def _h110zzc_v1_apply_semantic_labels(result):
    if not isinstance(result, dict):
        return result
    current_kind = _h110zzc_v1_current_kind(result)
    canonical_keys = ("be_multicable_solutions", "multicable_solutions", "parallel_multicable_solutions")
    for key, values in _h110zzc_v1_solution_lists(result):
        normalized = []
        for item in values:
            item2 = _h110zzc_v1_normalize_solution(item, current_kind)
            normalized.append(item2)
        result[key] = normalized
    policy = _h110zzc_v1_record(result.get("h110zzb_multicable_policy"))
    policy.update({
        "h110zzc_semantic_label_lock": True,
        "current_kind_detected": current_kind,
        "dc_label_policy": "DC alternatives must be displayed per polarity (+ / -), not per phase.",
        "ac_label_policy": "AC alternatives must be displayed per phase.",
    })
    result["h110zzb_multicable_policy"] = policy
    return result


def run_premium_cable_sizing(*args, **kwargs):
    if _H110ZZC_V1_PREVIOUS_RUN_PREMIUM_CABLE_SIZING is None:
        raise RuntimeError("H1.10ZZC V1 cannot wrap run_premium_cable_sizing: previous function missing")
    result = _H110ZZC_V1_PREVIOUS_RUN_PREMIUM_CABLE_SIZING(*args, **kwargs)
    return _h110zzc_v1_apply_semantic_labels(result)
# === H1.10ZZC_V1_MULTICABLE_DC_AC_LABEL_SEMANTIC_FIX END ===

# --- H1.10ZZG V1 START: UNIFY OPTIONS ANALYTICS AC/DC CONTRACT ---
# H1.10ZZG_V1_UNIFY_OPTIONS_ANALYTICS_AC_DC_CONTRACT
# The selected cable decision is NOT changed here. This wrapper only enriches/normalizes
# option analytics fields so the visible UI can render AC and DC options with the same
# Iz/voltage-drop/bar/color contract.

_H110ZZG_V1_PREVIOUS_RUN_PREMIUM_CABLE_SIZING = run_premium_cable_sizing


def _h110zzg_v1_as_dict(value):
    return value if isinstance(value, dict) else {}


def _h110zzg_v1_as_list(value):
    return value if isinstance(value, list) else []


def _h110zzg_v1_first_number(obj, keys):
    if not isinstance(obj, dict):
        return None
    for key in keys:
        value = obj.get(key)
        if isinstance(value, bool) or value is None:
            continue
        try:
            if isinstance(value, str) and not value.strip():
                continue
            return float(value)
        except Exception:
            continue
    return None


def _h110zzg_v1_first_text(obj, keys):
    if not isinstance(obj, dict):
        return None
    for key in keys:
        value = obj.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def _h110zzg_v1_selected_section(result):
    sources = [
        _h110zzg_v1_as_dict(result.get("h110zt_section_contract")),
        _h110zzg_v1_as_dict(result.get("selected_cable")),
        _h110zzg_v1_as_dict(result.get("optimized_cable")),
        _h110zzg_v1_as_dict(_h110zzg_v1_as_dict(result.get("optimized_cable")).get("selected")),
    ]
    for source in sources:
        value = _h110zzg_v1_first_number(source, [
            "section_per_cable_mm2", "selected_section_mm2", "recommended_section_mm2",
            "section_mm2", "unit_section_mm2", "equivalent_section_mm2",
        ])
        if value is not None:
            return value
    return None


def _h110zzg_v1_required_current(result):
    sources = [
        result,
        _h110zzg_v1_as_dict(result.get("selected_cable")),
        _h110zzg_v1_as_dict(result.get("optimized_cable")),
        _h110zzg_v1_as_dict(_h110zzg_v1_as_dict(result.get("optimized_cable")).get("selected")),
        _h110zzg_v1_as_dict(result.get("h110zt_section_contract")),
    ]
    for source in sources:
        value = _h110zzg_v1_first_number(source, [
            "ib_a", "design_current_a", "required_current_a", "required_current_with_margin_a",
            "current", "current_a", "calculated_current_a",
        ])
        if value is not None:
            return value
    return None


def _h110zzg_v1_option_status(option, iz, required_current, voltage_drop, max_drop, selected_section):
    raw = _h110zzg_v1_first_text(option, ["status", "compliance_status", "status_label"])
    text = (raw or "").upper()
    if "NON" in text or "FAIL" in text or "KO" in text:
        return "NON_COMPLIANT", False
    if "COMPLIANT" in text or text in {"OK", "PASS"}:
        return "COMPLIANT", True
    thermal_ok = True if iz is None or required_current is None else iz >= required_current
    drop_ok = True if voltage_drop is None or max_drop is None else voltage_drop <= max_drop
    if thermal_ok and drop_ok:
        return "COMPLIANT", True
    return "NON_COMPLIANT", False


def _h110zzg_v1_normalize_option(option, result, idx, selected_section, required_current, max_drop):
    if not isinstance(option, dict):
        return None
    section = _h110zzg_v1_first_number(option, [
        "section_mm2", "section_per_cable_mm2", "unit_section_mm2", "selected_section_mm2",
        "recommended_section_mm2", "equivalent_section_mm2", "section",
    ])
    iz = _h110zzg_v1_first_number(option, [
        "iz_total_a", "corrected_ampacity_total_a", "corrected_ampacity_a", "ampacity_a",
        "iz_a", "base_ampacity_a", "corrected_iz_a",
    ])
    voltage_drop = _h110zzg_v1_first_number(option, [
        "voltage_drop_percent", "du_percent", "voltage_drop_pct", "delta_u_percent",
    ])
    parallel = _h110zzg_v1_first_number(option, ["parallel_cables", "parallel_count", "parallel_cables_per_conductor", "parallel"])
    total_equiv = _h110zzg_v1_first_number(option, ["total_equivalent_section_mm2", "equivalent_section_per_conductor_mm2", "equivalent_section_mm2"])
    margin = _h110zzg_v1_first_number(option, ["thermal_margin_percent", "ampacity_margin_percent", "margin_percent"])
    status, compliant = _h110zzg_v1_option_status(option, iz, required_current, voltage_drop, max_drop, selected_section)
    selected = False
    if selected_section is not None and section is not None:
        selected = abs(float(section) - float(selected_section)) < 1e-9
    bar = None
    if iz is not None and required_current and required_current > 0:
        try:
            bar = max(0.0, min(100.0, float(iz) / float(required_current) * 100.0))
        except Exception:
            bar = None
    if bar is None and section is not None and selected_section and selected_section > 0:
        try:
            bar = max(0.0, min(100.0, float(section) / float(selected_section) * 100.0))
        except Exception:
            bar = None
    normalized = dict(option)
    if section is not None:
        normalized["section_mm2"] = section
        normalized.setdefault("section", section)
        normalized.setdefault("unit_section_mm2", section)
        normalized.setdefault("equivalent_section_mm2", section)
    if total_equiv is not None:
        normalized["total_equivalent_section_mm2"] = total_equiv
    if iz is not None:
        # Write every common alias used by previous UI variants.
        normalized["corrected_ampacity_a"] = iz
        normalized["corrected_ampacity_total_a"] = iz
        normalized["ampacity_a"] = iz
        normalized["iz_a"] = iz
        normalized["iz_total_a"] = iz
        normalized["corrected_iz_a"] = iz
    if voltage_drop is not None:
        normalized["voltage_drop_percent"] = voltage_drop
        normalized["du_percent"] = voltage_drop
        normalized["voltage_drop_pct"] = voltage_drop
    if margin is not None:
        normalized["thermal_margin_percent"] = margin
        normalized["ampacity_margin_percent"] = margin
        normalized["margin_percent"] = margin
    if parallel is not None:
        try:
            normalized["parallel_cables"] = int(parallel)
            normalized["parallel_count"] = int(parallel)
        except Exception:
            normalized["parallel_cables"] = parallel
            normalized["parallel_count"] = parallel
    normalized["status"] = status
    normalized["compliance_status"] = status
    normalized["is_compliant"] = bool(compliant)
    normalized["selected"] = bool(selected)
    normalized["is_selected"] = bool(selected)
    normalized["selection_state"] = "SELECTED" if selected else ("COMPLIANT" if compliant else "NON_COMPLIANT")
    normalized["visual_state"] = normalized["selection_state"]
    normalized["bar_fill_percent"] = bar if bar is not None else 0.0
    normalized["h110zzg_options_analytics_contract"] = True
    normalized["h110zzg_index"] = idx
    return normalized


def _h110zzg_v1_collect_source_options(result):
    candidates = []
    comparative = _h110zzg_v1_as_dict(result.get("comparative_analysis"))
    # Keep evaluated_options first; it is the complete cable-size sweep. Other lists remain as fallbacks.
    for key, value in [
        ("evaluated_options", result.get("evaluated_options")),
        ("field_ranked_alternatives", result.get("field_ranked_alternatives")),
        ("compliant_options", result.get("compliant_options")),
        ("comparative_analysis.top_options", comparative.get("top_options")),
        ("comparative_analysis.options", comparative.get("options")),
    ]:
        rows = _h110zzg_v1_as_list(value)
        if rows:
            candidates = rows
            break
    return candidates


def _h110zzg_v1_attach_options_analytics_contract(result):
    if not isinstance(result, dict):
        return result
    selected_section = _h110zzg_v1_selected_section(result)
    required_current = _h110zzg_v1_required_current(result)
    max_drop = _h110zzg_v1_first_number(result, ["max_voltage_drop_percent", "voltage_drop_limit_percent"])
    if max_drop is None:
        max_drop = _h110zzg_v1_first_number(_h110zzg_v1_as_dict(result.get("selected_cable")), ["max_voltage_drop_percent", "voltage_drop_limit_percent"])
    options = _h110zzg_v1_collect_source_options(result)
    normalized = []
    seen = set()
    for idx, item in enumerate(options):
        normalized_item = _h110zzg_v1_normalize_option(item, result, idx, selected_section, required_current, max_drop)
        if normalized_item is None:
            continue
        section = normalized_item.get("section_mm2")
        parallel = normalized_item.get("parallel_cables", 1)
        key = (section, parallel, normalized_item.get("voltage_drop_percent"), normalized_item.get("iz_total_a"))
        if key in seen:
            continue
        seen.add(key)
        normalized.append(normalized_item)
    if normalized:
        result["h110zzg_options_analytics"] = normalized
        result["options_analytics"] = normalized
        # Normalize visible lists used by existing UI while preserving the same decision.
        result["evaluated_options"] = normalized
        comparative = result.get("comparative_analysis")
        if not isinstance(comparative, dict):
            comparative = {}
            result["comparative_analysis"] = comparative
        comparative["top_options"] = normalized[: min(len(normalized), 20)]
        comparative["options"] = normalized
        comparative["h110zzg_options_analytics_contract"] = True
        comparative["display_policy"] = "AC and DC option analytics share the same visible fields and colors; values only differ by calculation."
    result["h110zzg_options_analytics_policy"] = {
        "enabled": True,
        "marker": "H1.10ZZG_V1_UNIFY_OPTIONS_ANALYTICS_AC_DC_CONTRACT",
        "decision_change": False,
        "selected_section_unchanged": True,
        "visible_contract": "Unified AC/DC option analytics fields for Iz, voltage drop, selected state and compliance coloring.",
        "normalized_options_count": len(normalized),
    }
    return result


def run_premium_cable_sizing(*args, **kwargs):
    result = _H110ZZG_V1_PREVIOUS_RUN_PREMIUM_CABLE_SIZING(*args, **kwargs)
    return _h110zzg_v1_attach_options_analytics_contract(result)
# --- H1.10ZZG V1 END ---

# H1.10ZZP_V1_PLATFORM_DU_LIMIT_NEUTRAL_POLICY START
# Platform enrichment for cable-sizing results only: voltage-drop limit traceability and neutral composition policy.
# This block intentionally does not generate PDF content and does not merge protection/short-circuit/selectivity modules.

import re as _h110zzp_re


def _h110zzp_v1_to_dict(value):
    if value is None:
        return {}
    if isinstance(value, dict):
        return value
    if hasattr(value, "model_dump"):
        try:
            return value.model_dump()
        except Exception:
            pass
    if hasattr(value, "dict"):
        try:
            return value.dict()
        except Exception:
            pass
    if hasattr(value, "__dict__"):
        try:
            return {k: v for k, v in vars(value).items() if not k.startswith("_")}
        except Exception:
            pass
    return {}


def _h110zzp_v1_num(value):
    try:
        if value is None or value == "":
            return None
        return float(value)
    except Exception:
        return None


def _h110zzp_v1_bool(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        return value.strip().lower() in {"true", "1", "yes", "oui", "y", "o", "present", "présent"}
    return None


def _h110zzp_v1_first(data, aliases):
    if not isinstance(data, dict):
        return None
    for key in aliases:
        if key in data and data.get(key) not in (None, ""):
            return data.get(key)
    return None


def _h110zzp_v1_first_nested(records, aliases):
    for rec in records:
        rec = _h110zzp_v1_to_dict(rec)
        value = _h110zzp_v1_first(rec, aliases)
        if value not in (None, ""):
            return value
    return None


def _h110zzp_v1_voltage_drop_limit(request_data, result_data):
    aliases = [
        "voltage_drop_limit_percent", "max_voltage_drop_percent", "allowed_voltage_drop_percent",
        "voltage_drop_limit", "max_voltage_drop", "du_limit_percent", "max_du_percent",
        "permissible_voltage_drop_percent", "voltageDropLimitPercent", "maxVoltageDropPercent",
    ]
    candidates = [request_data, result_data]
    for key in ("input_payload", "request", "payload", "formData", "form_data"):
        candidates.append(_h110zzp_v1_to_dict(result_data.get(key)) if isinstance(result_data, dict) else {})
    value = _h110zzp_v1_first_nested(candidates, aliases)
    number = _h110zzp_v1_num(value)
    if number is None or number <= 0:
        return None
    return round(number, 6)


def _h110zzp_v1_composition_text(result_data):
    records = []
    if isinstance(result_data, dict):
        records.extend([
            result_data,
            _h110zzp_v1_to_dict(result_data.get("h110zt_section_contract")),
            _h110zzp_v1_to_dict(result_data.get("section_contract")),
            _h110zzp_v1_to_dict(result_data.get("canonical_section_contract")),
            _h110zzp_v1_to_dict(result_data.get("selected_cable")),
            _h110zzp_v1_to_dict(result_data.get("optimized_cable")),
            _h110zzp_v1_to_dict(_h110zzp_v1_to_dict(result_data.get("optimized_cable")).get("selected")),
        ])
    aliases = ["composition_display", "cable_composition_display", "composition", "solution_display", "selected_composition"]
    value = _h110zzp_v1_first_nested(records, aliases)
    return str(value or "").strip()


def _h110zzp_v1_neutral_present(request_data, result_data):
    aliases = ["neutral_present", "has_neutral", "neutral", "with_neutral", "neutre_present", "neutralPresent"]
    records = [request_data]
    if isinstance(result_data, dict):
        records.extend([result_data, _h110zzp_v1_to_dict(result_data.get("input_payload")), _h110zzp_v1_to_dict(result_data.get("request")), _h110zzp_v1_to_dict(result_data.get("payload"))])
    raw = _h110zzp_v1_first_nested(records, aliases)
    return _h110zzp_v1_bool(raw)


def _h110zzp_v1_neutral_policy(request_data, result_data):
    neutral_present = _h110zzp_v1_neutral_present(request_data, result_data)
    composition = _h110zzp_v1_composition_text(result_data)
    composition_lower = composition.lower()
    neutral_visible = bool(_h110zzp_re.search(r"(\bN\b|3\s*P\s*\+\s*N|3P\+N|4\s*P|4P|neutral|neutre)", composition, _h110zzp_re.I))
    if neutral_present is True and neutral_visible:
        status = "NEUTRAL_INCLUDED_IN_COMPOSITION"
        severity = "INFO"
        label_fr = "Neutre présent — conducteur N visible dans la composition."
        label_en = "Neutral present — N conductor visible in the composition."
    elif neutral_present is True:
        status = "NEUTRAL_DECLARED_COMPOSITION_TO_CONFIRM"
        severity = "REVIEW_REQUIRED"
        label_fr = "Neutre présent — composition câble à confirmer pour le conducteur N."
        label_en = "Neutral present — cable composition to confirm for the N conductor."
    elif neutral_present is False:
        status = "NEUTRAL_NOT_REQUIRED_BY_INPUT"
        severity = "INFO"
        label_fr = "Neutre non requis selon les données d'entrée."
        label_en = "Neutral not required according to input data."
    else:
        status = "NEUTRAL_POLICY_NOT_SPECIFIED"
        severity = "REVIEW_REQUIRED"
        label_fr = "Traitement du neutre non spécifié — à confirmer si nécessaire."
        label_en = "Neutral treatment not specified — confirm if required."
    return {
        "status": status,
        "severity": severity,
        "neutral_present": neutral_present,
        "composition_contains_neutral": neutral_visible,
        "composition_checked": composition,
        "label_fr": label_fr,
        "label_en": label_en,
        "display_label": label_fr,
    }


def _h110zzp_v1_update_dict(target, request_data):
    if not isinstance(target, dict):
        return target
    limit = _h110zzp_v1_voltage_drop_limit(request_data, target)
    if limit is not None:
        target.setdefault("voltage_drop_limit_percent", limit)
        target.setdefault("max_voltage_drop_percent", limit)
        target.setdefault("voltage_drop_limit_status", "PRESENT")
    else:
        target.setdefault("voltage_drop_limit_status", "MISSING_TO_CONFIRM")
    neutral_policy = _h110zzp_v1_neutral_policy(request_data, target)
    target["neutral_composition_policy"] = neutral_policy
    target["neutral_policy_status"] = neutral_policy.get("status")
    target["neutral_policy_label"] = neutral_policy.get("label_fr")
    target["neutral_policy_label_en"] = neutral_policy.get("label_en")
    for key in ("h110zt_section_contract", "section_contract", "canonical_section_contract", "selected_cable"):
        child = target.get(key)
        if isinstance(child, dict):
            if limit is not None:
                child.setdefault("voltage_drop_limit_percent", limit)
                child.setdefault("max_voltage_drop_percent", limit)
            child.setdefault("neutral_composition_policy", neutral_policy)
            child.setdefault("neutral_policy_status", neutral_policy.get("status"))
            child.setdefault("neutral_policy_label", neutral_policy.get("label_fr"))
    opt = target.get("optimized_cable")
    if isinstance(opt, dict):
        if limit is not None:
            opt.setdefault("voltage_drop_limit_percent", limit)
        opt.setdefault("neutral_composition_policy", neutral_policy)
        selected = opt.get("selected")
        if isinstance(selected, dict):
            if limit is not None:
                selected.setdefault("voltage_drop_limit_percent", limit)
            selected.setdefault("neutral_composition_policy", neutral_policy)
    target.setdefault("h110zzp_platform_policy", "DU_LIMIT_TRACEABLE_AND_NEUTRAL_COMPOSITION_POLICY")
    return target


def _h110zzp_v1_enrich_result(result, request_candidate=None, kwargs_candidate=None):
    request_data = _h110zzp_v1_to_dict(request_candidate)
    if not request_data and isinstance(kwargs_candidate, dict):
        request_data = _h110zzp_v1_to_dict(kwargs_candidate.get("request") or kwargs_candidate.get("payload") or kwargs_candidate)
    if isinstance(result, dict):
        return _h110zzp_v1_update_dict(result, request_data)
    try:
        data = _h110zzp_v1_to_dict(result)
        if data:
            enriched = _h110zzp_v1_update_dict(data, request_data)
            if hasattr(result, "model_copy"):
                try:
                    return result.model_copy(update=enriched)
                except Exception:
                    pass
            for key, value in enriched.items():
                try:
                    setattr(result, key, value)
                except Exception:
                    pass
    except Exception:
        pass
    return result


def _h110zzp_v1_wrap_function(function_name):
    original = globals().get(function_name)
    if original is None or not callable(original):
        return False
    if getattr(original, "_h110zzp_v1_wrapped", False):
        return True
    def wrapper(*args, **kwargs):
        result = original(*args, **kwargs)
        request_candidate = args[0] if args else None
        return _h110zzp_v1_enrich_result(result, request_candidate, kwargs)
    wrapper.__name__ = getattr(original, "__name__", function_name)
    wrapper.__doc__ = getattr(original, "__doc__", None)
    wrapper._h110zzp_v1_wrapped = True
    globals()[f"_h110zzp_v1_original_{function_name}"] = original
    globals()[function_name] = wrapper
    return True


_h110zzp_v1_wrapped_any = False
for _h110zzp_v1_name in (
    "run_premium_cable_sizing",
    "run_premium_cable_sizing_analysis",
    "premium_cable_sizing_analysis",
    "calculate_premium_cable_sizing",
    "calculate_cable_sizing_premium",
):
    _h110zzp_v1_wrapped_any = _h110zzp_v1_wrap_function(_h110zzp_v1_name) or _h110zzp_v1_wrapped_any
# H1.10ZZP_V1_PLATFORM_DU_LIMIT_NEUTRAL_POLICY END

# BEGIN CABLE_ONLY_HARDENING_CORE_V1
_CABLE_ONLY_CORE_PREVIOUS_RUN_PREMIUM_CABLE_SIZING = run_premium_cable_sizing


def _cable_only_core_float(value, default=None):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default

    if number != number or number in (
        float("inf"),
        float("-inf"),
    ):
        return default

    return number


def _cable_only_core_normalize_spectrum(value):
    if not isinstance(
        value,
        (list, tuple),
    ):
        return []

    points = {}

    for raw in value:

        if hasattr(
            raw,
            "model_dump",
        ):
            raw = raw.model_dump()

        if not isinstance(
            raw,
            dict,
        ):
            continue

        order_raw = _cable_only_core_float(
            raw.get("order")
        )

        amplitude = _cable_only_core_float(
            raw.get("amplitude_percent")
        )

        if (
            order_raw is None
            or amplitude is None
        ):
            continue

        order = int(
            order_raw
        )

        if (
            order_raw != order
            or not 2 <= order <= 50
        ):
            continue

        if amplitude < 0:
            continue

        previous = points.get(
            order
        )

        if (
            previous is None
            or amplitude > previous
        ):
            points[order] = amplitude

    return [
        {
            "order": order,
            "amplitude_percent": points[order],
        }
        for order in sorted(points)
    ]


def _cable_only_core_find_dominant(
    spectrum,
):
    candidates = [
        point
        for point in spectrum
        if _cable_only_core_float(
            point.get(
                "amplitude_percent"
            ),
            0.0,
        ) > 0
    ]

    if not candidates:
        return None

    return sorted(
        candidates,
        key=lambda point: (
            -float(
                point[
                    "amplitude_percent"
                ]
            ),
            int(
                point["order"]
            ),
        ),
    )[0]


_CABLE_ONLY_CORE_FORBIDDEN_FRAGMENTS = (
    "selected_protection",
    "breaking_capacity",
    "selectivity",
    "trip_unit",
    "circuit_breaker",
    "breaker",
    "fuse",
    "arc_flash",
    "residual_current",
    "upstream_protection",
    "protection_engineering",
    "protection_handoff",
    "protection_selection",
    "protection_candidates",
    "protection_alternatives",
)


def _cable_only_core_forbidden_key(
    key,
):
    lowered = str(
        key
    ).strip().lower()

    if lowered in {
        "protection_required",
        "include_protection_validation",
    }:
        return False

    if any(
        fragment in lowered
        for fragment
        in _CABLE_ONLY_CORE_FORBIDDEN_FRAGMENTS
    ):
        return True

    if lowered.startswith(
        "protection_"
    ):
        return True

    if lowered.endswith(
        "_protection"
    ):
        return True

    return False


def _cable_only_core_scrub(
    value,
):
    if isinstance(
        value,
        dict,
    ):
        return {
            key: _cable_only_core_scrub(
                child
            )
            for key, child in value.items()
            if not _cable_only_core_forbidden_key(
                key
            )
        }

    if isinstance(
        value,
        list,
    ):
        return [
            _cable_only_core_scrub(
                child
            )
            for child in value
        ]

    if isinstance(
        value,
        tuple,
    ):
        return tuple(
            _cable_only_core_scrub(
                child
            )
            for child in value
        )

    return value


def _cable_only_core_existing_order(
    result,
):
    if not isinstance(
        result,
        dict,
    ):
        return None

    containers = [
        result,
        result.get("selected_cable"),
        result.get("input_parameters"),
        result.get("input_summary"),
    ]

    for container in containers:

        if not isinstance(
            container,
            dict,
        ):
            continue

        value = _cable_only_core_float(
            container.get(
                "dominant_harmonic_order"
            )
        )

        if value is None:
            continue

        order = int(value)

        if (
            value == order
            and 2 <= order <= 50
        ):
            return order

    return None


def run_premium_cable_sizing(
    *args,
    study_scope="cable_only",
    protection_required=False,
    harmonic_spectrum_percent=None,
    thdv_percent=None,
    dominant_harmonic_order=None,
    **kwargs,
):
    scope = str(
        study_scope
        or "cable_only"
    ).strip().lower()

    if scope not in {
        "cable_only",
        "cable_with_protection",
    }:
        scope = "cable_only"

    include_protection = bool(
        protection_required
        or scope == "cable_with_protection"
    )

    mode = str(
        kwargs.get(
            "harmonic_data_mode"
        )
        or ""
    ).strip().lower()

    if mode == "estimated":
        mode = "engine_estimate"
        kwargs[
            "harmonic_data_mode"
        ] = mode

    spectrum = []

    if mode == "measured":

        spectrum = (
            _cable_only_core_normalize_spectrum(
                harmonic_spectrum_percent
            )
        )

        dominant = (
            _cable_only_core_find_dominant(
                spectrum
            )
        )

        if thdv_percent is not None:
            kwargs[
                "thdv_percent"
            ] = thdv_percent

        if dominant is not None:
            kwargs[
                "dominant_harmonic_order"
            ] = int(
                dominant["order"]
            )

        elif dominant_harmonic_order is not None:
            kwargs[
                "dominant_harmonic_order"
            ] = dominant_harmonic_order

    else:
        kwargs.pop(
            "thdv_percent",
            None,
        )

        kwargs.pop(
            "dominant_harmonic_order",
            None,
        )

    result = (
        _CABLE_ONLY_CORE_PREVIOUS_RUN_PREMIUM_CABLE_SIZING(
            *args,
            study_scope=scope,
            protection_required=include_protection,
            **kwargs,
        )
    )

    if not isinstance(
        result,
        dict,
    ):
        return result

    dominant = (
        _cable_only_core_find_dominant(
            spectrum
        )
        if mode == "measured"
        else None
    )

    fundamental_frequency = (
        _cable_only_core_float(
            kwargs.get(
                "frequency_hz"
            )
            or kwargs.get(
                "frequency"
            )
        )
    )

    if dominant is not None:

        dominant_order = int(
            dominant["order"]
        )

        dominant_percent = float(
            dominant[
                "amplitude_percent"
            ]
        )

        dominant_frequency = (
            dominant_order
            * fundamental_frequency
            if (
                fundamental_frequency is not None
                and fundamental_frequency > 0
            )
            else None
        )

        source = (
            "measured_spectrum"
        )

    elif mode == "engine_estimate":

        dominant_order = (
            _cable_only_core_existing_order(
                result
            )
        )

        dominant_percent = None

        dominant_frequency = (
            dominant_order
            * fundamental_frequency
            if (
                dominant_order is not None
                and fundamental_frequency is not None
                and fundamental_frequency > 0
            )
            else None
        )

        source = (
            "engineering_estimate"
        )

    else:

        dominant_order = None
        dominant_percent = None
        dominant_frequency = None
        source = "not_available"

    harmonic_analysis = {
        "mode":
            mode or "unavailable",

        "source":
            source,

        "spectrum":
            spectrum,

        "dominant_harmonic_order":
            dominant_order,

        "dominant_harmonic_percent":
            dominant_percent,

        "dominant_harmonic_frequency_hz":
            dominant_frequency,
    }

    result[
        "harmonic_analysis"
    ] = harmonic_analysis

    if mode == "measured":

        result[
            "harmonic_spectrum_percent"
        ] = spectrum

        result[
            "dominant_harmonic_order"
        ] = dominant_order

        result[
            "dominant_harmonic_percent"
        ] = dominant_percent

        result[
            "dominant_harmonic_frequency_hz"
        ] = dominant_frequency

        if thdv_percent is not None:
            result[
                "thdv_percent"
            ] = _cable_only_core_float(
                thdv_percent
            )

    for container_key in (
        "input_parameters",
        "input_summary",
    ):

        container = result.get(
            container_key
        )

        if not isinstance(
            container,
            dict,
        ):
            continue

        container[
            "harmonic_data_mode"
        ] = (
            mode
            or "unavailable"
        )

        if mode == "measured":

            container[
                "harmonic_spectrum_percent"
            ] = spectrum

            container[
                "dominant_harmonic_order"
            ] = dominant_order

            if thdv_percent is not None:
                container[
                    "thdv_percent"
                ] = _cable_only_core_float(
                    thdv_percent
                )

    if scope == "cable_only":
        result = (
            _cable_only_core_scrub(
                result
            )
        )

    result[
        "study_scope"
    ] = scope

    result[
        "protection_required"
    ] = include_protection

    result[
        "include_protection_validation"
    ] = include_protection

    return result
# END CABLE_ONLY_HARDENING_CORE_V1
