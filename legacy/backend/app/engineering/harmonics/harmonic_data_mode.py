from __future__ import annotations

from typing import Any


VALID_HARMONIC_DATA_MODES = {"unavailable", "measured", "engine_estimate"}


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        if value is None or value == "":
            return default
        return float(value)
    except Exception:
        return default


def normalize_harmonic_data_mode(value: Any, original_kwargs: dict[str, Any] | None = None) -> str:
    raw = str(value or "").strip().lower()
    raw = raw.replace("-", "_").replace(" ", "_")

    if raw in {"measured", "measurement", "measurements", "mesured", "mesure", "mesures"}:
        return "measured"
    if raw in {"engine_estimate", "estimate", "estimated", "prudential_estimate", "estimation"}:
        return "engine_estimate"
    if raw in {"unavailable", "not_available", "none", "unknown", "non_disponible"}:
        return "unavailable"

    # Backward compatibility: old direct tests/scripts that pass THDi without the new mode
    # are treated as measured only when THDi/THDv is clearly non-zero.
    data = original_kwargs or {}
    if _safe_float(data.get("thdi_percent"), 0.0) > 0 or _safe_float(data.get("thdv_percent"), 0.0) > 0:
        return "measured"

    return "unavailable"


def _context_text(data: dict[str, Any]) -> str:
    keys = [
        "load_type",
        "equipment_type",
        "application_type",
        "load_profile",
        "power_quality_profile",
        "duty_mode",
        "criticality",
        "source_type",
        "system_type",
    ]
    return " ".join(str(data.get(k, "")).lower() for k in keys)


def estimate_harmonic_profile(data: dict[str, Any]) -> dict[str, Any]:
    text = _context_text(data)

    high_keywords = [
        "harmonic_rich", "non_linear", "ups", "rectifier", "redresseur",
        "vfd", "drive", "variateur", "inverter", "chargeur", "charger",
        "datacenter", "data center", "server", "informatique", "led",
    ]
    medium_keywords = ["motor", "moteur", "hvac", "pump", "pompe", "fan", "ventilateur"]

    if any(k in text for k in high_keywords):
        return {
            "risk_level": "high",
            "neutral_risk_level": "medium_to_high",
            "engineering_thdi_for_derating_percent": 25.0,
            "recommendation": "Étude qualité énergie et mesures THDi/THDv recommandées.",
        }

    if any(k in text for k in medium_keywords):
        return {
            "risk_level": "medium",
            "neutral_risk_level": "low_to_medium",
            "engineering_thdi_for_derating_percent": 10.0,
            "recommendation": "Mesures recommandées si variateur, redresseur ou alimentation électronique associée.",
        }

    return {
        "risk_level": "unknown",
        "neutral_risk_level": "unknown",
        "engineering_thdi_for_derating_percent": 0.0,
        "recommendation": "Mesures THDi/THDv nécessaires pour conclure.",
    }


def prepare_harmonic_kwargs(
    original_kwargs: dict[str, Any],
    harmonic_data_mode: Any = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    mode = normalize_harmonic_data_mode(harmonic_data_mode, original_kwargs)
    prepared = dict(original_kwargs)

    measured_thdi = _safe_float(original_kwargs.get("thdi_percent"), 0.0)
    measured_thdv = _safe_float(original_kwargs.get("thdv_percent"), 0.0)
    profile = estimate_harmonic_profile(original_kwargs)

    if mode == "measured":
        assessment = {
            "source": "measured",
            "status": "MEASURED_VALUES_USED",
            "thdi_percent_source": "measured",
            "thdv_percent_source": "measured",
            "thdi_percent_used_for_derating": measured_thdi,
            "thdv_percent_used_for_assessment": measured_thdv,
            "risk_level": "computed_from_measurements",
            "message_fr": "Analyse basée sur les mesures harmoniques renseignées.",
        }
        return prepared, assessment

    if mode == "engine_estimate":
        estimated_thdi = float(profile["engineering_thdi_for_derating_percent"])
        prepared["thdi_percent"] = max(measured_thdi, estimated_thdi)
        prepared["thdv_percent"] = 0.0
        prepared["neutral_oversizing_percent"] = 0.0

        assessment = {
            "source": "engine_estimate",
            "status": "CONSERVATIVE_ENGINE_ESTIMATE",
            "thdi_percent_source": "engineering_envelope_not_measurement",
            "thdv_percent_source": "not_measured",
            "thdi_percent_used_for_derating": prepared["thdi_percent"],
            "thdv_percent_used_for_assessment": None,
            "risk_level": profile["risk_level"],
            "neutral_risk_level": profile["neutral_risk_level"],
            "message_fr": "Estimation prudente par le moteur. Le THDi utilisé sert au déclassement conservatif et ne doit pas être présenté comme une mesure.",
            "recommendation_fr": profile["recommendation"],
        }
        return prepared, assessment

    prepared["thdi_percent"] = 0.0
    prepared["thdv_percent"] = 0.0
    prepared["neutral_oversizing_percent"] = 0.0

    assessment = {
        "source": "unavailable",
        "status": "HARMONIC_DATA_NOT_AVAILABLE",
        "thdi_percent_source": "not_available",
        "thdv_percent_source": "not_available",
        "thdi_percent_used_for_derating": 0.0,
        "thdv_percent_used_for_assessment": None,
        "risk_level": "not_assessed",
        "neutral_risk_level": "not_assessed",
        "message_fr": "Données harmoniques non disponibles. Le moteur ne conclut pas à un niveau harmonique acceptable sans mesure fiable.",
        "recommendation_fr": "Mesure THDi/THDv recommandée si charge non linéaire, UPS, variateur, redresseur, LED ou installation critique.",
    }
    return prepared, assessment


def attach_harmonic_assessment(result: Any, assessment: dict[str, Any]) -> Any:
    if not isinstance(result, dict):
        return result

    result["harmonic_data_mode"] = assessment.get("source")
    result["harmonic_assessment"] = assessment

    correction_factors = result.get("correction_factors")
    if isinstance(correction_factors, dict):
        correction_factors["harmonic_data_mode"] = assessment.get("source")
        correction_factors["harmonic_assessment_status"] = assessment.get("status")
        correction_factors["thdi_percent_source"] = assessment.get("thdi_percent_source")
        correction_factors["thdi_percent_used_for_derating"] = assessment.get("thdi_percent_used_for_derating")

    return result
