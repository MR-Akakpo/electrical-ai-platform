from __future__ import annotations

from typing import Any

from app.engineering.short_circuit.short_circuit_engine import (
    estimate_peak_short_circuit_current,
    evaluate_breaking_capacity,
    evaluate_thermal_withstand,
    run_short_circuit_analysis,
)


CONTRACT_VERSION = "BLOCK5_SHORT_CIRCUIT_CONTRACT_V1"
ENGINE_VERSION = "BLOCK5_SHORT_CIRCUIT_ENGINE_V1"
MODULE_NAME = "SHORT_CIRCUIT_ENGINEERING"

TRANSFORMER_SCREENING_METHOD = (
    "LEGACY_TRANSFORMER_IMPEDANCE_SCREENING"
)
DECLARED_LEVELS_METHOD = "DECLARED_FAULT_LEVELS"
IEC60909_RESERVED_METHOD = "IEC60909_NOT_IMPLEMENTED"


def _missing_fields(
    payload: dict[str, Any],
    required_fields: tuple[str, ...],
) -> list[str]:
    missing: list[str] = []

    for field in required_fields:
        value = payload.get(field)

        if value is None:
            missing.append(field)
            continue

        if isinstance(value, str) and not value.strip():
            missing.append(field)

    return missing


def _empty_results() -> dict[str, object]:
    return {
        "transformer_impedance_ohm": None,
        "ik_max_ka": None,
        "ik_min_ka": None,
        "peak_current_ka": None,
        "thermal_stress_ka2s": None,
        "breaking_capacity_analysis": None,
    }


def _decision(
    *,
    status: str,
    is_final: bool,
    claim_level: str,
    reason: str,
) -> dict[str, object]:
    return {
        "status": status,
        "is_final": is_final,
        "claim_level": claim_level,
        "reason": reason,
    }


def _base_response(
    *,
    payload: dict[str, Any],
    decision: dict[str, object],
    calculation_performed: bool,
    normative_claim: bool,
    method: dict[str, object],
    results: dict[str, object],
    missing_fields: list[str],
    warnings: list[str],
) -> dict[str, object]:
    study_mode = str(payload["study_mode"])
    source_type = str(payload["source_type"])

    return {
        "module": MODULE_NAME,
        "contract_version": CONTRACT_VERSION,
        "engine_version": ENGINE_VERSION,
        "decision": decision,
        "study_mode": study_mode,
        "source_type": source_type,
        "calculation_performed": calculation_performed,
        "normative_claim": normative_claim,
        "method": method,
        "results": results,
        "missing_fields": missing_fields,
        "warnings": warnings,
        "traceability": {
            "current_type": payload.get("current_type"),
            "phase_system": payload.get("phase_system"),
            "voltage_v": payload.get("voltage_v"),
            "frequency_hz": payload.get("frequency_hz"),
            "input_source": (
                "DECLARED_EVIDENCE"
                if study_mode == "declared_fault_levels"
                else "PLATFORM_INPUT"
            ),
            "calculation_reference": payload.get(
                "calculation_reference"
            ),
            "evidence_reference": payload.get(
                "evidence_reference"
            ),
            "assumptions_acknowledged": bool(
                payload.get("assumptions_acknowledged")
            ),
            "legacy_short_circuit_engine_reused": (
                study_mode == "transformer_screening"
                and calculation_performed
            ),
            "iec60909_claimed": False,
            "contract_version": CONTRACT_VERSION,
            "engine_version": ENGINE_VERSION,
        },
    }


