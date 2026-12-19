from __future__ import annotations

from math import sqrt
from typing import Any

from .catalog import PROTECTION_CURVE_CATALOG


ENGINE_VERSION = "PROTECTION_ENGINEERING_AUTOMATIC_V2"


APPLICATION_RULES = {
    "GENERAL_DISTRIBUTION": {
        "label": "Distribution générale",
        "tokens": (),
        "architectures": ["DISJONCTEUR_MCB_MCCB_ACB", "FUSIBLE_GG_EN_ALTERNATIVE"],
        "special_reviews": [],
    },
    "MOTOR": {
        "label": "Départ moteur",
        "tokens": ("motor", "moteur", "pump", "pompe", "fan", "ventil", "compress", "fire_pump"),
        "architectures": ["MPSD_OU_DISJONCTEUR_MOTEUR", "SCPD_PLUS_CONTACTEUR_PLUS_RELAIS_THERMIQUE"],
        "special_reviews": ["MOTOR_COORDINATION", "STARTING_CURRENT", "PHASE_LOSS_AND_UNBALANCE"],
    },
    "TRANSFORMER": {
        "label": "Transformateur",
        "tokens": ("transform", "trafo"),
        "architectures": ["DISJONCTEUR_LIMITEUR", "FUSIBLE_GG_OU_SPECIFIQUE_CONSTRUCTEUR"],
        "special_reviews": ["MAGNETIZING_INRUSH", "ENERGIZATION_DUTY", "SECONDARY_FAULT_CONTRIBUTION"],
    },
    "UPS_INVERTER_VFD": {
        "label": "Onduleur, convertisseur ou variateur",
        "tokens": ("ups", "onduleur", "inverter", "convert", "vfd", "variateur", "rectifier", "redresseur"),
        "architectures": ["DISJONCTEUR_COMPATIBLE_CONVERTISSEUR", "FUSIBLE_AR_GR_SI_EXIGE"],
        "special_reviews": ["LIMITED_FAULT_CURRENT", "SEMICONDUCTOR_I2T", "RCD_WAVEFORM", "EMC_LEAKAGE"],
    },
    "PV": {
        "label": "Génération photovoltaïque",
        "tokens": ("solar", "solaire", "pv", "photovolta"),
        "architectures": ["DISJONCTEUR_DC_PV", "FUSIBLE_GPV"],
        "special_reviews": ["BIDIRECTIONAL_CURRENT", "REVERSE_CURRENT", "PV_EARTH_FAULT", "DC_ARC"],
    },
    "BATTERY_STORAGE": {
        "label": "Batterie ou stockage d'énergie",
        "tokens": ("battery", "batterie", "bess", "storage", "stockage", "dc_bus"),
        "architectures": ["DISJONCTEUR_DC", "FUSIBLE_AR_GR", "CONTACTEUR_DC_COORDONNE"],
        "special_reviews": ["DC_TIME_CONSTANT", "BIDIRECTIONAL_CURRENT", "BATTERY_PROSPECTIVE_CURRENT", "DC_ARC"],
    },
    "EV_CHARGER": {
        "label": "Infrastructure de recharge de véhicule électrique",
        "tokens": ("ev", "vehicle", "vehicule", "charger", "chargeur_ve", "borne"),
        "architectures": ["DISJONCTEUR_OU_RCBO_DEDIE", "PROTECTION_DC_INTERNE_COORDONNEE"],
        "special_reviews": ["RCD_WAVEFORM", "DC_RESIDUAL_CURRENT", "LOAD_MANAGEMENT"],
    },
    "CAPACITOR_BANK": {
        "label": "Batterie de condensateurs",
        "tokens": ("capacitor", "condensateur", "power_factor_correction", "compensation"),
        "architectures": ["DISJONCTEUR_OU_FUSIBLE_POUR_CONDENSATEURS"],
        "special_reviews": ["CAPACITOR_INRUSH", "HARMONIC_RESONANCE", "RMS_OVERCURRENT"],
    },
    "WELDING": {
        "label": "Soudage",
        "tokens": ("welder", "welding", "soud"),
        "architectures": ["DISJONCTEUR_COURBE_FORTE_OU_MCCB_REGLABLE"],
        "special_reviews": ["CYCLIC_DUTY", "HIGH_INRUSH", "VOLTAGE_DIP"],
    },
    "SEMICONDUCTOR": {
        "label": "Équipement à semi-conducteurs sensible",
        "tokens": ("semiconductor", "semi_conducteur", "thyristor", "igbt", "plc", "automate", "electronic", "electronique"),
        "architectures": ["FUSIBLE_AR_GR", "DISJONCTEUR_AVEC_DONNEES_I2T"],
        "special_reviews": ["SEMICONDUCTOR_I2T", "PEAK_CURRENT", "RCD_WAVEFORM"],
    },
    "LIGHTING": {
        "label": "Éclairage",
        "tokens": ("lighting", "eclairage", "led", "luminaire"),
        "architectures": ["DISJONCTEUR_MCB"],
        "special_reviews": ["DRIVER_INRUSH", "LEAKAGE_CURRENT", "NEUTRAL_HARMONICS"],
    },
    "SOCKET_OUTLET": {
        "label": "Prises de courant",
        "tokens": ("socket", "prise", "outlet"),
        "architectures": ["RCBO_OU_MCB_PLUS_RCD"],
        "special_reviews": ["ADDITIONAL_RESIDUAL_PROTECTION", "USER_ACCESSIBLE_CIRCUIT"],
    },
    "HEATING": {
        "label": "Chauffage résistif",
        "tokens": ("heater", "heating", "chauff", "resistive", "resistif"),
        "architectures": ["DISJONCTEUR_MCB_MCCB", "FUSIBLE_GG"],
        "special_reviews": ["CONTINUOUS_DUTY"],
    },
}


