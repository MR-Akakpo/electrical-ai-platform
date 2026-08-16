from __future__ import annotations

from math import sqrt
from typing import Any

from .catalog import PROTECTION_CURVE_CATALOG
from .qualification import (
    build_protection_engineering_qualification,
)


ENGINE_VERSION = "PROTECTION_ENGINEERING_PHASE10_POWER_ELECTRONIC_SOURCE_EVIDENCE_V1"
CONTRACT_VERSION = "BLOCK4_PROTECTION_CONTRACT_V1"
POWER_ELECTRONIC_SOURCE_CONTRACT_VERSION = (
    "BLOCK4_POWER_ELECTRONIC_SOURCE_PROTECTION_EVIDENCE_V1"
)

DECLARED_EVIDENCE_REVIEW_STATUS = (
    "DECLARED_MANUFACTURER_EVIDENCE_REVIEW_REQUIRED"
)
SOURCE_ENVELOPE_DECLARED_EVIDENCE_REVIEW_STATUS = (
    "SOURCE_ENVELOPE_DECLARED_EVIDENCE_REVIEW_REQUIRED"
)


def _declared_evidence_requires_review(value: Any) -> bool:
    status = str(value or "").strip().upper()
    return (
        "FROM_DECLARED" in status
        or (
            "DECLARED" in status
            and "REVIEW_REQUIRED" in status
        )
    )


CANONICAL_DECISION_STATUSES = {
    "VERIFIED",
    "NON_COMPLIANT",
    "NOT_VERIFIED",
    "INSUFFICIENT_DATA",
    "MANUFACTURER_DATA_REQUIRED",
    "ENGINEERING_REVIEW_REQUIRED",
    "OUT_OF_SCOPE",
    "NOT_APPLICABLE",
}


def _canonical_decision(legacy_status: Any) -> dict:
    legacy = str(legacy_status or "NOT_VERIFIED").strip().upper()

    mapping = {
        "VERIFIED": "VERIFIED",
        "COMPLIANT": "VERIFIED",
        "NON_COMPLIANT": "NON_COMPLIANT",
        "INSUFFICIENT_DATA": "INSUFFICIENT_DATA",
        "MANUFACTURER_DATA_REQUIRED": "MANUFACTURER_DATA_REQUIRED",
        "COMPLIANT_WITH_MANUFACTURER_CONFIRMATION": "MANUFACTURER_DATA_REQUIRED",
        "ENGINEERING_REVIEW_REQUIRED": "ENGINEERING_REVIEW_REQUIRED",
        "OUT_OF_MODELED_LV_SCOPE": "OUT_OF_SCOPE",
        "OUT_OF_SCOPE": "OUT_OF_SCOPE",
        "NOT_APPLICABLE": "NOT_APPLICABLE",
    }

    status = mapping.get(legacy, "NOT_VERIFIED")
    is_final = status in {"VERIFIED", "NON_COMPLIANT"}
    is_compliant = True if status == "VERIFIED" else False if status == "NON_COMPLIANT" else None

    return {
        "status": status,
        "legacy_status": legacy,
        "is_final": is_final,
        "is_compliant": is_compliant,
        "requires_engineering_action": status not in {"VERIFIED", "NOT_APPLICABLE"},
        "contract_version": CONTRACT_VERSION,
    }


def _traceability_payload(
    *,
    fault_current_max_source: str | None,
    fault_current_min_source: str | None,
) -> dict:
    return {
        "engine_version": ENGINE_VERSION,
        "contract_version": CONTRACT_VERSION,
        "scope": "BLOCK_4_PROTECTION_ENGINEERING",
        "input_origins": {
            "design_current_a": "BLOCK_1_AND_PROJECT_MARGIN_BRIDGE",
            "corrected_ampacity_a": "BLOCK_2_SELECTED_CABLE_CANDIDATE",
            "fault_current_max_ka": fault_current_max_source or "UNSPECIFIED",
            "fault_current_min_ka": fault_current_min_source or "UNSPECIFIED",
            "load_type": "BLOCK_3_LOAD_EQUIPMENT_CONTEXT",
            "earthing_system": "INSTALLATION_CONTEXT",
        },
        "decision_policy": (
            "A positive final conclusion is not issued when mandatory manufacturer, "
            "network or earthing evidence is missing."
        ),
        "product_validation_required": True,
    }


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


