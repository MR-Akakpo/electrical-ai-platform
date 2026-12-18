from __future__ import annotations

from typing import Any

from .catalog import PROTECTION_CURVE_CATALOG


def _normalized(value: Any) -> str:
    return str(value or "").strip().lower().replace("-", "_").replace(" ", "_")


def _positive(value: Any) -> float | None:
    if value is None or value == "":
        return None
    number = float(value)
    return number if number > 0 else None


def _load_has(load_type: Any, *tokens: str) -> bool:
    value = _normalized(load_type)
    return any(token in value for token in tokens)


def _family_for_rating(profile: dict, rated_current_a: float) -> str | None:
    for family in profile["families"]:
        if rated_current_a <= float(family["max_rating_a"]):
            return str(family["name"])
    return None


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
    load_type: Any,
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
            "reasons": ["La courbe ne peut pas être déterminée sans le courant d'appel et sa durée."],
        }

    motor = _load_has(load_type, "motor", "moteur", "pump", "pompe", "fan", "compress")
    electronic = _load_has(load_type, "electronic", "electronique", "plc", "automate", "instrument")
    high_inrush = _load_has(load_type, "transform", "welder", "soud", "ups", "onduleur")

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
            "reasons": [
                "Le courant d'appel atteint la borne basse de toutes les courbes de référence disponibles."
            ],
        }

    family = _family_for_rating(profile, rated_current_a)
    if family is None:
        return {
            "status": "MANUFACTURER_DATA_REQUIRED",
            "profile_key": profile_key,
            "standard": profile["standard"],
            "curve": selected_curve,
            "missing_data": ["manufacturer_product_reference"],
            "reasons": ["Le calibre dépasse les familles fixes couvertes par le catalogue de référence."],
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
        reasons.append("La courbe MA est retenue uniquement parce qu'une protection thermique externe a été déclarée.")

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
) -> dict:
    protection = dict(selected_protection or {})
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
        "engine": "PROTECTION_ENGINEERING_AUTOMATIC_V1",
        "fault_currents": {
            "fault_current_max_ka": icc_max,
            "fault_current_min_ka": icc_min,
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
        },
        "motor_starting_method": motor_starting_method,
        "external_overload_protection": external_overload_protection,
        "manufacturer_limits": {
            "selectivity_not_claimed": True,
            "exact_product_reference_required": True,
        },
    }

    if missing:
        return {**base, "overall_status": "INSUFFICIENT_DATA", "missing_data": missing, "selection": None, "curve_analysis": None, "selection_reasons": []}

    protection_type = str(protection.get("protection_type") or "").upper()
    if protection_type not in {"MCB", "DC_BREAKER_OR_FUSE"}:
        reason = "Les MCCB/ACB utilisent un déclencheur réglable : Ir, Isd, Ii, temporisations et référence constructeur sont requis."
        return {
            **base,
            "overall_status": "MANUFACTURER_DATA_REQUIRED",
            "missing_data": ["manufacturer_trip_unit_settings", "manufacturer_product_reference"],
            "selection": {
                "status": "MANUFACTURER_DATA_REQUIRED",
                "standard": "IEC/EN 60947-2",
                "curve": None,
                "curve_image": None,
                "product_family_reference": None,
                "reasons": [reason],
            },
            "curve_analysis": None,
            "selection_reasons": [reason],
        }

    selection = _select_fixed_curve(
        current_type=current_type,
        load_type=load_type,
        rated_current_a=rated,
        inrush_current_multiplier=inrush,
        inrush_duration_ms=inrush_ms,
        external_overload_protection=external_overload_protection,
    )

    return _finish_protection_result(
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
    )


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
) -> dict:
    curve_analysis = None
    missing_data = list(selection.get("missing_data", []))

    if selection.get("curve") and selection.get("profile_key"):
        if icc_min is None:
            missing_data.append("fault_current_min_ka")
        else:
            curve_analysis = analyze_reference_curve(
                profile_key=selection["profile_key"],
                curve_key=selection["curve"],
                rated_current_a=rated,
                fault_current_min_ka=icc_min,
                design_fault_duration_s=duration,
                current_type=current_type,
            )

    i2_multiple = selection.get("i2_multiple")
    i2_current = None if i2_multiple is None else float(i2_multiple) * rated
    overload_check = {
        "ib_a": round(design_current_a, 3),
        "in_a": round(rated, 3),
        "iz_a": round(corrected_ampacity_a, 3),
        "ib_le_in_le_iz": design_current_a <= rated <= corrected_ampacity_a,
        "i2_a": None if i2_current is None else round(i2_current, 3),
        "i2_le_1_45_iz": None if i2_current is None else i2_current <= 1.45 * corrected_ampacity_a,
    }

    checks = [
        bool(protection.get("compliant")),
        overload_check["ib_le_in_le_iz"],
    ]
    if overload_check["i2_le_1_45_iz"] is not None:
        checks.append(overload_check["i2_le_1_45_iz"])
    if selection.get("curve") == "MA":
        checks.append(external_overload_protection is True)
    if curve_analysis is not None:
        if curve_analysis["status"] == "MAGNETIC_TRIP_NOT_GUARANTEED":
            checks.append(False)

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
    else:
        overall = "COMPLIANT_WITH_MANUFACTURER_CONFIRMATION"

    missing_data = list(dict.fromkeys(missing_data))
    return {
        **base,
        "overall_status": overall,
        "missing_data": missing_data,
        "selection": selection,
        "selection_reasons": selection.get("reasons", []),
        "curve_analysis": curve_analysis,
        "overload_check": overload_check,
        "breaking_capacity_check": {
            "designation": "Icn" if selection.get("profile_key") == "iec60898_ac" else "Icu/Ics",
            "required_ka": base["fault_currents"]["fault_current_max_ka"],
            "available_ka": protection.get("breaking_capacity_ka"),
            "compliant": protection.get("icu_ge_ik"),
        },
        "manufacturer_limits": {
            **base["manufacturer_limits"],
            "i2t_required_above_20_in": bool(curve_analysis and curve_analysis.get("above_20_in")),
        },
    }