def _normalized(value: Any) -> str:
    return str(value or "").strip().lower().replace("-", "_").replace(" ", "_")


def _positive(value: Any) -> float | None:
    if value is None or value == "":
        return None
    number = float(value)
    return number if number > 0 else None


def _integer_positive(value: Any) -> int | None:
    number = _positive(value)
    return None if number is None else int(number)


def _load_has(load_type: Any, *tokens: str) -> bool:
    value = _normalized(load_type)
    words = {item for item in value.split("_") if item}
    return any(
        (token in words or value == token) if len(token) <= 3 else token in value
        for token in tokens
    )


def _family_for_rating(profile: dict, rated_current_a: float) -> str | None:
    for family in profile["families"]:
        if rated_current_a <= float(family["max_rating_a"]):
            return str(family["name"])
    return None


def _classify_application(load_type: Any) -> dict:
    normalized = _normalized(load_type)
    for code, rule in APPLICATION_RULES.items():
        tokens = rule["tokens"]
        if tokens and _load_has(normalized, *tokens):
            return {
                "code": code,
                "label": rule["label"],
                "architectures": list(rule["architectures"]),
                "special_reviews": list(rule["special_reviews"]),
                "source_value": str(load_type or "standard"),
            }
    rule = APPLICATION_RULES["GENERAL_DISTRIBUTION"]
    return {
        "code": "GENERAL_DISTRIBUTION",
        "label": rule["label"],
        "architectures": list(rule["architectures"]),
        "special_reviews": list(rule["special_reviews"]),
        "source_value": str(load_type or "standard"),
    }


def analyze_reference_curve(
    *,
    profile_key: str,
    curve_key: str,
    rated_current_a: float,
    fault_current_min_ka: float,
    design_fault_duration_s: float,
    current_type: str,
) -> dict:
    profile = PROTECTION_CURVE_CATALOG.get(str(profile_key or ""))
    if profile is None:
        raise ValueError("UNKNOWN_PROTECTION_CURVE_PROFILE")

    expected_current = str(current_type or "").strip().upper()
    if profile["current_type"] != expected_current:
        raise ValueError("PROTECTION_CURVE_CURRENT_TYPE_MISMATCH")

    curve = profile["curves"].get(str(curve_key or "").strip().upper())
    if curve is None:
        raise ValueError("UNKNOWN_PROTECTION_CURVE")

    rated = float(rated_current_a)
    fault_a = float(fault_current_min_ka) * 1000.0
    duration = float(design_fault_duration_s)
    if rated <= 0 or fault_a <= 0 or duration <= 0:
        raise ValueError("INVALID_PROTECTION_CURVE_INPUT")

    ratio = fault_a / rated
    possible = ratio >= float(curve["min"])
    guaranteed = ratio >= float(curve["max"])
    above_20_in = ratio > 20.0

    if guaranteed:
        status = "MAGNETIC_TRIP_GUARANTEED"
    elif possible:
        status = "MAGNETIC_TOLERANCE_ZONE"
    else:
        status = "MAGNETIC_TRIP_NOT_GUARANTEED"

    if above_20_in:
        duration_assessment = "USE_I2T_AND_CURRENT_LIMITING_DATA"
    elif guaranteed and duration >= float(profile["instantaneous_reference_max_s"]):
        duration_assessment = "DESIGN_DURATION_CONSERVATIVE_VS_MAGNETIC_REFERENCE"
    elif guaranteed:
        duration_assessment = "MANUFACTURER_CONFIRMATION_REQUIRED"
    else:
        duration_assessment = "FULL_TIME_CURRENT_CURVE_CHECK_REQUIRED"

    return {
        "profile": profile_key,
        "standard": profile["standard"],
        "current_type": profile["current_type"],
        "curve": str(curve_key).upper(),
        "multiple_min": curve["min"],
        "multiple_max": curve["max"],
        "thermal_overload_protection": profile["thermal_overload_protection"],
        "rated_current_a": round(rated, 3),
        "fault_current_a": round(fault_a, 3),
        "fault_current_min_ka": round(float(fault_current_min_ka), 3),
        "fault_current_multiple_in": round(ratio, 3),
        "magnetic_threshold_min_a": round(float(curve["min"]) * rated, 3),
        "magnetic_threshold_max_a": round(float(curve["max"]) * rated, 3),
        "magnetic_possible": possible,
        "magnetic_guaranteed": guaranteed,
        "above_20_in": above_20_in,
        "status": status,
        "duration_assessment": duration_assessment,
        "instantaneous_reference_max_s": profile["instantaneous_reference_max_s"],
        "design_fault_duration_s": duration,
        "manufacturer_data_required_for_final_validation": True,
    }