def _transformer_screening(
    payload: dict[str, Any],
) -> dict[str, object]:
    required = (
        "transformer_power_kva",
        "voltage_v",
        "transformer_impedance_percent",
        "xr_ratio",
        "breaker_capacity_ka",
        "fault_duration_s",
    )
    missing = _missing_fields(payload, required)

    if payload["source_type"] != "transformer":
        return _base_response(
            payload=payload,
            decision=_decision(
                status="UNSUPPORTED_SOURCE_CONFIGURATION",
                is_final=False,
                claim_level="NONE",
                reason=(
                    "transformer_screening requires "
                    "source_type=transformer"
                ),
            ),
            calculation_performed=False,
            normative_claim=False,
            method={
                "code": TRANSFORMER_SCREENING_METHOD,
                "status": "NOT_EXECUTED",
                "standard": None,
            },
            results=_empty_results(),
            missing_fields=[],
            warnings=[
                "No calculation was performed for the "
                "declared source configuration."
            ],
        )

    if missing:
        return _base_response(
            payload=payload,
            decision=_decision(
                status="INPUT_DATA_REQUIRED",
                is_final=False,
                claim_level="NONE",
                reason=(
                    "Transformer screening input is "
                    "incomplete."
                ),
            ),
            calculation_performed=False,
            normative_claim=False,
            method={
                "code": TRANSFORMER_SCREENING_METHOD,
                "status": "NOT_EXECUTED",
                "standard": None,
            },
            results=_empty_results(),
            missing_fields=missing,
            warnings=[
                "No hidden default was applied to a "
                "missing engineering input."
            ],
        )

    legacy = run_short_circuit_analysis(
        transformer_power_kva=float(
            payload["transformer_power_kva"]
        ),
        voltage_v=float(payload["voltage_v"]),
        impedance_percent=float(
            payload["transformer_impedance_percent"]
        ),
        xr_ratio=float(payload["xr_ratio"]),
        breaker_capacity_ka=float(
            payload["breaker_capacity_ka"]
        ),
        fault_duration_s=float(
            payload["fault_duration_s"]
        ),
    )

    ik_max = float(
        legacy["three_phase_short_circuit_ka"]
    )
    declared_minimum = payload.get("declared_ik_min_ka")

    results = {
        "transformer_impedance_ohm": legacy[
            "transformer_impedance_ohm"
        ],
        "ik_max_ka": ik_max,
        "ik_min_ka": declared_minimum,
        "peak_current_ka": legacy[
            "peak_short_circuit_ka"
        ],
        "thermal_stress_ka2s": legacy[
            "thermal_stress_kA2s"
        ],
        "breaking_capacity_analysis": legacy[
            "breaking_capacity_analysis"
        ],
        "legacy_recommendations": legacy[
            "recommendations"
        ],
    }

    warnings = [
        (
            "This is a transformer-impedance screening "
            "result, not an IEC 60909 study."
        ),
        (
            "Network, cable, motor, generator and power-"
            "electronic source contributions are not "
            "automatically included."
        ),
    ]

    if declared_minimum is None:
        decision = _decision(
            status="MINIMUM_FAULT_CURRENT_REQUIRED",
            is_final=False,
            claim_level="SCREENING_ONLY",
            reason=(
                "Ik max screening is available but Ik min "
                "has not been established."
            ),
        )
        final_missing = ["declared_ik_min_ka"]
    elif float(declared_minimum) > ik_max:
        decision = _decision(
            status="INCONSISTENT_FAULT_LEVELS",
            is_final=False,
            claim_level="NONE",
            reason=(
                "The declared Ik min is greater than the "
                "screening Ik max."
            ),
        )
        final_missing = []
        warnings.append(
            "The declared minimum fault level was rejected."
        )
    else:
        decision = _decision(
            status="SCREENING_COMPLETE_NON_NORMATIVE",
            is_final=False,
            claim_level="SCREENING_ONLY",
            reason=(
                "Ik max screening and a declared Ik min "
                "are available, but no IEC 60909 claim is "
                "made."
            ),
        )
        final_missing = []

    return _base_response(
        payload=payload,
        decision=decision,
        calculation_performed=True,
        normative_claim=False,
        method={
            "code": TRANSFORMER_SCREENING_METHOD,
            "status": "EXECUTED",
            "standard": None,
            "source_engine": (
                "app.engineering.short_circuit."
                "short_circuit_engine"
            ),
            "rounding": "legacy_engine",
        },
        results=results,
        missing_fields=final_missing,
        warnings=warnings,
    )