def _residual_current_assessment(
    *,
    application: dict,
    current_type: str,
    earthing_system: str,
    earth_electrode_resistance_ohm: float | None,
    residual_current_protection_present: bool,
    residual_current_settings_complete: bool,
    residual_current_device_type: str,
    residual_operating_current_ma: float | None,
    residual_device_reference: str | None,
    residual_evidence_reference: str | None,
    residual_declared_operating_time_s: float | None,
    design_fault_duration_s: float,
    touch_voltage_limit_v: float,
) -> dict:
    contract_version = (
        "BLOCK4_RESIDUAL_CURRENT_EVIDENCE_V1"
    )
    code = application["code"]
    current = str(current_type or "").upper()
    earthing = (
        _normalized(earthing_system)
        .replace("_", "-")
        .upper()
    )

    if code in {
        "UPS_INVERTER_VFD",
        "PV",
        "BATTERY_STORAGE",
        "EV_CHARGER",
    }:
        waveform = "TYPE_B_OR_MANUFACTURER_SPECIFIED"
    elif code in {"SEMICONDUCTOR", "LIGHTING"}:
        waveform = (
            "TYPE_A_OR_TYPE_F_ACCORDING_TO_EQUIPMENT"
        )
    else:
        waveform = (
            "TYPE_A_AS_BASELINE_SUBJECT_TO_LOCAL_RULES"
        )

    if current == "DC":
        return {
            "status": (
                "DEDICATED_DC_EARTH_FAULT_"
                "PROTECTION_REQUIRED"
            ),
            "contract_version": contract_version,
            "recommended_waveform_class": None,
            "declared_waveform_class": None,
            "exact_rating_selected": False,
            "missing_data": [
                "manufacturer_dc_ground_fault_method",
            ],
            "decision_policy": (
                "A generic AC residual-current device is "
                "not validated for a DC application."
            ),
        }

    present = bool(
        residual_current_protection_present
    )
    complete = bool(
        residual_current_settings_complete
    )
    device_type = str(
        residual_current_device_type or "NONE"
    ).strip().upper()
    rated_ma = _positive(
        residual_operating_current_ma
    )
    declared_time = _positive(
        residual_declared_operating_time_s
    )
    design_time = _positive(
        design_fault_duration_s
    )
    touch_limit = (
        _positive(touch_voltage_limit_v) or 50.0
    )
    earth_resistance = _positive(
        earth_electrode_resistance_ohm
    )
    device_reference = (
        str(residual_device_reference or "").strip()
        or None
    )
    evidence_reference = (
        str(residual_evidence_reference or "").strip()
        or None
    )

    required_for_tt = earthing.startswith("TT")

    if not present:
        missing = []
        status = "APPLICATION_GUIDANCE_ONLY"

        if required_for_tt:
            status = "MANUFACTURER_DATA_REQUIRED"
            missing = [
                "residual_current_protection_present",
                "residual_current_settings_complete",
                "residual_current_device_type",
                "residual_operating_current_ma",
                "residual_device_reference",
                "residual_evidence_reference",
                "residual_declared_operating_time_s",
            ]

        return {
            "status": status,
            "contract_version": contract_version,
            "recommended_waveform_class": waveform,
            "declared_waveform_class": None,
            "exact_rating_selected": False,
            "required_for_tt": required_for_tt,
            "missing_data": missing,
            "reason": (
                "A TT system requires declared residual-"
                "current protection evidence."
                if required_for_tt
                else (
                    "The exact type and IΔn depend on the "
                    "application, leakage currents and local "
                    "installation rules."
                )
            ),
            "decision_policy": (
                "No positive TT fault-protection conclusion "
                "is issued without exact RCD evidence."
            ),
        }

    missing = []

    if not complete:
        missing.append(
            "residual_current_settings_complete"
        )
    if device_type == "NONE":
        missing.append(
            "residual_current_device_type"
        )
    if rated_ma is None:
        missing.append(
            "residual_operating_current_ma"
        )
    if device_reference is None:
        missing.append(
            "residual_device_reference"
        )
    if evidence_reference is None:
        missing.append(
            "residual_evidence_reference"
        )
    if declared_time is None:
        missing.append(
            "residual_declared_operating_time_s"
        )
    if required_for_tt and earth_resistance is None:
        missing.append(
            "earth_electrode_resistance_ohm"
        )

    if missing:
        return {
            "status": "MANUFACTURER_DATA_REQUIRED",
            "contract_version": contract_version,
            "recommended_waveform_class": waveform,
            "declared_waveform_class": (
                None
                if device_type == "NONE"
                else device_type
            ),
            "exact_rating_selected": rated_ma is not None,
            "required_for_tt": required_for_tt,
            "missing_data": list(
                dict.fromkeys(missing)
            ),
            "decision_policy": (
                "Exact device, residual rating, operating "
                "time and evidence are mandatory."
            ),
        }

    rated_a = float(rated_ma) / 1000.0
    prospective_touch_voltage = (
        None
        if earth_resistance is None
        else earth_resistance * rated_a
    )
    maximum_residual_current_ma = (
        None
        if earth_resistance is None
        else (
            touch_limit
            / earth_resistance
            * 1000.0
        )
    )

    touch_voltage_ok = (
        None
        if not required_for_tt
        else (
            prospective_touch_voltage is not None
            and prospective_touch_voltage
            <= touch_limit
        )
    )
    operating_time_ok = bool(
        declared_time is not None
        and design_time is not None
        and declared_time <= design_time
    )

    checks = {
        "settings_complete": complete,
        "declared_operating_time_within_design": (
            operating_time_ok
        ),
        "tt_touch_voltage_limit_respected": (
            touch_voltage_ok
        ),
    }

    failed = [
        name
        for name, value in checks.items()
        if value is False
    ]

    status = (
        "NON_COMPLIANT"
        if failed
        else DECLARED_EVIDENCE_REVIEW_STATUS
    )

    return {
        "status": status,
        "contract_version": contract_version,
        "recommended_waveform_class": waveform,
        "declared_waveform_class": device_type,
        "exact_rating_selected": True,
        "required_for_tt": required_for_tt,
        "device": {
            "reference": device_reference,
            "type": device_type,
            "rated_residual_current_ma": (
                round(float(rated_ma), 3)
            ),
            "evidence_reference": evidence_reference,
            "declared_operating_time_s": (
                round(float(declared_time), 6)
            ),
        },
        "earthing_context": {
            "earthing_system": earthing,
            "earth_electrode_resistance_ohm": (
                earth_resistance
            ),
            "touch_voltage_limit_v": (
                round(touch_limit, 3)
            ),
            "prospective_touch_voltage_v": (
                None
                if prospective_touch_voltage is None
                else round(
                    prospective_touch_voltage,
                    3,
                )
            ),
            "maximum_residual_current_ma": (
                None
                if maximum_residual_current_ma is None
                else round(
                    maximum_residual_current_ma,
                    3,
                )
            ),
        },
        "time_context": {
            "design_disconnection_time_s": (
                design_time
            ),
            "declared_operating_time_s": (
                declared_time
            ),
        },
        "checks": checks,
        "failed_checks": failed,
        "missing_data": [],
        "decision_policy": (
            "Verification is limited to the declared "
            "manufacturer evidence and the project inputs. "
            "It is not a product certification."
        ),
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
    if any(
        token in source
        for token in (
            "ups",
            "inverter",
            "onduleur",
            "converter",
            "convertisseur",
            "rectifier",
            "redresseur",
        )
    ):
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



def _trip_unit_settings_assessment(
    *,
    protection_type: str,
    manufacturer_product_reference: str | None,
    trip_unit_model_reference: str | None,
    trip_curve_evidence_reference: str | None,
    trip_unit_settings_complete: bool | None,
    trip_function_profile: str,
    long_time_pickup_a: float | None,
    long_time_delay_s: float | None,
    short_time_pickup_a: float | None,
    short_time_delay_s: float | None,
    instantaneous_pickup_a: float | None,
    ground_fault_pickup_a: float | None,
    ground_fault_delay_s: float | None,
    declared_max_clearing_time_s: float | None,
    design_current_a: float,
    rated_current_a: float,
    corrected_ampacity_a: float,
    fault_current_min_ka: float | None,
    design_fault_duration_s: float,
    inrush_current_multiplier: float | None,
) -> dict:
    device_type = str(
        protection_type or ""
    ).strip().upper()

    if device_type not in {"MCCB", "ACB"}:
        return {
            "status": "NOT_APPLICABLE",
            "contract_version": (
                "BLOCK4_TRIP_UNIT_SETTINGS_EVIDENCE_V1"
            ),
            "missing_data": [],
            "checks": {},
        }

    profile = str(
        trip_function_profile or "NONE"
    ).strip().upper()

    product_reference = str(
        manufacturer_product_reference or ""
    ).strip()
    trip_unit_reference = str(
        trip_unit_model_reference or ""
    ).strip()
    curve_reference = str(
        trip_curve_evidence_reference or ""
    ).strip()

    settings = {
        "long_time_pickup_a": _positive(
            long_time_pickup_a
        ),
        "long_time_delay_s": _positive(
            long_time_delay_s
        ),
        "short_time_pickup_a": _positive(
            short_time_pickup_a
        ),
        "short_time_delay_s": (
            None
            if short_time_delay_s is None
            else max(float(short_time_delay_s), 0.0)
        ),
        "instantaneous_pickup_a": _positive(
            instantaneous_pickup_a
        ),
        "ground_fault_pickup_a": _positive(
            ground_fault_pickup_a
        ),
        "ground_fault_delay_s": (
            None
            if ground_fault_delay_s is None
            else max(float(ground_fault_delay_s), 0.0)
        ),
        "declared_max_clearing_time_s": _positive(
            declared_max_clearing_time_s
        ),
    }

    evidence_started = bool(
        profile != "NONE"
        or product_reference
        or trip_unit_reference
        or curve_reference
        or trip_unit_settings_complete is True
        or any(
            value is not None
            for value in settings.values()
        )
    )

    if not evidence_started:
        return {
            "status": "MANUFACTURER_DATA_REQUIRED",
            "contract_version": (
                "BLOCK4_TRIP_UNIT_SETTINGS_EVIDENCE_V1"
            ),
            "missing_data": [
                "trip_function_profile",
                "trip_unit_model_reference",
                "trip_curve_evidence_reference",
                "declared_trip_unit_settings",
            ],
            "checks": {},
            "decision_policy": (
                "No adjustable-trip verification is issued "
                "without the exact device, trip unit, declared "
                "settings and manufacturer time-current evidence."
            ),
        }

    missing: list[str] = []

    if not product_reference:
        missing.append(
            "manufacturer_product_reference"
        )
    if not trip_unit_reference:
        missing.append(
            "trip_unit_model_reference"
        )
    if not curve_reference:
        missing.append(
            "trip_curve_evidence_reference"
        )
    if trip_unit_settings_complete is not True:
        missing.append(
            "trip_unit_settings_complete"
        )
    if profile not in {"LI", "LSI", "LSIG"}:
        missing.append(
            "trip_function_profile"
        )

    required_settings = [
        "long_time_pickup_a",
        "long_time_delay_s",
        "instantaneous_pickup_a",
        "declared_max_clearing_time_s",
    ]

    if profile in {"LSI", "LSIG"}:
        required_settings.extend(
            [
                "short_time_pickup_a",
                "short_time_delay_s",
            ]
        )

    if profile == "LSIG":
        required_settings.extend(
            [
                "ground_fault_pickup_a",
                "ground_fault_delay_s",
            ]
        )

    for field in required_settings:
        if settings[field] is None:
            missing.append(field)

    if missing:
        return {
            "status": "INSUFFICIENT_DATA",
            "contract_version": (
                "BLOCK4_TRIP_UNIT_SETTINGS_EVIDENCE_V1"
            ),
            "profile": profile,
            "missing_data": list(
                dict.fromkeys(missing)
            ),
            "references": {
                "device": product_reference or None,
                "trip_unit": trip_unit_reference or None,
                "curve_evidence": curve_reference or None,
            },
            "settings": settings,
            "checks": {},
            "decision_policy": (
                "The setting assessment remains fail-closed "
                "until every function declared by the trip "
                "profile is documented."
            ),
        }

    ir = float(settings["long_time_pickup_a"])
    isd = settings["short_time_pickup_a"]
    ii = float(settings["instantaneous_pickup_a"])
    ig = settings["ground_fault_pickup_a"]
    clearing_time = float(
        settings["declared_max_clearing_time_s"]
    )

    ib = float(design_current_a)
    rated = float(rated_current_a)
    iz = float(corrected_ampacity_a)
    fault_min_a = (
        None
        if fault_current_min_ka is None
        else float(fault_current_min_ka) * 1000.0
    )
    inrush_peak_a = (
        None
        if inrush_current_multiplier is None
        else ib * float(inrush_current_multiplier)
    )

    pickup_for_fault = (
        float(isd)
        if profile in {"LSI", "LSIG"}
        and isd is not None
        else ii
    )

    checks = {
        "long_time_pickup_within_ib_in_iz": (
            ib <= ir <= min(rated, iz)
        ),
        "pickup_ordering_ok": (
            ir < ii
            if isd is None
            else ir < float(isd) < ii
        ),
        "inrush_ride_through_ok": (
            None
            if inrush_peak_a is None
            else pickup_for_fault > inrush_peak_a
        ),
        "minimum_fault_pickup_detected": (
            None
            if fault_min_a is None
            else pickup_for_fault <= fault_min_a
        ),
        "declared_clearing_time_within_design": (
            clearing_time
            <= float(design_fault_duration_s)
        ),
        "ground_fault_pickup_below_min_fault": (
            None
            if profile != "LSIG"
            or ig is None
            or fault_min_a is None
            else float(ig) <= fault_min_a
        ),
        "short_time_delay_within_declared_clearing": (
            None
            if settings["short_time_delay_s"] is None
            else float(
                settings["short_time_delay_s"]
            ) <= clearing_time
        ),
        "ground_fault_delay_within_declared_clearing": (
            None
            if settings["ground_fault_delay_s"] is None
            else float(
                settings["ground_fault_delay_s"]
            ) <= clearing_time
        ),
    }

    hard_results = [
        value
        for value in checks.values()
        if value is not None
    ]

    if any(value is False for value in hard_results):
        status = "NON_COMPLIANT"
    else:
        status = DECLARED_EVIDENCE_REVIEW_STATUS

    return {
        "status": status,
        "contract_version": (
            "BLOCK4_TRIP_UNIT_SETTINGS_EVIDENCE_V1"
        ),
        "profile": profile,
        "missing_data": [],
        "references": {
            "device": product_reference,
            "trip_unit": trip_unit_reference,
            "curve_evidence": curve_reference,
        },
        "settings": settings,
        "calculated_context": {
            "design_current_a": round(ib, 3),
            "rated_current_a": round(rated, 3),
            "corrected_ampacity_a": round(iz, 3),
            "fault_current_min_a": (
                None
                if fault_min_a is None
                else round(fault_min_a, 3)
            ),
            "inrush_peak_a": (
                None
                if inrush_peak_a is None
                else round(inrush_peak_a, 3)
            ),
            "fault_pickup_threshold_a": round(
                pickup_for_fault,
                3,
            ),
            "design_fault_duration_s": float(
                design_fault_duration_s
            ),
        },
        "checks": checks,
        "decision_policy": (
            "Review-required status means only that the "
            "declared settings are internally coherent with "
            "the project inputs. The referenced manufacturer "
            "evidence remains unauthenticated until engineering "
            "review and does not replace a full TCC study."
        ),
    }


def _coordination_assessment(
    *,
    manufacturer_product_reference: str | None,
    trip_unit_settings_complete: bool | None,
    upstream_protection_reference: str | None,
    upstream_protection_settings_complete: bool | None,
    downstream_rated_current_a: float,
    upstream_rated_current_a: float | None,
    fault_current_max_ka: float,
    selectivity_evidence_type: str,
    selectivity_evidence_reference: str | None,
    selectivity_limit_ka: float | None,
    backup_cascading_evidence_reference: str | None,
    backup_cascading_limit_ka: float | None,
) -> dict:
    downstream_reference = str(
        manufacturer_product_reference or ""
    ).strip()
    upstream_reference = str(
        upstream_protection_reference or ""
    ).strip()
    selectivity_reference = str(
        selectivity_evidence_reference or ""
    ).strip()
    backup_reference = str(
        backup_cascading_evidence_reference or ""
    ).strip()

    evidence_type = str(
        selectivity_evidence_type or "NONE"
    ).strip().upper()

    downstream_rated = _positive(
        downstream_rated_current_a
    )
    upstream_rated = _positive(
        upstream_rated_current_a
    )
    fault_max = _positive(fault_current_max_ka)
    selectivity_limit = _positive(
        selectivity_limit_ka
    )
    backup_limit = _positive(
        backup_cascading_limit_ka
    )

    exact_pair_ready = bool(
        downstream_reference
        and upstream_reference
        and trip_unit_settings_complete is True
        and upstream_protection_settings_complete is True
    )

    rating_hierarchy_ok = (
        None
        if upstream_rated is None
        or downstream_rated is None
        else upstream_rated >= downstream_rated
    )

    missing: list[str] = []

    if not downstream_reference:
        missing.append(
            "manufacturer_product_reference"
        )
    if not upstream_reference:
        missing.append(
            "upstream_protection_reference"
        )
    if trip_unit_settings_complete is not True:
        missing.append(
            "downstream_trip_settings_or_curve"
        )
    if upstream_protection_settings_complete is not True:
        missing.append(
            "upstream_trip_settings_or_curve"
        )

    selectivity_requested = evidence_type in {
        "PARTIAL",
        "TOTAL",
    }
    backup_requested = bool(
        backup_reference or backup_limit is not None
    )

    selectivity_claimed = False
    partial_selectivity_claimed = False

    if not selectivity_requested:
        selectivity_status = (
            "MANUFACTURER_TABLE_AND_TCC_REQUIRED"
        )
    elif not exact_pair_ready:
        selectivity_status = "INSUFFICIENT_DATA"
    elif not selectivity_reference:
        selectivity_status = "INSUFFICIENT_DATA"
        missing.append(
            "selectivity_evidence_reference"
        )
    elif evidence_type == "TOTAL":
        selectivity_status = (
            "TOTAL_SELECTIVITY_DECLARED_EVIDENCE_"
            "REVIEW_REQUIRED"
        )
        selectivity_claimed = True
    elif selectivity_limit is None:
        selectivity_status = "INSUFFICIENT_DATA"
        missing.append("selectivity_limit_ka")
    elif fault_max is None:
        selectivity_status = "INSUFFICIENT_DATA"
        missing.append("fault_current_max_ka")
    elif selectivity_limit >= fault_max:
        selectivity_status = (
            "SELECTIVITY_DECLARED_LIMIT_"
            "REVIEW_REQUIRED"
        )
        selectivity_claimed = True
    else:
        selectivity_status = (
            "PARTIAL_SELECTIVITY_ONLY_BELOW_"
            "INSTALLATION_FAULT_LEVEL"
        )
        partial_selectivity_claimed = True

    backup_cascading_claimed = False

    if not backup_requested:
        backup_status = (
            "MANUFACTURER_TABLE_REQUIRED"
        )
    elif not exact_pair_ready:
        backup_status = "INSUFFICIENT_DATA"
    elif not backup_reference:
        backup_status = "INSUFFICIENT_DATA"
        missing.append(
            "backup_cascading_evidence_reference"
        )
    elif backup_limit is None:
        backup_status = "INSUFFICIENT_DATA"
        missing.append(
            "backup_cascading_limit_ka"
        )
    elif fault_max is None:
        backup_status = "INSUFFICIENT_DATA"
        missing.append("fault_current_max_ka")
    elif backup_limit >= fault_max:
        backup_status = (
            "BACKUP_CASCADING_DECLARED_EVIDENCE_"
            "REVIEW_REQUIRED"
        )
        backup_cascading_claimed = True
    else:
        backup_status = (
            "BACKUP_CASCADING_LIMIT_BELOW_"
            "INSTALLATION_FAULT_LEVEL"
        )

    requested_checks = (
        int(selectivity_requested)
        + int(backup_requested)
    )
    verified_checks = (
        int(selectivity_claimed)
        + int(backup_cascading_claimed)
    )

    if rating_hierarchy_ok is False:
        overall_status = (
            "ENGINEERING_REVIEW_REQUIRED"
        )
    elif requested_checks == 0:
        overall_status = (
            "MANUFACTURER_DATA_REQUIRED"
        )
    elif missing:
        overall_status = "INSUFFICIENT_DATA"
    elif verified_checks == requested_checks:
        overall_status = DECLARED_EVIDENCE_REVIEW_STATUS
    else:
        overall_status = (
            "ENGINEERING_REVIEW_REQUIRED"
        )

    return {
        "status": overall_status,
        "contract_version": (
            "BLOCK4_COORDINATION_EVIDENCE_V1"
        ),
        "selectivity_status": selectivity_status,
        "backup_cascading_status": backup_status,
        "selectivity_claimed": selectivity_claimed,
        "partial_selectivity_claimed": (
            partial_selectivity_claimed
        ),
        "backup_cascading_claimed": (
            backup_cascading_claimed
        ),
        "missing_data": list(
            dict.fromkeys(missing)
        ),
        "downstream_reference": (
            downstream_reference or None
        ),
        "upstream_reference": (
            upstream_reference or None
        ),
        "downstream_rated_current_a": (
            downstream_rated
        ),
        "upstream_rated_current_a": (
            upstream_rated
        ),
        "rating_hierarchy_ok": (
            rating_hierarchy_ok
        ),
        "fault_current_max_ka": fault_max,
        "selectivity_evidence": {
            "evidence_type": evidence_type,
            "reference": (
                selectivity_reference or None
            ),
            "declared_limit_ka": (
                selectivity_limit
            ),
            "covers_installation_fault_level": (
                None
                if not selectivity_requested
                or fault_max is None
                or (
                    evidence_type == "TOTAL"
                )
                else selectivity_limit is not None
                and selectivity_limit >= fault_max
            ),
        },
        "backup_cascading_evidence": {
            "reference": (
                backup_reference or None
            ),
            "declared_limit_ka": (
                backup_limit
            ),
            "covers_installation_fault_level": (
                None
                if not backup_requested
                or fault_max is None
                else backup_limit is not None
                and backup_limit >= fault_max
            ),
        },
        "decision_policy": (
            "The platform does not derive selectivity "
            "or cascading from ratings alone. Declared "
            "claims remain review-required until the exact "
            "manufacturer table or TCC is authenticated for "
            "the device pair and installation fault level."
        ),
    }



def _motor_coordination_assessment(
    *,
    application: dict,
    current_type: str,
    design_current_a: float,
    fault_current_max_ka: float | None,
    motor_starting_method: str | None,
    external_overload_protection: bool | None,
    motor_coordination_evidence_complete: bool,
    motor_coordination_type: str,
    motor_contactor_reference: str | None,
    motor_contactor_utilization_category: str,
    motor_contactor_operational_current_a: float | None,
    motor_overload_device_reference: str | None,
    motor_overload_setting_a: float | None,
    motor_scpd_reference: str | None,
    motor_scpd_rated_current_a: float | None,
    motor_coordination_evidence_reference: str | None,
    motor_coordination_fault_level_ka: float | None,
) -> dict:
    contract_version = (
        "BLOCK4_MOTOR_COORDINATION_EVIDENCE_V1"
    )

    if application.get("code") != "MOTOR":
        return {
            "status": "NOT_APPLICABLE",
            "contract_version": contract_version,
            "required_standard": "IEC/EN 60947-4-1",
            "missing_data": [],
            "decision_policy": (
                "Motor starter coordination is assessed "
                "only for motor applications."
            ),
        }

    evidence_complete = bool(
        motor_coordination_evidence_complete
    )
    coordination_type = str(
        motor_coordination_type or "NONE"
    ).upper()
    utilization_category = str(
        motor_contactor_utilization_category or "NONE"
    ).upper()

    contactor_ie = _positive(
        motor_contactor_operational_current_a
    )
    overload_setting = _positive(
        motor_overload_setting_a
    )
    scpd_rated = _positive(
        motor_scpd_rated_current_a
    )
    declared_fault_level = _positive(
        motor_coordination_fault_level_ka
    )
    installation_fault_level = _positive(
        fault_current_max_ka
    )
    design_current = _positive(design_current_a)

    references = {
        "contactor": (
            str(motor_contactor_reference or "").strip()
            or None
        ),
        "overload_device": (
            str(
                motor_overload_device_reference or ""
            ).strip()
            or None
        ),
        "scpd": (
            str(motor_scpd_reference or "").strip()
            or None
        ),
        "coordination_evidence": (
            str(
                motor_coordination_evidence_reference
                or ""
            ).strip()
            or None
        ),
    }

    required_values = {
        "motor_starting_method": (
            str(motor_starting_method or "").strip()
            or None
        ),
        "external_overload_protection": (
            True
            if external_overload_protection is True
            else None
        ),
        "motor_coordination_type": (
            None
            if coordination_type == "NONE"
            else coordination_type
        ),
        "motor_contactor_reference": (
            references["contactor"]
        ),
        "motor_contactor_utilization_category": (
            None
            if utilization_category == "NONE"
            else utilization_category
        ),
        "motor_contactor_operational_current_a": (
            contactor_ie
        ),
        "motor_overload_device_reference": (
            references["overload_device"]
        ),
        "motor_overload_setting_a": (
            overload_setting
        ),
        "motor_scpd_reference": references["scpd"],
        "motor_scpd_rated_current_a": scpd_rated,
        "motor_coordination_evidence_reference": (
            references["coordination_evidence"]
        ),
        "motor_coordination_fault_level_ka": (
            declared_fault_level
        ),
    }
    missing = [
        name
        for name, value in required_values.items()
        if value is None
    ]

    if not evidence_complete or missing:
        return {
            "status": (
                "MANUFACTURER_COORDINATION_TABLE_REQUIRED"
                if not evidence_complete
                else "INSUFFICIENT_DATA"
            ),
            "contract_version": contract_version,
            "required_standard": "IEC/EN 60947-4-1",
            "coordination_type": coordination_type,
            "coordination_type_1_or_2_not_claimed": True,
            "references": references,
            "missing_data": missing
            if missing
            else [
                "motor_coordination_evidence_complete"
            ],
            "decision_policy": (
                "Type 1 or Type 2 coordination is never "
                "derived from ratings alone. Exact starter "
                "references, settings and a declared "
                "manufacturer coordination table are required."
            ),
        }

    allowed_categories = (
        {
            "AC_3",
            "AC_4",
            "MANUFACTURER_SPECIFIED",
        }
        if str(current_type or "").upper() == "AC"
        else {
            "DC_3",
            "DC_5",
            "MANUFACTURER_SPECIFIED",
        }
    )

    checks = {
        "exact_combination_references_complete": all(
            references.values()
        ),
        "coordination_type_declared": (
            coordination_type in {"TYPE_1", "TYPE_2"}
        ),
        "utilization_category_compatible": (
            utilization_category in allowed_categories
        ),
        "contactor_operational_current_ge_design_current": (
            contactor_ie is not None
            and design_current is not None
            and contactor_ie >= design_current
        ),
        "overload_setting_ge_design_current": (
            overload_setting is not None
            and design_current is not None
            and overload_setting >= design_current
        ),
        "overload_setting_le_contactor_operational_current": (
            overload_setting is not None
            and contactor_ie is not None
            and overload_setting <= contactor_ie
        ),
        "scpd_rated_current_ge_design_current": (
            scpd_rated is not None
            and design_current is not None
            and scpd_rated >= design_current
        ),
        "declared_fault_level_covers_installation": (
            declared_fault_level is not None
            and installation_fault_level is not None
            and declared_fault_level
            >= installation_fault_level
        ),
        "starting_method_declared": bool(
            str(motor_starting_method or "").strip()
        ),
        "external_overload_protection_present": (
            external_overload_protection is True
        ),
    }

    failed_checks = [
        name
        for name, value in checks.items()
        if value is False
    ]
    status = (
        "NON_COMPLIANT"
        if failed_checks
        else DECLARED_EVIDENCE_REVIEW_STATUS
    )

    return {
        "status": status,
        "contract_version": contract_version,
        "required_standard": "IEC/EN 60947-4-1",
        "coordination_type": coordination_type,
        "coordination_type_1_or_2_not_claimed": False,
        "utilization_category": utilization_category,
        "references": references,
        "ratings": {
            "design_current_a": design_current,
            "contactor_operational_current_a": (
                contactor_ie
            ),
            "overload_setting_a": overload_setting,
            "scpd_rated_current_a": scpd_rated,
            "installation_fault_current_max_ka": (
                installation_fault_level
            ),
            "declared_coordination_fault_level_ka": (
                declared_fault_level
            ),
        },
        "checks": checks,
        "failed_checks": failed_checks,
        "missing_data": [],
        "decision_policy": (
            "A declared Type 1 or Type 2 combination remains "
            "review-required until the referenced manufacturer "
            "coordination evidence is authenticated. The "
            "platform does not extrapolate to another contactor, "
            "overload device or SCPD."
        ),
    }



def _transformer_protection_assessment(
    *,
    application: dict,
    current_type: str,
    design_current_a: float,
    fault_current_max_ka: float | None,
    instantaneous_pickup_a: float | None,
    transformer_protection_evidence_complete: bool,
    transformer_reference: str | None,
    transformer_rated_power_kva: float | None,
    transformer_primary_voltage_v: float | None,
    transformer_secondary_voltage_v: float | None,
    transformer_vector_group: str | None,
    transformer_impedance_percent: float | None,
    transformer_inrush_multiplier: float | None,
    transformer_inrush_duration_ms: float | None,
    transformer_protection_evidence_reference: str | None,
    transformer_protection_fault_level_ka: float | None,
) -> dict:
    contract_version = (
        "BLOCK4_TRANSFORMER_PROTECTION_EVIDENCE_V1"
    )

    if application.get("code") != "TRANSFORMER":
        return {
            "status": "NOT_APPLICABLE",
            "contract_version": contract_version,
            "required_standard": "IEC 60076-5 / IEC 60076-8",
            "missing_data": [],
            "decision_policy": (
                "Transformer protection evidence is assessed "
                "only for transformer load profiles."
            ),
        }

    required = {
        "transformer_reference": transformer_reference,
        "transformer_rated_power_kva": (
            transformer_rated_power_kva
        ),
        "transformer_primary_voltage_v": (
            transformer_primary_voltage_v
        ),
        "transformer_secondary_voltage_v": (
            transformer_secondary_voltage_v
        ),
        "transformer_vector_group": (
            transformer_vector_group
        ),
        "transformer_impedance_percent": (
            transformer_impedance_percent
        ),
        "transformer_inrush_multiplier": (
            transformer_inrush_multiplier
        ),
        "transformer_inrush_duration_ms": (
            transformer_inrush_duration_ms
        ),
        "transformer_protection_evidence_reference": (
            transformer_protection_evidence_reference
        ),
        "transformer_protection_fault_level_ka": (
            transformer_protection_fault_level_ka
        ),
    }
    missing_data = [
        name
        for name, value in required.items()
        if value is None or (
            isinstance(value, str)
            and not value.strip()
        )
    ]

    if (
        not transformer_protection_evidence_complete
        or missing_data
    ):
        return {
            "status": (
                "MANUFACTURER_TRANSFORMER_DATA_REQUIRED"
            ),
            "contract_version": contract_version,
            "required_standard": "IEC 60076-5 / IEC 60076-8",
            "transformer_inrush_not_claimed": True,
            "missing_data": missing_data or [
                "transformer_protection_evidence_complete"
            ],
            "decision_policy": (
                "No transformer protection conclusion is "
                "issued without the exact transformer data, "
                "inrush envelope and manufacturer protection "
                "evidence."
            ),
        }

    primary_voltage = _positive(
        transformer_primary_voltage_v
    )
    secondary_voltage = _positive(
        transformer_secondary_voltage_v
    )
    rated_power = _positive(
        transformer_rated_power_kva
    )
    impedance = _positive(
        transformer_impedance_percent
    )
    inrush_multiplier = _positive(
        transformer_inrush_multiplier
    )
    inrush_duration = _positive(
        transformer_inrush_duration_ms
    )
    installation_fault_level = _positive(
        fault_current_max_ka
    )
    declared_fault_level = _positive(
        transformer_protection_fault_level_ka
    )
    instantaneous_pickup = _positive(
        instantaneous_pickup_a
    )
    design_current = _positive(design_current_a)
    inrush_peak_a = (
        None
        if (
            inrush_multiplier is None
            or design_current is None
        )
        else design_current * inrush_multiplier
    )

    checks = {
        "exact_references_present": all(
            bool(str(value or "").strip())
            for value in (
                transformer_reference,
                transformer_vector_group,
                transformer_protection_evidence_reference,
            )
        ),
        "rated_power_positive": rated_power is not None,
        "primary_and_secondary_voltages_positive": (
            primary_voltage is not None
            and secondary_voltage is not None
        ),
        "voltage_ratio_declared": (
            primary_voltage is not None
            and secondary_voltage is not None
            and primary_voltage != secondary_voltage
        ),
        "impedance_in_engineering_range": (
            impedance is not None
            and 0 < impedance <= 25
        ),
        "inrush_envelope_declared": (
            inrush_multiplier is not None
            and inrush_duration is not None
        ),
        "declared_fault_level_covers_installation": (
            declared_fault_level is not None
            and installation_fault_level is not None
            and declared_fault_level
            >= installation_fault_level
        ),
        "instantaneous_pickup_above_inrush_when_declared": (
            None
            if instantaneous_pickup is None
            else (
                inrush_peak_a is not None
                and instantaneous_pickup > inrush_peak_a
            )
        ),
        "ac_application": (
            str(current_type or "").upper() == "AC"
        ),
    }

    failed_checks = [
        name
        for name, value in checks.items()
        if value is False
    ]
    status = (
        "NON_COMPLIANT"
        if failed_checks
        else DECLARED_EVIDENCE_REVIEW_STATUS
    )

    return {
        "status": status,
        "contract_version": contract_version,
        "required_standard": "IEC 60076-5 / IEC 60076-8",
        "references": {
            "transformer": str(
                transformer_reference or ""
            ).strip() or None,
            "vector_group": str(
                transformer_vector_group or ""
            ).strip() or None,
            "protection_evidence": str(
                transformer_protection_evidence_reference
                or ""
            ).strip() or None,
        },
        "ratings": {
            "rated_power_kva": rated_power,
            "primary_voltage_v": primary_voltage,
            "secondary_voltage_v": secondary_voltage,
            "impedance_percent": impedance,
            "installation_fault_current_max_ka": (
                installation_fault_level
            ),
            "declared_protection_fault_level_ka": (
                declared_fault_level
            ),
        },
        "inrush_envelope": {
            "multiplier": inrush_multiplier,
            "duration_ms": inrush_duration,
            "calculated_peak_a": (
                None
                if inrush_peak_a is None
                else round(inrush_peak_a, 3)
            ),
            "instantaneous_pickup_a": (
                instantaneous_pickup
            ),
        },
        "checks": checks,
        "failed_checks": failed_checks,
        "missing_data": [],
        "decision_policy": (
            "The platform checks internal consistency of the "
            "declared transformer data only. Manufacturer "
            "evidence remains review-required and no inrush or "
            "short-circuit envelope is extrapolated."
        ),
    }


def _generator_source_protection_assessment(
    *,
    source_type: str,
    current_type: str,
    voltage_v: float,
    fault_current_max_ka: float | None,
    fault_current_min_ka: float | None,
    design_fault_duration_s: float,
    generator_protection_evidence_complete: bool,
    generator_reference: str | None,
    generator_rated_power_kva: float | None,
    generator_rated_voltage_v: float | None,
    generator_subtransient_fault_current_ka: float | None,
    generator_subtransient_duration_ms: float | None,
    generator_transient_fault_current_ka: float | None,
    generator_transient_duration_ms: float | None,
    generator_steady_fault_current_ka: float | None,
    generator_decrement_curve_reference: str | None,
    generator_protection_evidence_reference: str | None,
    generator_protection_fault_level_ka: float | None,
    generator_declared_clearing_time_s: float | None,
) -> dict:
    contract_version = (
        "BLOCK4_GENERATOR_SOURCE_PROTECTION_EVIDENCE_V1"
    )
    source = _normalized(source_type)
    is_generator = any(
        token in source
        for token in (
            "generator",
            "genset",
            "groupe",
            "alternateur",
        )
    )

    if not is_generator:
        return {
            "status": "NOT_APPLICABLE",
            "contract_version": contract_version,
            "required_standard": (
                "IEC 60034-1 / manufacturer decrement curve"
            ),
            "missing_data": [],
            "decision_policy": (
                "Generator source evidence is assessed only "
                "for a declared rotating-generator source."
            ),
        }

    required = {
        "fault_current_min_ka": fault_current_min_ka,
        "generator_reference": generator_reference,
        "generator_rated_power_kva": (
            generator_rated_power_kva
        ),
        "generator_rated_voltage_v": (
            generator_rated_voltage_v
        ),
        "generator_subtransient_fault_current_ka": (
            generator_subtransient_fault_current_ka
        ),
        "generator_subtransient_duration_ms": (
            generator_subtransient_duration_ms
        ),
        "generator_transient_fault_current_ka": (
            generator_transient_fault_current_ka
        ),
        "generator_transient_duration_ms": (
            generator_transient_duration_ms
        ),
        "generator_steady_fault_current_ka": (
            generator_steady_fault_current_ka
        ),
        "generator_decrement_curve_reference": (
            generator_decrement_curve_reference
        ),
        "generator_protection_evidence_reference": (
            generator_protection_evidence_reference
        ),
        "generator_protection_fault_level_ka": (
            generator_protection_fault_level_ka
        ),
        "generator_declared_clearing_time_s": (
            generator_declared_clearing_time_s
        ),
    }
    missing_data = [
        name
        for name, value in required.items()
        if value is None or (
            isinstance(value, str)
            and not value.strip()
        )
    ]

    if (
        not generator_protection_evidence_complete
        or missing_data
    ):
        return {
            "status": "MANUFACTURER_GENERATOR_DATA_REQUIRED",
            "contract_version": contract_version,
            "required_standard": (
                "IEC 60034-1 / manufacturer decrement curve"
            ),
            "source_envelope_not_claimed": True,
            "missing_data": missing_data or [
                "generator_protection_evidence_complete"
            ],
            "decision_policy": (
                "No generator-source protection conclusion is "
                "issued without the exact generator reference, "
                "decrement curve, fault-current envelope and "
                "manufacturer protection evidence."
            ),
        }

    installation_voltage = _positive(voltage_v)
    installation_fault_max = _positive(
        fault_current_max_ka
    )
    installation_fault_min = _positive(
        fault_current_min_ka
    )
    design_duration = _positive(
        design_fault_duration_s
    )
    rated_power = _positive(
        generator_rated_power_kva
    )
    rated_voltage = _positive(
        generator_rated_voltage_v
    )
    subtransient_current = _positive(
        generator_subtransient_fault_current_ka
    )
    subtransient_duration = _positive(
        generator_subtransient_duration_ms
    )
    transient_current = _positive(
        generator_transient_fault_current_ka
    )
    transient_duration = _positive(
        generator_transient_duration_ms
    )
    steady_current = _positive(
        generator_steady_fault_current_ka
    )
    declared_fault_level = _positive(
        generator_protection_fault_level_ka
    )
    declared_clearing_time = _positive(
        generator_declared_clearing_time_s
    )

    voltage_tolerance_ok = (
        rated_voltage is not None
        and installation_voltage is not None
        and abs(rated_voltage - installation_voltage)
        <= 0.05 * installation_voltage
    )

    checks = {
        "exact_references_present": all(
            bool(str(value or "").strip())
            for value in (
                generator_reference,
                generator_decrement_curve_reference,
                generator_protection_evidence_reference,
            )
        ),
        "ac_application": (
            str(current_type or "").upper() == "AC"
        ),
        "rated_power_positive": rated_power is not None,
        "rated_voltage_matches_installation": (
            voltage_tolerance_ok
        ),
        "fault_current_envelope_ordered": (
            subtransient_current is not None
            and transient_current is not None
            and steady_current is not None
            and subtransient_current
            >= transient_current
            >= steady_current
        ),
        "decrement_durations_ordered": (
            subtransient_duration is not None
            and transient_duration is not None
            and subtransient_duration
            < transient_duration
        ),
        "subtransient_current_covers_installation_max": (
            subtransient_current is not None
            and installation_fault_max is not None
            and subtransient_current
            >= installation_fault_max
        ),
        "steady_current_covers_installation_min": (
            steady_current is not None
            and installation_fault_min is not None
            and steady_current
            >= installation_fault_min
        ),
        "declared_fault_level_covers_installation": (
            declared_fault_level is not None
            and installation_fault_max is not None
            and declared_fault_level
            >= installation_fault_max
        ),
        "declared_clearing_time_within_design": (
            declared_clearing_time is not None
            and design_duration is not None
            and declared_clearing_time
            <= design_duration
        ),
    }

    failed_checks = [
        name
        for name, value in checks.items()
        if value is False
    ]
    status = (
        "NON_COMPLIANT"
        if failed_checks
        else DECLARED_EVIDENCE_REVIEW_STATUS
    )

    return {
        "status": status,
        "contract_version": contract_version,
        "required_standard": (
            "IEC 60034-1 / manufacturer decrement curve"
        ),
        "references": {
            "generator": str(
                generator_reference or ""
            ).strip() or None,
            "decrement_curve": str(
                generator_decrement_curve_reference or ""
            ).strip() or None,
            "protection_evidence": str(
                generator_protection_evidence_reference or ""
            ).strip() or None,
        },
        "ratings": {
            "rated_power_kva": rated_power,
            "rated_voltage_v": rated_voltage,
            "installation_voltage_v": (
                installation_voltage
            ),
            "installation_fault_current_max_ka": (
                installation_fault_max
            ),
            "installation_fault_current_min_ka": (
                installation_fault_min
            ),
            "declared_protection_fault_level_ka": (
                declared_fault_level
            ),
            "design_fault_duration_s": design_duration,
            "declared_clearing_time_s": (
                declared_clearing_time
            ),
        },
        "fault_current_envelope": {
            "subtransient_current_ka": (
                subtransient_current
            ),
            "subtransient_duration_ms": (
                subtransient_duration
            ),
            "transient_current_ka": transient_current,
            "transient_duration_ms": transient_duration,
            "steady_fault_current_ka": steady_current,
        },
        "checks": checks,
        "failed_checks": failed_checks,
        "missing_data": [],
        "decision_policy": (
            "The platform checks internal consistency of the "
            "declared generator data only. The decrement curve "
            "and manufacturer evidence remain review-required "
            "and are not extrapolated to another generator."
        ),
    }


def _power_electronic_source_protection_assessment(
    *,
    source_type: str,
    current_type: str,
    voltage_v: float,
    fault_current_max_ka: float | None,
    fault_current_min_ka: float | None,
    design_fault_duration_s: float,
    power_electronic_source_evidence_complete: bool,
    power_electronic_source_reference: str | None,
    power_electronic_source_topology: str,
    power_electronic_rated_power_kva: float | None,
    power_electronic_rated_voltage_v: float | None,
    power_electronic_current_limit_a: float | None,
    power_electronic_current_limit_duration_ms: float | None,
    power_electronic_protection_trip_current_a: float | None,
    power_electronic_bypass_available: bool,
    power_electronic_bypass_fault_level_ka: float | None,
    power_electronic_bypass_protection_reference: str | None,
    power_electronic_protection_evidence_reference: str | None,
    power_electronic_declared_clearing_time_s: float | None,
) -> dict:
    contract_version = (
        POWER_ELECTRONIC_SOURCE_CONTRACT_VERSION
    )
    source = _normalized(source_type)
    is_power_electronic = any(
        token in source
        for token in (
            "ups",
            "inverter",
            "onduleur",
            "converter",
            "convertisseur",
            "rectifier",
            "redresseur",
        )
    )

    if not is_power_electronic:
        return {
            "status": "NOT_APPLICABLE",
            "contract_version": contract_version,
            "required_standard": (
                "IEC 62040 series / IEC 62477-1"
            ),
            "missing_data": [],
            "decision_policy": (
                "Power-electronic source evidence is assessed "
                "only for a declared UPS, inverter, converter "
                "or rectifier source."
            ),
        }

    required = {
        "fault_current_min_ka": fault_current_min_ka,
        "power_electronic_source_reference": (
            power_electronic_source_reference
        ),
        "power_electronic_source_topology": (
            None
            if str(power_electronic_source_topology).upper()
            == "NONE"
            else power_electronic_source_topology
        ),
        "power_electronic_rated_power_kva": (
            power_electronic_rated_power_kva
        ),
        "power_electronic_rated_voltage_v": (
            power_electronic_rated_voltage_v
        ),
        "power_electronic_current_limit_a": (
            power_electronic_current_limit_a
        ),
        "power_electronic_current_limit_duration_ms": (
            power_electronic_current_limit_duration_ms
        ),
        "power_electronic_protection_trip_current_a": (
            power_electronic_protection_trip_current_a
        ),
        "power_electronic_protection_evidence_reference": (
            power_electronic_protection_evidence_reference
        ),
        "power_electronic_declared_clearing_time_s": (
            power_electronic_declared_clearing_time_s
        ),
    }

    if power_electronic_bypass_available:
        required.update(
            {
                "power_electronic_bypass_fault_level_ka": (
                    power_electronic_bypass_fault_level_ka
                ),
                "power_electronic_bypass_protection_reference": (
                    power_electronic_bypass_protection_reference
                ),
            }
        )

    missing_data = [
        name
        for name, value in required.items()
        if value is None
        or (
            isinstance(value, str)
            and not value.strip()
        )
    ]

    if (
        not power_electronic_source_evidence_complete
        or missing_data
    ):
        return {
            "status": (
                "MANUFACTURER_POWER_ELECTRONIC_DATA_REQUIRED"
            ),
            "contract_version": contract_version,
            "required_standard": (
                "IEC 62040 series / IEC 62477-1"
            ),
            "source_envelope_not_claimed": True,
            "missing_data": missing_data or [
                "power_electronic_source_evidence_complete"
            ],
            "decision_policy": (
                "No UPS or converter-source protection "
                "conclusion is issued without the exact source "
                "reference, current-limit envelope, trip "
                "threshold, bypass scenario and manufacturer "
                "protection evidence."
            ),
        }

    installation_voltage = _positive(voltage_v)
    installation_fault_max = _positive(
        fault_current_max_ka
    )
    installation_fault_min = _positive(
        fault_current_min_ka
    )
    design_duration = _positive(
        design_fault_duration_s
    )
    rated_power = _positive(
        power_electronic_rated_power_kva
    )
    rated_voltage = _positive(
        power_electronic_rated_voltage_v
    )
    current_limit = _positive(
        power_electronic_current_limit_a
    )
    current_limit_duration = _positive(
        power_electronic_current_limit_duration_ms
    )
    protection_trip_current = _positive(
        power_electronic_protection_trip_current_a
    )
    bypass_fault_level = _positive(
        power_electronic_bypass_fault_level_ka
    )
    declared_clearing_time = _positive(
        power_electronic_declared_clearing_time_s
    )
    topology = str(
        power_electronic_source_topology or "NONE"
    ).upper()
    declared_current_type = str(
        current_type or ""
    ).upper()

    ac_topologies = {
        "ONLINE_DOUBLE_CONVERSION",
        "LINE_INTERACTIVE",
        "STATIC_INVERTER",
    }
    topology_matches_current_type = (
        declared_current_type == "AC"
        if topology in ac_topologies
        else (
            declared_current_type == "DC"
            if topology == "RECTIFIER_DC"
            else topology == "MANUFACTURER_SPECIFIED"
        )
    )

    voltage_tolerance_ok = (
        rated_voltage is not None
        and installation_voltage is not None
        and abs(rated_voltage - installation_voltage)
        <= 0.05 * installation_voltage
    )

    minimum_fault_current_a = (
        None
        if installation_fault_min is None
        else installation_fault_min * 1000.0
    )
    clearing_time_ms = (
        None
        if declared_clearing_time is None
        else declared_clearing_time * 1000.0
    )

    bypass_evidence_coherent = (
        (
            bypass_fault_level is not None
            and installation_fault_max is not None
            and bypass_fault_level
            >= installation_fault_max
            and bool(
                str(
                    power_electronic_bypass_protection_reference
                    or ""
                ).strip()
            )
        )
        if power_electronic_bypass_available
        else (
            power_electronic_bypass_fault_level_ka is None
            and not str(
                power_electronic_bypass_protection_reference
                or ""
            ).strip()
        )
    )

    checks = {
        "exact_references_present": all(
            bool(str(value or "").strip())
            for value in (
                power_electronic_source_reference,
                power_electronic_protection_evidence_reference,
            )
        ),
        "topology_declared": topology != "NONE",
        "topology_matches_current_type": (
            topology_matches_current_type
        ),
        "rated_power_positive": rated_power is not None,
        "rated_voltage_matches_installation": (
            voltage_tolerance_ok
        ),
        "current_limit_envelope_declared": (
            current_limit is not None
            and current_limit_duration is not None
        ),
        "current_limit_covers_installation_minimum": (
            current_limit is not None
            and minimum_fault_current_a is not None
            and current_limit >= minimum_fault_current_a
        ),
        "current_limit_reaches_protection_trip_threshold": (
            current_limit is not None
            and protection_trip_current is not None
            and current_limit >= protection_trip_current
        ),
        "current_limit_duration_supports_clearing": (
            current_limit_duration is not None
            and clearing_time_ms is not None
            and current_limit_duration >= clearing_time_ms
        ),
        "declared_clearing_time_within_design": (
            declared_clearing_time is not None
            and design_duration is not None
            and declared_clearing_time
            <= design_duration
        ),
        "bypass_evidence_coherent": (
            bypass_evidence_coherent
        ),
    }

    failed_checks = [
        name
        for name, value in checks.items()
        if value is False
    ]
    status = (
        "NON_COMPLIANT"
        if failed_checks
        else DECLARED_EVIDENCE_REVIEW_STATUS
    )

    return {
        "status": status,
        "contract_version": contract_version,
        "required_standard": (
            "IEC 62040 series / IEC 62477-1"
        ),
        "references": {
            "source": str(
                power_electronic_source_reference or ""
            ).strip() or None,
            "protection_evidence": str(
                power_electronic_protection_evidence_reference
                or ""
            ).strip() or None,
            "bypass_protection": str(
                power_electronic_bypass_protection_reference
                or ""
            ).strip() or None,
        },
        "source_profile": {
            "topology": topology,
            "current_type": declared_current_type,
            "rated_power_kva": rated_power,
            "rated_voltage_v": rated_voltage,
            "installation_voltage_v": (
                installation_voltage
            ),
        },
        "inverter_mode": {
            "installation_fault_current_min_ka": (
                installation_fault_min
            ),
            "current_limit_a": current_limit,
            "current_limit_duration_ms": (
                current_limit_duration
            ),
            "protection_trip_current_a": (
                protection_trip_current
            ),
            "declared_clearing_time_s": (
                declared_clearing_time
            ),
            "design_fault_duration_s": design_duration,
        },
        "bypass_mode": {
            "available": bool(
                power_electronic_bypass_available
            ),
            "installation_fault_current_max_ka": (
                installation_fault_max
            ),
            "declared_fault_level_ka": (
                bypass_fault_level
            ),
        },
        "checks": checks,
        "failed_checks": failed_checks,
        "missing_data": [],
        "decision_policy": (
            "The platform checks internal consistency of the "
            "declared UPS or converter data only. Current-limit, "
            "bypass and manufacturer evidence remain "
            "review-required and are not extrapolated."
        ),
    }


def _coverage_summary(assessments: dict) -> dict:
    verified = []
    pending = []
    not_applicable = []

    verified_statuses = {
        "VERIFIED",
        "REFERENCE_FAULT_PROOF_AVAILABLE",
        "NO_SPECIAL_NEUTRAL_ALERT_FROM_THDI",
        "NO_NEUTRAL_DECLARED",
        "STANDARD_SOURCE_MODEL",
        "DC_APPLICATION_DATA_AVAILABLE",
        "WITHIN_MODELED_LV_SCOPE",
        "STANDARD_SERVICE_CONTEXT",
    }

    for name, assessment in assessments.items():
        status = str((assessment or {}).get("status") or "")

        if status == "NOT_APPLICABLE":
            not_applicable.append(name)
        elif status in verified_statuses:
            verified.append(name)
        else:
            pending.append(name)

    applicable_total = len(verified) + len(pending)

    return {
        "verified_functions": verified,
        "not_applicable_functions": not_applicable,
        "pending_functions": pending,
        "verified_count": len(verified),
        "not_applicable_count": len(not_applicable),
        "applicable_count": applicable_total,
        "coverage_percent": (
            0
            if applicable_total == 0
            else round(100.0 * len(verified) / applicable_total, 1)
        ),
        "covered_functions": verified,
        "covered_count": len(verified),
        "total_count": applicable_total,
        "claim": "VERIFIED_FUNCTION_COVERAGE_NOT_PRODUCT_CERTIFICATION",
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
    motor_coordination_evidence_complete: bool = False,
    motor_coordination_type: str = "NONE",
    motor_contactor_reference: str | None = None,
    motor_contactor_utilization_category: str = "NONE",
    motor_contactor_operational_current_a: float | None = None,
    motor_overload_device_reference: str | None = None,
    motor_overload_setting_a: float | None = None,
    motor_scpd_reference: str | None = None,
    motor_scpd_rated_current_a: float | None = None,
    motor_coordination_evidence_reference: str | None = None,
    motor_coordination_fault_level_ka: float | None = None,
    transformer_protection_evidence_complete: bool = False,
    transformer_reference: str | None = None,
    transformer_rated_power_kva: float | None = None,
    transformer_primary_voltage_v: float | None = None,
    transformer_secondary_voltage_v: float | None = None,
    transformer_vector_group: str | None = None,
    transformer_impedance_percent: float | None = None,
    transformer_inrush_multiplier: float | None = None,
    transformer_inrush_duration_ms: float | None = None,
    transformer_protection_evidence_reference: str | None = None,
    transformer_protection_fault_level_ka: float | None = None,
    generator_protection_evidence_complete: bool = False,
    generator_reference: str | None = None,
    generator_rated_power_kva: float | None = None,
    generator_rated_voltage_v: float | None = None,
    generator_subtransient_fault_current_ka: float | None = None,
    generator_subtransient_duration_ms: float | None = None,
    generator_transient_fault_current_ka: float | None = None,
    generator_transient_duration_ms: float | None = None,
    generator_steady_fault_current_ka: float | None = None,
    generator_decrement_curve_reference: str | None = None,
    generator_protection_evidence_reference: str | None = None,
    generator_protection_fault_level_ka: float | None = None,
    generator_declared_clearing_time_s: float | None = None,
    power_electronic_source_evidence_complete: bool = False,
    power_electronic_source_reference: str | None = None,
    power_electronic_source_topology: str = "NONE",
    power_electronic_rated_power_kva: float | None = None,
    power_electronic_rated_voltage_v: float | None = None,
    power_electronic_current_limit_a: float | None = None,
    power_electronic_current_limit_duration_ms: float | None = None,
    power_electronic_protection_trip_current_a: float | None = None,
    power_electronic_bypass_available: bool = False,
    power_electronic_bypass_fault_level_ka: float | None = None,
    power_electronic_bypass_protection_reference: str | None = None,
    power_electronic_protection_evidence_reference: str | None = None,
    power_electronic_declared_clearing_time_s: float | None = None,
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
    residual_current_protection_present: bool = False,
    residual_current_settings_complete: bool = False,
    residual_current_device_type: str = "NONE",
    residual_operating_current_ma: float | None = None,
    residual_device_reference: str | None = None,
    residual_evidence_reference: str | None = None,
    residual_declared_operating_time_s: float | None = None,
    touch_voltage_limit_v: float = 50.0,
    manufacturer_product_reference: str | None = None,
    trip_unit_settings_complete: bool | None = None,
    trip_unit_model_reference: str | None = None,
    trip_curve_evidence_reference: str | None = None,
    trip_function_profile: str = "NONE",
    long_time_pickup_a: float | None = None,
    long_time_delay_s: float | None = None,
    short_time_pickup_a: float | None = None,
    short_time_delay_s: float | None = None,
    instantaneous_pickup_a: float | None = None,
    ground_fault_pickup_a: float | None = None,
    ground_fault_delay_s: float | None = None,
    declared_max_clearing_time_s: float | None = None,
    upstream_protection_reference: str | None = None,
    upstream_protection_settings_complete: bool | None = None,
    upstream_rated_current_a: float | None = None,
    selectivity_evidence_type: str = "NONE",
    selectivity_evidence_reference: str | None = None,
    selectivity_limit_ka: float | None = None,
    backup_cascading_evidence_reference: str | None = None,
    backup_cascading_limit_ka: float | None = None,
    fault_current_max_source: str | None = None,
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
        "traceability": _traceability_payload(
            fault_current_max_source=fault_current_max_source,
            fault_current_min_source=fault_current_min_source,
        ),
    }

    if missing:
        incomplete_result = {
            **base,
            "overall_status": "INSUFFICIENT_DATA",
            "decision": _canonical_decision(
                "INSUFFICIENT_DATA"
            ),
            "missing_data": missing,
            "selection": None,
            "curve_analysis": None,
            "selection_reasons": [],
            "functional_assessments": {},
            "coverage_summary": {
                "covered_count": 0,
                "total_count": 0,
                "coverage_percent": 0,
                "pending_functions": [],
                "covered_functions": [],
            },
        }
        incomplete_result[
            "engineering_qualification"
        ] = build_protection_engineering_qualification(
            incomplete_result
        )
        return incomplete_result

    protection_type = str(protection.get("protection_type") or "").upper()
    curve_analysis = None
    adjustable_settings = None

    trip_unit_settings = _trip_unit_settings_assessment(
        protection_type=protection_type,
        manufacturer_product_reference=(
            manufacturer_product_reference
        ),
        trip_unit_model_reference=(
            trip_unit_model_reference
        ),
        trip_curve_evidence_reference=(
            trip_curve_evidence_reference
        ),
        trip_unit_settings_complete=(
            trip_unit_settings_complete
        ),
        trip_function_profile=trip_function_profile,
        long_time_pickup_a=long_time_pickup_a,
        long_time_delay_s=long_time_delay_s,
        short_time_pickup_a=short_time_pickup_a,
        short_time_delay_s=short_time_delay_s,
        instantaneous_pickup_a=instantaneous_pickup_a,
        ground_fault_pickup_a=ground_fault_pickup_a,
        ground_fault_delay_s=ground_fault_delay_s,
        declared_max_clearing_time_s=(
            declared_max_clearing_time_s
        ),
        design_current_a=float(design_current_a),
        rated_current_a=float(rated),
        corrected_ampacity_a=float(
            corrected_ampacity_a
        ),
        fault_current_min_ka=icc_min,
        design_fault_duration_s=float(duration),
        inrush_current_multiplier=inrush,
    )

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

        trip_status = str(
            trip_unit_settings.get("status")
            or "MANUFACTURER_DATA_REQUIRED"
        )

        if trip_status == DECLARED_EVIDENCE_REVIEW_STATUS:
            reason = (
                "Les réglages Ir/Isd/Ii et le temps maximal "
                "de coupure déclarés sont cohérents avec Ib, "
                "In, Iz et Icc min. La preuve TCC exacte reste "
                "attachée à la référence constructeur."
            )
            selection_status = trip_status
            selection_missing = []
        elif trip_status == "NON_COMPLIANT":
            reason = (
                "Au moins un réglage déclaré du déclencheur "
                "est incompatible avec les contraintes du "
                "circuit."
            )
            selection_status = "NON_COMPLIANT"
            selection_missing = []
        else:
            reason = (
                "Appareil à déclencheur réglable : les "
                "contraintes préliminaires sont disponibles, "
                "mais la validation exige les réglages et la "
                "preuve TCC exacts."
            )
            selection_status = trip_status
            selection_missing = list(
                trip_unit_settings.get(
                    "missing_data",
                    [],
                )
            )

        selection = {
            "status": selection_status,
            "standard": "IEC/EN 60947-2",
            "curve": None,
            "curve_image": None,
            "product_family_reference": (
                trip_unit_model_reference
            ),
            "missing_data": selection_missing,
            "reasons": [reason],
            "setting_constraints": adjustable_settings,
            "trip_unit_settings_evidence": (
                trip_unit_settings
            ),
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
    residual_current = _residual_current_assessment(
        application=application,
        current_type=current_type,
        earthing_system=earthing_system,
        earth_electrode_resistance_ohm=(
            earth_electrode_resistance_ohm
        ),
        residual_current_protection_present=(
            residual_current_protection_present
        ),
        residual_current_settings_complete=(
            residual_current_settings_complete
        ),
        residual_current_device_type=(
            residual_current_device_type
        ),
        residual_operating_current_ma=(
            residual_operating_current_ma
        ),
        residual_device_reference=(
            residual_device_reference
        ),
        residual_evidence_reference=(
            residual_evidence_reference
        ),
        residual_declared_operating_time_s=(
            residual_declared_operating_time_s
        ),
        design_fault_duration_s=float(duration),
        touch_voltage_limit_v=touch_voltage_limit_v,
    )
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
        downstream_rated_current_a=rated,
        upstream_rated_current_a=upstream_rated_current_a,
        fault_current_max_ka=icc_max,
        selectivity_evidence_type=selectivity_evidence_type,
        selectivity_evidence_reference=selectivity_evidence_reference,
        selectivity_limit_ka=selectivity_limit_ka,
        backup_cascading_evidence_reference=(
            backup_cascading_evidence_reference
        ),
        backup_cascading_limit_ka=(
            backup_cascading_limit_ka
        ),
    )
    motor_coordination = _motor_coordination_assessment(
        application=application,
        current_type=current_type,
        design_current_a=float(design_current_a),
        fault_current_max_ka=icc_max,
        motor_starting_method=motor_starting_method,
        external_overload_protection=(
            external_overload_protection
        ),
        motor_coordination_evidence_complete=(
            motor_coordination_evidence_complete
        ),
        motor_coordination_type=(
            motor_coordination_type
        ),
        motor_contactor_reference=(
            motor_contactor_reference
        ),
        motor_contactor_utilization_category=(
            motor_contactor_utilization_category
        ),
        motor_contactor_operational_current_a=(
            motor_contactor_operational_current_a
        ),
        motor_overload_device_reference=(
            motor_overload_device_reference
        ),
        motor_overload_setting_a=(
            motor_overload_setting_a
        ),
        motor_scpd_reference=motor_scpd_reference,
        motor_scpd_rated_current_a=(
            motor_scpd_rated_current_a
        ),
        motor_coordination_evidence_reference=(
            motor_coordination_evidence_reference
        ),
        motor_coordination_fault_level_ka=(
            motor_coordination_fault_level_ka
        ),
    )
    transformer_protection = (
        _transformer_protection_assessment(
            application=application,
            current_type=current_type,
            design_current_a=float(design_current_a),
            fault_current_max_ka=icc_max,
            instantaneous_pickup_a=(
                instantaneous_pickup_a
            ),
            transformer_protection_evidence_complete=(
                transformer_protection_evidence_complete
            ),
            transformer_reference=transformer_reference,
            transformer_rated_power_kva=(
                transformer_rated_power_kva
            ),
            transformer_primary_voltage_v=(
                transformer_primary_voltage_v
            ),
            transformer_secondary_voltage_v=(
                transformer_secondary_voltage_v
            ),
            transformer_vector_group=(
                transformer_vector_group
            ),
            transformer_impedance_percent=(
                transformer_impedance_percent
            ),
            transformer_inrush_multiplier=(
                transformer_inrush_multiplier
            ),
            transformer_inrush_duration_ms=(
                transformer_inrush_duration_ms
            ),
            transformer_protection_evidence_reference=(
                transformer_protection_evidence_reference
            ),
            transformer_protection_fault_level_ka=(
                transformer_protection_fault_level_ka
            ),
        )
    )
    generator_protection = (
        _generator_source_protection_assessment(
            source_type=source_type,
            current_type=current_type,
            voltage_v=float(voltage_v),
            fault_current_max_ka=icc_max,
            fault_current_min_ka=icc_min,
            design_fault_duration_s=float(duration),
            generator_protection_evidence_complete=(
                generator_protection_evidence_complete
            ),
            generator_reference=generator_reference,
            generator_rated_power_kva=(
                generator_rated_power_kva
            ),
            generator_rated_voltage_v=(
                generator_rated_voltage_v
            ),
            generator_subtransient_fault_current_ka=(
                generator_subtransient_fault_current_ka
            ),
            generator_subtransient_duration_ms=(
                generator_subtransient_duration_ms
            ),
            generator_transient_fault_current_ka=(
                generator_transient_fault_current_ka
            ),
            generator_transient_duration_ms=(
                generator_transient_duration_ms
            ),
            generator_steady_fault_current_ka=(
                generator_steady_fault_current_ka
            ),
            generator_decrement_curve_reference=(
                generator_decrement_curve_reference
            ),
            generator_protection_evidence_reference=(
                generator_protection_evidence_reference
            ),
            generator_protection_fault_level_ka=(
                generator_protection_fault_level_ka
            ),
            generator_declared_clearing_time_s=(
                generator_declared_clearing_time_s
            ),
        )
    )

    power_electronic_source = (
        _power_electronic_source_protection_assessment(
            source_type=source_type,
            current_type=current_type,
            voltage_v=float(voltage_v),
            fault_current_max_ka=icc_max,
            fault_current_min_ka=icc_min,
            design_fault_duration_s=float(duration),
            power_electronic_source_evidence_complete=(
                power_electronic_source_evidence_complete
            ),
            power_electronic_source_reference=(
                power_electronic_source_reference
            ),
            power_electronic_source_topology=(
                power_electronic_source_topology
            ),
            power_electronic_rated_power_kva=(
                power_electronic_rated_power_kva
            ),
            power_electronic_rated_voltage_v=(
                power_electronic_rated_voltage_v
            ),
            power_electronic_current_limit_a=(
                power_electronic_current_limit_a
            ),
            power_electronic_current_limit_duration_ms=(
                power_electronic_current_limit_duration_ms
            ),
            power_electronic_protection_trip_current_a=(
                power_electronic_protection_trip_current_a
            ),
            power_electronic_bypass_available=(
                power_electronic_bypass_available
            ),
            power_electronic_bypass_fault_level_ka=(
                power_electronic_bypass_fault_level_ka
            ),
            power_electronic_bypass_protection_reference=(
                power_electronic_bypass_protection_reference
            ),
            power_electronic_protection_evidence_reference=(
                power_electronic_protection_evidence_reference
            ),
            power_electronic_declared_clearing_time_s=(
                power_electronic_declared_clearing_time_s
            ),
        )
    )

    if (
        source.get("source_class") == "ROTATING_GENERATOR"
        and generator_protection.get("status")
        == DECLARED_EVIDENCE_REVIEW_STATUS
    ):
        source = {
            **source,
            "status": (
                SOURCE_ENVELOPE_DECLARED_EVIDENCE_REVIEW_STATUS
            ),
            "evidence_contract": (
                "BLOCK4_GENERATOR_SOURCE_"
                "PROTECTION_EVIDENCE_V1"
            ),
        }

    if (
        source.get("source_class")
        == "POWER_ELECTRONIC_SOURCE"
        and power_electronic_source.get("status")
        == DECLARED_EVIDENCE_REVIEW_STATUS
    ):
        source = {
            **source,
            "status": (
                SOURCE_ENVELOPE_DECLARED_EVIDENCE_REVIEW_STATUS
            ),
            "evidence_contract": (
                "BLOCK4_POWER_ELECTRONIC_SOURCE_"
                "PROTECTION_EVIDENCE_V1"
            ),
        }

    functional_assessments = {
        "overload": result.get("overload_check", {}),
        "breaking_capacity": result.get("breaking_capacity_check", {}),
        "magnetic_or_short_time_trip": curve_analysis or adjustable_settings or {"status": "NOT_ASSESSED"},
        "trip_unit_settings": trip_unit_settings,
        "earth_fault": earth_fault,
        "residual_current": residual_current,
        "neutral_harmonics": neutral_harmonics,
        "source_behaviour": source,
        "voltage_frequency_scope": voltage_frequency_scope,
        "service_context": service_context,
        "dc_application": dc,
        "motor_coordination": motor_coordination,
        "transformer_protection": transformer_protection,
        "generator_protection": generator_protection,
        "power_electronic_source": power_electronic_source,
        "selectivity_and_backup": coordination,
    }
    coverage = _coverage_summary(functional_assessments)

    required_data = list(result.get("missing_data", []))
    for assessment in functional_assessments.values():
        required_data.extend((assessment or {}).get("missing_data", []))
    required_data = list(dict.fromkeys(item for item in required_data if item))

    overall = result["overall_status"]
    if overall != "NON_COMPLIANT":
        residual_status = str(
            residual_current.get("status") or ""
        )
        normalized_earthing = (
            _normalized(earthing_system)
            .replace("_", "-")
            .upper()
        )

        motor_status = str(
            motor_coordination.get("status") or ""
        )
        transformer_status = str(
            transformer_protection.get("status") or ""
        )
        generator_status = str(
            generator_protection.get("status") or ""
        )
        power_electronic_status = str(
            power_electronic_source.get("status") or ""
        )
        source_is_generator = (
            source.get("source_class")
            == "ROTATING_GENERATOR"
        )
        source_is_power_electronic = (
            source.get("source_class")
            == "POWER_ELECTRONIC_SOURCE"
        )

        if residual_status == "NON_COMPLIANT":
            overall = "NON_COMPLIANT"
        elif motor_status == "NON_COMPLIANT":
            overall = "NON_COMPLIANT"
        elif transformer_status == "NON_COMPLIANT":
            overall = "NON_COMPLIANT"
        elif generator_status == "NON_COMPLIANT":
            overall = "NON_COMPLIANT"
        elif power_electronic_status == "NON_COMPLIANT":
            overall = "NON_COMPLIANT"
        elif (
            normalized_earthing.startswith("TT")
            and residual_status
            != DECLARED_EVIDENCE_REVIEW_STATUS
        ):
            overall = "MANUFACTURER_DATA_REQUIRED"
        elif (
            application["code"] == "MOTOR"
            and motor_status
            != DECLARED_EVIDENCE_REVIEW_STATUS
        ):
            overall = "MANUFACTURER_DATA_REQUIRED"
        elif (
            application["code"] == "TRANSFORMER"
            and transformer_status
            != DECLARED_EVIDENCE_REVIEW_STATUS
        ):
            overall = "MANUFACTURER_DATA_REQUIRED"
        elif (
            source_is_generator
            and generator_status
            != DECLARED_EVIDENCE_REVIEW_STATUS
        ):
            overall = "MANUFACTURER_DATA_REQUIRED"
        elif (
            source_is_power_electronic
            and power_electronic_status
            != DECLARED_EVIDENCE_REVIEW_STATUS
        ):
            overall = "MANUFACTURER_DATA_REQUIRED"
        elif voltage_frequency_scope["status"] == "OUT_OF_MODELED_LV_SCOPE":
            overall = "ENGINEERING_REVIEW_REQUIRED"
        elif voltage_frequency_scope["status"] == "MANUFACTURER_FREQUENCY_CONFIRMATION_REQUIRED":
            overall = "MANUFACTURER_DATA_REQUIRED"
        elif str(current_type or "").upper() == "DC" and dc["status"] != "DC_APPLICATION_DATA_AVAILABLE":
            overall = "MANUFACTURER_DATA_REQUIRED"
        elif earth_fault["status"] in {"INSUFFICIENT_DATA", "ENGINEERING_REVIEW_REQUIRED", "INSULATION_MONITORING_AND_SECOND_FAULT_STUDY_REQUIRED", "DC_GROUND_FAULT_STUDY_REQUIRED"}:
            overall = "ENGINEERING_REVIEW_REQUIRED"
        elif source["status"] not in {
            "STANDARD_SOURCE_MODEL",
            SOURCE_ENVELOPE_DECLARED_EVIDENCE_REVIEW_STATUS,
        }:
            overall = "ENGINEERING_REVIEW_REQUIRED"
        elif neutral_harmonics.get("neutral_review_required"):
            overall = "ENGINEERING_REVIEW_REQUIRED"
        elif service_context["status"] == "ENGINEERING_REVIEW_REQUIRED":
            overall = "ENGINEERING_REVIEW_REQUIRED"

    declared_evidence_review_required = any(
        _declared_evidence_requires_review(
            (assessment or {}).get("status")
        )
        for assessment in functional_assessments.values()
        if isinstance(assessment, dict)
    )
    if (
        declared_evidence_review_required
        and overall
        not in {
            "NON_COMPLIANT",
            "INSUFFICIENT_DATA",
            "MANUFACTURER_DATA_REQUIRED",
        }
    ):
        overall = "ENGINEERING_REVIEW_REQUIRED"

    final_result = {
        **result,
        "overall_status": overall,
        "decision": _canonical_decision(overall),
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
            "IEC 60076-5",
            "IEC 60076-8",
            "IEC 62040 series",
            "IEC 62477-1",
            "IEC 61008-1",
            "IEC 61009-1",
            "IEC 62423",
        ],
    }
    final_result[
        "engineering_qualification"
    ] = build_protection_engineering_qualification(
        final_result
    )
    return final_result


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
    i2_current = (
        None
        if i2_multiple is None
        else float(i2_multiple) * rated
    )
    ib_in_iz_ok = (
        design_current_a
        <= rated
        <= corrected_ampacity_a
    )
    i2_ok = (
        None
        if i2_current is None
        else i2_current
        <= 1.45 * corrected_ampacity_a
    )

    if ib_in_iz_ok is False or i2_ok is False:
        overload_status = "NON_COMPLIANT"
    elif i2_ok is None:
        overload_status = "MANUFACTURER_DATA_REQUIRED"
    else:
        overload_status = "VERIFIED"

    overload_check = {
        "status": overload_status,
        "ib_a": round(design_current_a, 3),
        "in_a": round(rated, 3),
        "iz_a": round(corrected_ampacity_a, 3),
        "ib_le_in_le_iz": ib_in_iz_ok,
        "i2_a": (
            None
            if i2_current is None
            else round(i2_current, 3)
        ),
        "i2_le_1_45_iz": i2_ok,
    }

    basic_compliance = protection.get("compliant") is not False
    checks = [basic_compliance, overload_check["ib_le_in_le_iz"]]
    if overload_check["i2_le_1_45_iz"] is not None:
        checks.append(overload_check["i2_le_1_45_iz"])
    if selection.get("status") == "NON_COMPLIANT":
        checks.append(False)
    if selection.get("curve") == "MA":
        checks.append(external_overload_protection is True)
    if curve_analysis is not None and curve_analysis["status"] == "MAGNETIC_TRIP_NOT_GUARANTEED":
        checks.append(False)

    breaking_available = protection.get("breaking_capacity_ka")
    breaking_check = protection.get("icu_ge_ik")

    if breaking_check is True:
        breaking_status = "VERIFIED"
    elif breaking_check is False:
        breaking_status = "NON_COMPLIANT"
        checks.append(False)
    else:
        breaking_status = "MANUFACTURER_DATA_REQUIRED"

    breaking_capacity_check = {
        "status": breaking_status,
        "designation": "Icn" if selection.get("profile_key") == "iec60898_ac" else "Icu/Ics",
        "required_ka": base["fault_currents"]["fault_current_max_ka"],
        "available_ka": breaking_available,
        "compliant": breaking_check,
    }

    if any(value is False for value in checks):
        overall = "NON_COMPLIANT"
    elif overload_check["status"] == (
        "MANUFACTURER_DATA_REQUIRED"
    ):
        overall = "MANUFACTURER_DATA_REQUIRED"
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

# ---------------------------------------------------------------------------
# H1.9B - Harmonic data mode enforcement
# ---------------------------------------------------------------------------
try:
    from app.engineering.harmonics.harmonic_data_mode import (
        attach_harmonic_assessment as _h19b_attach_harmonic_assessment,
        prepare_harmonic_kwargs as _h19b_prepare_harmonic_kwargs,
    )

    if "_h19b_build_protection_engineering_result_core" not in globals():
        _h19b_build_protection_engineering_result_core = build_protection_engineering_result

        def build_protection_engineering_result(*args, harmonic_data_mode=None, **kwargs):
            prepared_kwargs, assessment = _h19b_prepare_harmonic_kwargs(
                kwargs,
                harmonic_data_mode,
            )
            import inspect as _h19b_inspect
            try:
                _h19b_sig = _h19b_inspect.signature(_h19b_build_protection_engineering_result_core)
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
            result = _h19b_build_protection_engineering_result_core(*args, **prepared_kwargs)
            return _h19b_attach_harmonic_assessment(result, assessment)

except Exception:
    # The original protection engine remains available if the optional H1.9B wrapper cannot load.
    pass