def _select_fixed_curve(
    *,
    current_type: str,
    application: dict,
    rated_current_a: float,
    inrush_current_multiplier: float | None,
    inrush_duration_ms: float | None,
    external_overload_protection: bool | None,
) -> dict:
    current = str(current_type or "").upper()
    missing_data: list[str] = []

    if inrush_current_multiplier is None:
        missing_data.append("inrush_current_multiplier")
    if inrush_duration_ms is None:
        missing_data.append("inrush_duration_ms")
    if missing_data:
        return {
            "status": "INSUFFICIENT_DATA",
            "missing_data": missing_data,
            "reasons": ["La courbe fixe ne peut pas être déterminée sans le courant d'appel et sa durée."],
        }

    code = application["code"]
    motor = code == "MOTOR"
    electronic = code in {"SEMICONDUCTOR", "UPS_INVERTER_VFD", "EV_CHARGER"}
    high_inrush = code in {"TRANSFORMER", "WELDING", "CAPACITOR_BANK"}

    if current == "DC":
        profile_key = "iec60947_dc"
        order = ["Z", "B", "C", "K", "D"] if electronic else ["B", "C", "K", "D"]
    elif motor and external_overload_protection is True:
        profile_key = "iec60947_ma"
        order = ["MA"]
    elif motor or electronic or high_inrush:
        profile_key = "iec60947_ac"
        if electronic:
            order = ["Z", "B", "C", "K", "D"]
        elif motor:
            order = ["K", "D", "C"]
        else:
            order = ["D", "K", "C"]
    else:
        profile_key = "iec60898_ac"
        order = ["B", "C", "D"]

    profile = PROTECTION_CURVE_CATALOG[profile_key]
    selected_curve = None
    for key in order:
        curve = profile["curves"][key]
        if float(inrush_current_multiplier) < float(curve["min"]):
            selected_curve = key
            break

    if selected_curve is None:
        return {
            "status": "MANUFACTURER_DATA_REQUIRED",
            "profile_key": profile_key,
            "standard": profile["standard"],
            "missing_data": ["manufacturer_time_current_curve"],
            "reasons": ["Le courant d'appel atteint la borne basse de toutes les courbes de référence disponibles."],
        }

    family = _family_for_rating(profile, rated_current_a)
    if family is None:
        return {
            "status": "MANUFACTURER_DATA_REQUIRED",
            "profile_key": profile_key,
            "standard": profile["standard"],
            "curve": selected_curve,
            "missing_data": ["manufacturer_product_reference"],
            "reasons": ["Le calibre dépasse les familles à courbe fixe couvertes par le catalogue de référence."],
        }

    selected = profile["curves"][selected_curve]
    reasons = [
        f"Courbe {selected_curve} présélectionnée automatiquement : Ipeak/In={float(inrush_current_multiplier):g} "
        f"reste sous la borne basse {float(selected['min']):g} In."
    ]

    status = "REFERENCE_SELECTION_READY"
    if float(inrush_duration_ms) > 10.0:
        status = "MANUFACTURER_DATA_REQUIRED"
        reasons.append(
            "La durée du courant d'appel dépasse 10 ms : la courbe temps-courant exacte du produit doit confirmer l'absence de déclenchement intempestif."
        )

    if selected_curve == "MA":
        reasons.append("La courbe MA est retenue uniquement parce qu'une protection thermique externe a été confirmée.")

    image = profile["images"].get(selected_curve, profile["images"]["default"])

    return {
        "status": status,
        "profile_key": profile_key,
        "standard": profile["standard"],
        "reference_temperature_c": profile["reference_temperature_c"],
        "product_family_reference": family,
        "exact_product_reference_required": True,
        "curve": selected_curve,
        "curve_image": image,
        "curve_application": selected["application"],
        "curve_limits": {"min": selected["min"], "max": selected["max"]},
        "thermal_overload_protection": profile["thermal_overload_protection"],
        "i2_multiple": profile["i2_multiple"],
        "missing_data": [],
        "reasons": reasons,
    }


def _adjustable_trip_constraints(
    *,
    protection_type: str,
    rated_current_a: float,
    design_current_a: float,
    corrected_ampacity_a: float,
    fault_current_min_ka: float | None,
    inrush_current_multiplier: float | None,
) -> dict:
    ir_min = design_current_a
    ir_max = min(rated_current_a, corrected_ampacity_a)
    inrush_peak_a = None if inrush_current_multiplier is None else design_current_a * inrush_current_multiplier
    return {
        "status": "PRELIMINARY_CONSTRAINTS_ONLY",
        "protection_type": protection_type,
        "long_time_pickup_ir_min_a": round(ir_min, 3),
        "long_time_pickup_ir_max_a": round(ir_max, 3),
        "short_time_pickup_min_a": None if inrush_peak_a is None else round(inrush_peak_a * 1.20, 3),
        "instantaneous_pickup_max_a_for_fault_proof": None if fault_current_min_ka is None else round(fault_current_min_ka * 1000.0, 3),
        "long_time_delay": "TO_COORDINATE_WITH_CABLE_THERMAL_LIMIT",
        "short_time_delay": "TO_COORDINATE_WITH_UPSTREAM_AND_DOWNSTREAM_DEVICES",
        "ground_fault_setting": "TO_COORDINATE_WITH_EARTHING_SYSTEM",
        "final_settings_require_exact_trip_unit": True,
    }