def _declared_fault_levels(
    payload: dict[str, Any],
) -> dict[str, object]:
    required = (
        "declared_ik_max_ka",
        "declared_ik_min_ka",
        "evidence_reference",
        "fault_duration_s",
    )
    missing = _missing_fields(payload, required)

    if not payload.get("assumptions_acknowledged"):
        missing.append("assumptions_acknowledged")

    if missing:
        return _base_response(
            payload=payload,
            decision=_decision(
                status="DECLARED_EVIDENCE_REQUIRED",
                is_final=False,
                claim_level="NONE",
                reason=(
                    "Declared fault levels are incomplete, "
                    "unacknowledged or not traceable to an "
                    "evidence reference."
                ),
            ),
            calculation_performed=False,
            normative_claim=False,
            method={
                "code": DECLARED_LEVELS_METHOD,
                "status": "NOT_ACCEPTED",
                "standard": None,
            },
            results={
                **_empty_results(),
                "ik_max_ka": payload.get(
                    "declared_ik_max_ka"
                ),
                "ik_min_ka": payload.get(
                    "declared_ik_min_ka"
                ),
            },
            missing_fields=sorted(set(missing)),
            warnings=[
                "Declared values are not accepted without "
                "complete traceability and explicit "
                "acknowledgement."
            ],
        )

    ik_max = float(payload["declared_ik_max_ka"])
    ik_min = float(payload["declared_ik_min_ka"])
    duration = float(payload["fault_duration_s"])

    peak = None
    if payload.get("xr_ratio") is not None:
        peak = estimate_peak_short_circuit_current(
            ik3_ka=ik_max,
            xr_ratio=float(payload["xr_ratio"]),
        )

    breaking = None
    if payload.get("breaker_capacity_ka") is not None:
        breaking = evaluate_breaking_capacity(
            short_circuit_current_ka=ik_max,
            breaker_capacity_ka=float(
                payload["breaker_capacity_ka"]
            ),
        )

    return _base_response(
        payload=payload,
        decision=_decision(
            status="DECLARED_FAULT_LEVELS_ACCEPTED",
            is_final=True,
            claim_level="DECLARED_EVIDENCE",
            reason=(
                "Ik max and Ik min are complete, ordered, "
                "acknowledged and traceable to the declared "
                "evidence."
            ),
        ),
        calculation_performed=False,
        normative_claim=False,
        method={
            "code": DECLARED_LEVELS_METHOD,
            "status": "ACCEPTED",
            "standard": None,
            "evidence_reference": payload[
                "evidence_reference"
            ],
        },
        results={
            "transformer_impedance_ohm": None,
            "ik_max_ka": ik_max,
            "ik_min_ka": ik_min,
            "peak_current_ka": peak,
            "thermal_stress_ka2s": (
                evaluate_thermal_withstand(
                    short_circuit_current_ka=ik_max,
                    duration_s=duration,
                )
            ),
            "breaking_capacity_analysis": breaking,
        },
        missing_fields=[],
        warnings=[
            (
                "The platform accepts these values as "
                "declared evidence and does not claim to "
                "have recalculated them."
            )
        ],
    )


def _iec60909_not_implemented(
    payload: dict[str, Any],
) -> dict[str, object]:
    missing_categories = [
        "network_equivalent_or_short_circuit_power",
        "source_voltage_factor",
        "transformer_rx_data",
        "line_and_cable_positive_sequence_impedance",
        "minimum_case_temperature_and_voltage_factors",
        "source_contribution_model",
    ]

    return _base_response(
        payload=payload,
        decision=_decision(
            status="IEC60909_METHOD_REQUIRED",
            is_final=False,
            claim_level="NONE",
            reason=(
                "The complete IEC 60909 calculation method "
                "and its controlled input dataset are not "
                "implemented in this phase."
            ),
        ),
        calculation_performed=False,
        normative_claim=False,
        method={
            "code": IEC60909_RESERVED_METHOD,
            "status": "NOT_IMPLEMENTED",
            "standard": "IEC 60909",
        },
        results=_empty_results(),
        missing_fields=missing_categories,
        warnings=[
            "No IEC 60909 result has been calculated or "
            "claimed.",
            "Use transformer_screening only for a clearly "
            "identified non-normative screening result, or "
            "declared_fault_levels for traceable external "
            "study values.",
        ],
    )


def run_short_circuit_engineering(
    payload: dict[str, Any],
) -> dict[str, object]:
    study_mode = payload.get("study_mode")

    if study_mode == "transformer_screening":
        return _transformer_screening(payload)

    if study_mode == "declared_fault_levels":
        return _declared_fault_levels(payload)

    if study_mode == "iec60909":
        return _iec60909_not_implemented(payload)

    return _base_response(
        payload={
            **payload,
            "study_mode": str(study_mode),
            "source_type": str(
                payload.get("source_type", "transformer")
            ),
        },
        decision=_decision(
            status="UNSUPPORTED_STUDY_MODE",
            is_final=False,
            claim_level="NONE",
            reason="The requested study mode is unsupported.",
        ),
        calculation_performed=False,
        normative_claim=False,
        method={
            "code": "UNSUPPORTED",
            "status": "NOT_EXECUTED",
            "standard": None,
        },
        results=_empty_results(),
        missing_fields=[],
        warnings=["No calculation was performed."],
    )