def _earth_fault_assessment(
    *,
    earthing_system: str,
    current_type: str,
    voltage_v: float,
    system_type: str,
    curve_analysis: dict | None,
    earth_electrode_resistance_ohm: float | None,
) -> dict:
    earthing = _normalized(earthing_system).replace("_", "-").upper()
    current = str(current_type or "").upper()
    if current == "DC":
        return {
            "status": "DC_GROUND_FAULT_STUDY_REQUIRED",
            "strategy": "Selon schéma de liaison à la terre DC, surveillance d'isolement et dispositif de coupure dédié.",
            "missing_data": ["dc_grounding", "manufacturer_dc_ground_fault_method"],
        }

    if earthing in {"", "NOT-SPECIFIED", "NOT_SPECIFIED", "NONE"}:
        return {
            "status": "INSUFFICIENT_DATA",
            "strategy": None,
            "missing_data": ["earthing_system"],
        }

    u0 = float(voltage_v) / sqrt(3.0) if _normalized(system_type) in {"three_phase", "3ph", "three"} else float(voltage_v)

    if earthing.startswith("TN-C"):
        return {
            "status": "ENGINEERING_REVIEW_REQUIRED",
            "strategy": "Déclenchement par surintensité sur la partie TN-C. Un DDR ne doit pas être appliqué sur une portion comportant un PEN non séparé.",
            "u0_v": round(u0, 2),
            "overcurrent_fault_proof": bool(curve_analysis and curve_analysis.get("magnetic_guaranteed")),
            "missing_data": [] if curve_analysis else ["fault_current_min_ka", "exact_time_current_curve"],
        }

    if earthing.startswith("TN"):
        proof = bool(curve_analysis and curve_analysis.get("magnetic_guaranteed"))
        return {
            "status": "REFERENCE_FAULT_PROOF_AVAILABLE" if proof else "ENGINEERING_REVIEW_REQUIRED",
            "strategy": "Coupure automatique par dispositif de surintensité; DDR additionnel selon l'usage du circuit.",
            "u0_v": round(u0, 2),
            "overcurrent_fault_proof": proof,
            "missing_data": [] if proof else ["fault_current_min_ka", "exact_time_current_curve"],
        }

    if earthing.startswith("TT"):
        ra = _positive(earth_electrode_resistance_ohm)
        max_idn_ma = None if ra is None else round((50.0 / ra) * 1000.0, 1)
        return {
            "status": "RCD_REQUIRED_OR_EQUIVALENT_FAULT_PROTECTION",
            "strategy": "Protection différentielle coordonnée avec la résistance de terre et les temps de coupure du projet.",
            "u0_v": round(u0, 2),
            "earth_electrode_resistance_ohm": ra,
            "max_residual_operating_current_ma_at_50v": max_idn_ma,
            "missing_data": [] if ra is not None else ["earth_electrode_resistance_ohm"],
        }

    if earthing.startswith("IT"):
        return {
            "status": "INSULATION_MONITORING_AND_SECOND_FAULT_STUDY_REQUIRED",
            "strategy": "Contrôleur permanent d'isolement au premier défaut et étude de coupure au second défaut.",
            "u0_v": round(u0, 2),
            "missing_data": ["imd_characteristics", "second_fault_loop_data"],
        }

    return {
        "status": "ENGINEERING_REVIEW_REQUIRED",
        "strategy": "Schéma de liaison à la terre non reconnu automatiquement.",
        "missing_data": ["validated_earthing_system"],
    }


def _residual_current_assessment(*, application: dict, current_type: str) -> dict:
    code = application["code"]
    if str(current_type or "").upper() == "DC":
        return {
            "status": "DEDICATED_DC_EARTH_FAULT_PROTECTION_REQUIRED",
            "recommended_waveform_class": None,
            "exact_rating_selected": False,
        }
    if code in {"UPS_INVERTER_VFD", "PV", "BATTERY_STORAGE", "EV_CHARGER"}:
        waveform = "TYPE_B_OR_MANUFACTURER_SPECIFIED"
    elif code in {"SEMICONDUCTOR", "LIGHTING"}:
        waveform = "TYPE_A_OR_TYPE_F_ACCORDING_TO_EQUIPMENT"
    else:
        waveform = "TYPE_A_AS_BASELINE_SUBJECT_TO_LOCAL_RULES"
    return {
        "status": "APPLICATION_GUIDANCE_ONLY",
        "recommended_waveform_class": waveform,
        "exact_rating_selected": False,
        "reason": "Le type et IΔn exacts dépendent de l'usage, des courants de fuite, du schéma de terre et des règles locales.",
    }


def _neutral_harmonic_assessment(
    *,
    current_type: str,
    system_type: str,
    thdi_percent: float,
    neutral_present: bool | None,
    neutral_oversizing_percent: float,
) -> dict:
    if str(current_type or "").upper() != "AC" or _normalized(system_type) not in {"three_phase", "3ph", "three"}:
        return {"status": "NOT_APPLICABLE", "neutral_review_required": False}
    thdi = max(0.0, float(thdi_percent or 0.0))
    oversizing = max(0.0, float(neutral_oversizing_percent or 0.0))
    if neutral_present is False:
        return {"status": "NO_NEUTRAL_DECLARED", "neutral_review_required": False, "thdi_percent": thdi}
    if neutral_present is None:
        return {
            "status": "INSUFFICIENT_DATA",
            "neutral_review_required": thdi >= 15.0,
            "thdi_percent": thdi,
            "missing_data": ["neutral_present"],
        }
    if thdi >= 33.0:
        status = "HIGH_TRIPLEN_HARMONIC_REVIEW_REQUIRED"
        review = True
    elif thdi >= 15.0:
        status = "HARMONIC_NEUTRAL_REVIEW_REQUIRED"
        review = True
    else:
        status = "NO_SPECIAL_NEUTRAL_ALERT_FROM_THDI"
        review = False
    return {
        "status": status,
        "neutral_review_required": review,
        "thdi_percent": round(thdi, 2),
        "declared_neutral_oversizing_percent": round(oversizing, 2),
        "neutral_protection_and_section_must_follow_harmonic_study": review,
    }


def _source_assessment(*, source_type: str, fault_current_min_ka: float | None) -> dict:
    source = _normalized(source_type)
    if any(token in source for token in ("generator", "genset", "groupe", "alternateur")):
        return {
            "status": "SOURCE_ENVELOPE_REQUIRED",
            "source_class": "ROTATING_GENERATOR",
            "requirements": ["subtransient_transient_steady_fault_current", "decrement_curve", "protection_clearing_time"],
            "low_fault_current_risk": fault_current_min_ka is None,
        }
    if any(token in source for token in ("ups", "inverter", "onduleur", "converter")):
        return {
            "status": "SOURCE_ENVELOPE_REQUIRED",
            "source_class": "POWER_ELECTRONIC_SOURCE",
            "requirements": ["current_limit_value", "current_limit_duration", "bypass_contribution", "protection_compatibility"],
            "low_fault_current_risk": True,
        }
    if any(token in source for token in ("multiple", "parallel", "multi")):
        return {
            "status": "MULTIPLE_SOURCE_CONTRIBUTION_STUDY_REQUIRED",
            "source_class": "MULTIPLE_SOURCES",
            "requirements": ["individual_source_contributions", "operating_scenarios", "directional_or_interlocking_requirements"],
            "low_fault_current_risk": fault_current_min_ka is None,
        }
    return {
        "status": "STANDARD_SOURCE_MODEL",
        "source_class": "NETWORK_OR_TRANSFORMER",
        "requirements": [],
        "low_fault_current_risk": fault_current_min_ka is None,
    }


def _voltage_frequency_scope_assessment(
    *,
    current_type: str,
    voltage_v: float,
    frequency_hz: float,
) -> dict:
    current = str(current_type or "").upper()
    voltage = float(voltage_v)
    frequency = float(frequency_hz)
    voltage_limit = 1500.0 if current == "DC" else 1000.0
    missing_data = []
    if current not in {"AC", "DC"}:
        missing_data.append("current_type")
    if voltage <= 0:
        missing_data.append("voltage_v")
    if current == "AC" and frequency <= 0:
        missing_data.append("frequency_hz")
    if missing_data:
        return {
            "status": "INSUFFICIENT_DATA",
            "missing_data": missing_data,
            "modeled_voltage_limit_v": voltage_limit,
        }
    if voltage > voltage_limit:
        return {
            "status": "OUT_OF_MODELED_LV_SCOPE",
            "missing_data": ["dedicated_mv_hv_or_high_voltage_dc_study"],
            "modeled_voltage_limit_v": voltage_limit,
            "declared_voltage_v": voltage,
        }
    if current == "AC" and frequency not in {50.0, 60.0}:
        return {
            "status": "MANUFACTURER_FREQUENCY_CONFIRMATION_REQUIRED",
            "missing_data": ["manufacturer_frequency_derating_and_compatibility"],
            "declared_frequency_hz": frequency,
            "modeled_voltage_limit_v": voltage_limit,
        }
    return {
        "status": "WITHIN_MODELED_LV_SCOPE",
        "missing_data": [],
        "modeled_voltage_limit_v": voltage_limit,
        "declared_voltage_v": voltage,
        "declared_frequency_hz": None if current == "DC" else frequency,
    }


def _service_context_assessment(
    *,
    environment: str,
    criticality: str,
    duty_mode: str,
    redundancy: str,
    arc_flash_risk: str,
) -> dict:
    env = _normalized(environment)
    critical = _normalized(criticality)
    duty = _normalized(duty_mode)
    red = _normalized(redundancy)
    arc = _normalized(arc_flash_risk)
    requirements: list[str] = []

    if any(token in env for token in ("hazard", "atex", "explosive", "zone_1", "zone_2")):
        requirements.extend([
            "hazardous_area_equipment_certification",
            "ignition_risk_and_fault_energy_review",
        ])
    if any(token in env for token in ("marine", "offshore", "chemical", "corrosive", "mining", "mine")):
        requirements.extend([
            "environmental_enclosure_and_corrosion_rating",
            "manufacturer_environmental_derating",
        ])
    if any(token in env for token in ("data_center", "hospital", "medical", "life_safety", "fire_safety")):
        requirements.extend([
            "continuity_of_service_and_maintenance_strategy",
            "fire_smoke_and_cable_system_compatibility",
        ])
    if critical in {"critical", "high", "life_safety", "safety"}:
        requirements.extend([
            "failure_mode_and_continuity_review",
            "maintenance_bypass_or_safe_isolation_review",
        ])
    if red not in {"", "none", "not_specified", "n"}:
        requirements.extend([
            "all_operating_scenarios_with_redundancy",
            "common_mode_and_parallel_source_review",
        ])
    if duty not in {"", "continuous", "s1", "not_specified"}:
        requirements.append("cyclic_or_intermittent_thermal_duty_review")
    if arc not in {"", "none", "low", "not_specified"}:
        requirements.extend([
            "arc_flash_incident_energy_study",
            "arc_energy_reduction_and_operating_mode_review",
        ])

    requirements = list(dict.fromkeys(requirements))
    return {
        "status": "ENGINEERING_REVIEW_REQUIRED" if requirements else "STANDARD_SERVICE_CONTEXT",
        "missing_data": requirements,
        "environment": environment,
        "criticality": criticality,
        "duty_mode": duty_mode,
        "redundancy": redundancy,
        "arc_flash_risk": arc_flash_risk,
    }


def _dc_assessment(
    *,
    current_type: str,
    voltage_v: float,
    dc_time_constant_ms: float | None,
    dc_poles_in_series: int | None,
    dc_grounding: str | None,
) -> dict:
    if str(current_type or "").upper() != "DC":
        return {"status": "NOT_APPLICABLE", "missing_data": []}
    missing = []
    if _positive(voltage_v) is None:
        missing.append("voltage_v")
    if _positive(dc_time_constant_ms) is None:
        missing.append("dc_time_constant_ms")
    if _integer_positive(dc_poles_in_series) is None:
        missing.append("dc_poles_in_series")
    if _normalized(dc_grounding) in {"", "not_specified", "none"}:
        missing.append("dc_grounding")
    return {
        "status": "MANUFACTURER_DATA_REQUIRED" if missing else "DC_APPLICATION_DATA_AVAILABLE",
        "voltage_v": _positive(voltage_v),
        "time_constant_ms": _positive(dc_time_constant_ms),
        "poles_in_series": _integer_positive(dc_poles_in_series),
        "grounding": dc_grounding,
        "missing_data": missing,
        "requirements": ["rated_operational_voltage", "breaking_capacity_at_declared_voltage", "pole_series_diagram", "polarity_and_directionality", "dc_time_constant_rating"],
    }


def _coordination_assessment(
    *,
    manufacturer_product_reference: str | None,
    trip_unit_settings_complete: bool | None,
    upstream_protection_reference: str | None,
    upstream_protection_settings_complete: bool | None,
) -> dict:
    downstream_reference = str(manufacturer_product_reference or "").strip()
    upstream_reference = str(upstream_protection_reference or "").strip()
    missing = []
    if not downstream_reference:
        missing.append("manufacturer_product_reference")
    if not upstream_reference:
        missing.append("upstream_protection_reference")
    if trip_unit_settings_complete is not True:
        missing.append("downstream_trip_settings_or_curve")
    if upstream_protection_settings_complete is not True:
        missing.append("upstream_trip_settings_or_curve")
    return {
        "selectivity_status": "MANUFACTURER_TABLE_AND_TCC_REQUIRED",
        "backup_cascading_status": "MANUFACTURER_TABLE_REQUIRED",
        "selectivity_claimed": False,
        "backup_cascading_claimed": False,
        "missing_data": missing,
        "downstream_reference": downstream_reference or None,
        "upstream_reference": upstream_reference or None,
    }


def _coverage_summary(assessments: dict) -> dict:
    covered = []
    pending = []
    for name, assessment in assessments.items():
        status = str((assessment or {}).get("status") or "")
        if status in {
            "NOT_APPLICABLE",
            "REFERENCE_FAULT_PROOF_AVAILABLE",
            "NO_SPECIAL_NEUTRAL_ALERT_FROM_THDI",
            "NO_NEUTRAL_DECLARED",
            "STANDARD_SOURCE_MODEL",
            "DC_APPLICATION_DATA_AVAILABLE",
        }:
            covered.append(name)
        else:
            pending.append(name)
    total = len(covered) + len(pending)
    return {
        "covered_functions": covered,
        "pending_functions": pending,
        "covered_count": len(covered),
        "total_count": total,
        "coverage_percent": 0 if total == 0 else round(100.0 * len(covered) / total, 1),
        "claim": "PRELIMINARY_ENGINEERING_COVERAGE_NOT_PRODUCT_CERTIFICATION",
    }


def build_protection_engineering_result(
    *,
    current_type: str,
    load_type: Any,
    selected_protection: dict,
    design_current_a: float,
    corrected_ampacity_a: float,
    fault_current_max_ka: float,
    fault_current_min_ka: float | None,
    design_fault_duration_s: float,
    inrush_current_multiplier: float | None,
    inrush_duration_ms: float | None,
    motor_starting_method: str | None,
    external_overload_protection: bool | None,
    voltage_v: float = 400.0,
    system_type: str = "three_phase",
    frequency_hz: float = 50.0,
    earthing_system: str = "not_specified",
    environment: str = "not_specified",
    source_type: str = "transformer",
    criticality: str = "standard",
    duty_mode: str = "continuous",
    redundancy: str = "none",
    thdi_percent: float = 0.0,
    neutral_present: bool | None = None,
    neutral_oversizing_percent: float = 0.0,
    arc_flash_risk: str = "not_specified",
    dc_time_constant_ms: float | None = None,
    dc_poles_in_series: int | None = None,
    dc_grounding: str | None = None,
    earth_electrode_resistance_ohm: float | None = None,
    manufacturer_product_reference: str | None = None,
    trip_unit_settings_complete: bool | None = None,
    upstream_protection_reference: str | None = None,
    upstream_protection_settings_complete: bool | None = None,
    fault_current_min_source: str | None = None,
) -> dict:
    protection = dict(selected_protection or {})
    application = _classify_application(load_type)
    rated = _positive(protection.get("rated_current_a"))
    icc_max = _positive(fault_current_max_ka)
    icc_min = _positive(fault_current_min_ka)
    duration = _positive(design_fault_duration_s)
    inrush = _positive(inrush_current_multiplier)
    inrush_ms = _positive(inrush_duration_ms)

    missing = []
    if rated is None:
        missing.append("selected_protection_rated_current_a")
    if icc_max is None:
        missing.append("fault_current_max_ka")
    if duration is None:
        missing.append("design_fault_duration_s")

    base = {
        "engine": ENGINE_VERSION,
        "application_profile": application,
        "engineering_context": {
            "current_type": str(current_type or "").upper(),
            "voltage_v": _positive(voltage_v),
            "system_type": system_type,
            "frequency_hz": _positive(frequency_hz),
            "earthing_system": earthing_system,
            "environment": environment,
            "source_type": source_type,
            "criticality": criticality,
            "duty_mode": duty_mode,
            "redundancy": redundancy,
            "arc_flash_risk": arc_flash_risk,
        },
        "fault_currents": {
            "fault_current_max_ka": icc_max,
            "fault_current_min_ka": icc_min,
            "fault_current_min_source": fault_current_min_source or ("USER_INPUT" if icc_min is not None else None),
        },
        "fault_duration": {
            "design_fault_duration_s": duration,
            "clearing_time_estimated_s": None,
            "manufacturer_clearing_time_s": None,
        },
        "selected_device": {
            "protection_type": protection.get("protection_type"),
            "rated_current_a": rated,
            "breaking_capacity_ka": protection.get("breaking_capacity_ka"),
            "manufacturer_product_reference": str(manufacturer_product_reference or "").strip() or None,
        },
        "motor_starting_method": motor_starting_method,
        "external_overload_protection": external_overload_protection,
        "candidate_architectures": application["architectures"],
        "manufacturer_limits": {
            "selectivity_not_claimed": True,
            "backup_cascading_not_claimed": True,
            "exact_product_reference_required": True,
            "final_settings_require_manufacturer_data": True,
        },
    }

    if missing:
        return {
            **base,
            "overall_status": "INSUFFICIENT_DATA",
            "missing_data": missing,
            "selection": None,
            "curve_analysis": None,
            "selection_reasons": [],
            "functional_assessments": {},
            "coverage_summary": {"covered_count": 0, "total_count": 0, "coverage_percent": 0, "pending_functions": [], "covered_functions": []},
        }

    protection_type = str(protection.get("protection_type") or "").upper()
    curve_analysis = None
    adjustable_settings = None

    if protection_type in {"MCB", "DC_BREAKER_OR_FUSE", "DC_PROTECTION"}:
        selection = _select_fixed_curve(
            current_type=current_type,
            application=application,
            rated_current_a=rated,
            inrush_current_multiplier=inrush,
            inrush_duration_ms=inrush_ms,
            external_overload_protection=external_overload_protection,
        )
        if selection.get("curve") and selection.get("profile_key") and icc_min is not None:
            curve_analysis = analyze_reference_curve(
                profile_key=selection["profile_key"],
                curve_key=selection["curve"],
                rated_current_a=rated,
                fault_current_min_ka=icc_min,
                design_fault_duration_s=duration,
                current_type=current_type,
            )
    elif protection_type in {"MCCB", "ACB"}:
        adjustable_settings = _adjustable_trip_constraints(
            protection_type=protection_type,
            rated_current_a=rated,
            design_current_a=float(design_current_a),
            corrected_ampacity_a=float(corrected_ampacity_a),
            fault_current_min_ka=icc_min,
            inrush_current_multiplier=inrush,
        )
        reason = "Appareil à déclencheur réglable : les contraintes Ir/Isd/Ii sont calculées, mais les réglages finaux exigent la référence et le déclencheur exacts."
        selection = {
            "status": "MANUFACTURER_DATA_REQUIRED",
            "standard": "IEC/EN 60947-2",
            "curve": None,
            "curve_image": None,
            "product_family_reference": None,
            "missing_data": ["manufacturer_product_reference", "manufacturer_trip_unit_settings"],
            "reasons": [reason],
            "setting_constraints": adjustable_settings,
        }
    else:
        reason = "Technologie de protection non reconnue; aucune conclusion automatique n'est émise."
        selection = {
            "status": "INSUFFICIENT_DATA",
            "curve": None,
            "curve_image": None,
            "missing_data": ["recognized_protection_type"],
            "reasons": [reason],
        }

    result = _finish_protection_result(
        base=base,
        selection=selection,
        protection=protection,
        rated=rated,
        design_current_a=float(design_current_a),
        corrected_ampacity_a=float(corrected_ampacity_a),
        icc_min=icc_min,
        duration=float(duration),
        current_type=current_type,
        external_overload_protection=external_overload_protection,
        curve_analysis=curve_analysis,
    )

    earth_fault = _earth_fault_assessment(
        earthing_system=earthing_system,
        current_type=current_type,
        voltage_v=float(voltage_v),
        system_type=system_type,
        curve_analysis=curve_analysis,
        earth_electrode_resistance_ohm=earth_electrode_resistance_ohm,
    )
    residual_current = _residual_current_assessment(application=application, current_type=current_type)
    neutral_harmonics = _neutral_harmonic_assessment(
        current_type=current_type,
        system_type=system_type,
        thdi_percent=thdi_percent,
        neutral_present=neutral_present,
        neutral_oversizing_percent=neutral_oversizing_percent,
    )
    source = _source_assessment(source_type=source_type, fault_current_min_ka=icc_min)
    voltage_frequency_scope = _voltage_frequency_scope_assessment(
        current_type=current_type,
        voltage_v=float(voltage_v),
        frequency_hz=float(frequency_hz),
    )
    service_context = _service_context_assessment(
        environment=environment,
        criticality=criticality,
        duty_mode=duty_mode,
        redundancy=redundancy,
        arc_flash_risk=arc_flash_risk,
    )
    dc = _dc_assessment(
        current_type=current_type,
        voltage_v=float(voltage_v),
        dc_time_constant_ms=dc_time_constant_ms,
        dc_poles_in_series=dc_poles_in_series,
        dc_grounding=dc_grounding,
    )
    coordination = _coordination_assessment(
        manufacturer_product_reference=manufacturer_product_reference,
        trip_unit_settings_complete=trip_unit_settings_complete,
        upstream_protection_reference=upstream_protection_reference,
        upstream_protection_settings_complete=upstream_protection_settings_complete,
    )
    motor_coordination = {
        "status": "NOT_APPLICABLE",
        "required_standard": None,
        "missing_data": [],
    }
    if application["code"] == "MOTOR":
        motor_missing = []
        if not motor_starting_method:
            motor_missing.append("motor_starting_method")
        if external_overload_protection is None:
            motor_missing.append("external_overload_protection")
        motor_coordination = {
            "status": "MANUFACTURER_COORDINATION_TABLE_REQUIRED" if not motor_missing else "INSUFFICIENT_DATA",
            "required_standard": "IEC/EN 60947-4-1",
            "coordination_type_1_or_2_not_claimed": True,
            "missing_data": motor_missing + ["contactor_reference", "overload_relay_reference", "scp_device_reference"],
        }

    functional_assessments = {
        "overload": result.get("overload_check", {}),
        "breaking_capacity": result.get("breaking_capacity_check", {}),
        "magnetic_or_short_time_trip": curve_analysis or adjustable_settings or {"status": "NOT_ASSESSED"},
        "earth_fault": earth_fault,
        "residual_current": residual_current,
        "neutral_harmonics": neutral_harmonics,
        "source_behaviour": source,
        "voltage_frequency_scope": voltage_frequency_scope,
        "service_context": service_context,
        "dc_application": dc,
        "motor_coordination": motor_coordination,
        "selectivity_and_backup": coordination,
    }
    coverage = _coverage_summary(functional_assessments)

    required_data = list(result.get("missing_data", []))
    for assessment in functional_assessments.values():
        required_data.extend((assessment or {}).get("missing_data", []))
    required_data = list(dict.fromkeys(item for item in required_data if item))

    overall = result["overall_status"]
    if overall != "NON_COMPLIANT":
        if voltage_frequency_scope["status"] == "OUT_OF_MODELED_LV_SCOPE":
            overall = "ENGINEERING_REVIEW_REQUIRED"
        elif voltage_frequency_scope["status"] == "MANUFACTURER_FREQUENCY_CONFIRMATION_REQUIRED":
            overall = "MANUFACTURER_DATA_REQUIRED"
        elif str(current_type or "").upper() == "DC" and dc["status"] != "DC_APPLICATION_DATA_AVAILABLE":
            overall = "MANUFACTURER_DATA_REQUIRED"
        elif application["code"] == "MOTOR" and motor_coordination["status"] != "MANUFACTURER_COORDINATION_TABLE_REQUIRED":
            overall = "ENGINEERING_REVIEW_REQUIRED"
        elif earth_fault["status"] in {"INSUFFICIENT_DATA", "ENGINEERING_REVIEW_REQUIRED", "INSULATION_MONITORING_AND_SECOND_FAULT_STUDY_REQUIRED", "DC_GROUND_FAULT_STUDY_REQUIRED"}:
            overall = "ENGINEERING_REVIEW_REQUIRED"
        elif source["status"] not in {"STANDARD_SOURCE_MODEL"}:
            overall = "ENGINEERING_REVIEW_REQUIRED"
        elif neutral_harmonics.get("neutral_review_required"):
            overall = "ENGINEERING_REVIEW_REQUIRED"
        elif service_context["status"] == "ENGINEERING_REVIEW_REQUIRED":
            overall = "ENGINEERING_REVIEW_REQUIRED"

    return {
        **result,
        "overall_status": overall,
        "missing_data": required_data,
        "adjustable_trip_constraints": adjustable_settings,
        "functional_assessments": functional_assessments,
        "coverage_summary": coverage,
        "standards_scope": [
            "IEC 60364-4-41",
            "IEC 60364-4-43:2023",
            "IEC 60364-5-53:2019+A1:2020+A2:2024",
            "IEC 60898-1",
            "IEC 60947-2:2024",
            "IEC 60269-1:2024",
            "IEC 60947-4-1:2023",
            "IEC 60947-4-2:2020+A1:2024",
            "IEC 62423",
        ],
    }


def _finish_protection_result(
    *,
    base: dict,
    selection: dict,
    protection: dict,
    rated: float,
    design_current_a: float,
    corrected_ampacity_a: float,
    icc_min: float | None,
    duration: float,
    current_type: str,
    external_overload_protection: bool | None,
    curve_analysis: dict | None,
) -> dict:
    missing_data = list(selection.get("missing_data", []))
    if selection.get("curve") and selection.get("profile_key") and icc_min is None:
        missing_data.append("fault_current_min_ka")

    i2_multiple = selection.get("i2_multiple")
    i2_current = None if i2_multiple is None else float(i2_multiple) * rated
    overload_check = {
        "status": "VERIFIED",
        "ib_a": round(design_current_a, 3),
        "in_a": round(rated, 3),
        "iz_a": round(corrected_ampacity_a, 3),
        "ib_le_in_le_iz": design_current_a <= rated <= corrected_ampacity_a,
        "i2_a": None if i2_current is None else round(i2_current, 3),
        "i2_le_1_45_iz": None if i2_current is None else i2_current <= 1.45 * corrected_ampacity_a,
    }

    basic_compliance = protection.get("compliant") is not False
    checks = [basic_compliance, overload_check["ib_le_in_le_iz"]]
    if overload_check["i2_le_1_45_iz"] is not None:
        checks.append(overload_check["i2_le_1_45_iz"])
    if selection.get("curve") == "MA":
        checks.append(external_overload_protection is True)
    if curve_analysis is not None and curve_analysis["status"] == "MAGNETIC_TRIP_NOT_GUARANTEED":
        checks.append(False)

    breaking_available = protection.get("breaking_capacity_ka")
    breaking_check = protection.get("icu_ge_ik")
    breaking_capacity_check = {
        "status": "VERIFIED" if breaking_check is not None else "MANUFACTURER_DATA_REQUIRED",
        "designation": "Icn" if selection.get("profile_key") == "iec60898_ac" else "Icu/Ics",
        "required_ka": base["fault_currents"]["fault_current_max_ka"],
        "available_ka": breaking_available,
        "compliant": breaking_check,
    }

    if any(value is False for value in checks):
        overall = "NON_COMPLIANT"
    elif missing_data:
        overall = "INSUFFICIENT_DATA"
    elif selection.get("status") == "MANUFACTURER_DATA_REQUIRED":
        overall = "MANUFACTURER_DATA_REQUIRED"
    elif curve_analysis and curve_analysis.get("above_20_in"):
        overall = "MANUFACTURER_DATA_REQUIRED"
    elif curve_analysis and curve_analysis.get("status") == "MAGNETIC_TOLERANCE_ZONE":
        overall = "MANUFACTURER_DATA_REQUIRED"
    elif breaking_check is None:
        overall = "MANUFACTURER_DATA_REQUIRED"
    else:
        overall = "COMPLIANT_WITH_MANUFACTURER_CONFIRMATION"

    return {
        **base,
        "overall_status": overall,
        "missing_data": list(dict.fromkeys(missing_data)),
        "selection": selection,
        "selection_reasons": selection.get("reasons", []),
        "curve_analysis": curve_analysis,
        "overload_check": overload_check,
        "breaking_capacity_check": breaking_capacity_check,
        "manufacturer_limits": {
            **base["manufacturer_limits"],
            "i2t_required_above_20_in": bool(curve_analysis and curve_analysis.get("above_20_in")),
        },
    }
