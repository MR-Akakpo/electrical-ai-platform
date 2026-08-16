from pathlib import Path

from pydantic import ValidationError

from app.api.routes.premium_cable_sizing_routes import (
    protection_engineering_analysis,
)
from app.schemas.protection_engineering_schema import (
    ProtectionEngineeringAnalysisRequest,
)


ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"
WORKSPACE = (
    FRONTEND
    / "components/engineering/protection/"
    / "protection-engineering-workspace.tsx"
)
TYPES = FRONTEND / "types/protection-engineering.ts"
SHARED_TYPES = FRONTEND / "types/cable-sizing-ui.ts"
ENGINE = (
    ROOT
    / "backend/app/engineering/"
    / "protection_engineering/engine.py"
)


def base_payload() -> dict:
    return {
        "current_type": "AC",
        "system_type": "three_phase",
        "voltage_v": 400,
        "frequency_hz": 50,
        "load_type": "general_distribution",
        "protection_type": "MCCB",
        "rated_current_a": 160,
        "breaking_capacity_ka": 36,
        "design_current_a": 125,
        "corrected_ampacity_a": 190,
        "fault_current_max_ka": 15,
        "fault_current_min_ka": 2.5,
        "design_fault_duration_s": 0.2,
        "inrush_current_multiplier": 3,
        "inrush_duration_ms": 20,
        "motor_starting_method": None,
        "external_overload_protection": None,
        "motor_coordination_evidence_complete": False,
        "motor_coordination_type": "NONE",
        "motor_contactor_reference": None,
        "motor_contactor_utilization_category": "NONE",
        "motor_contactor_operational_current_a": None,
        "motor_overload_device_reference": None,
        "motor_overload_setting_a": None,
        "motor_scpd_reference": None,
        "motor_scpd_rated_current_a": None,
        "motor_coordination_evidence_reference": None,
        "motor_coordination_fault_level_ka": None,
        "transformer_protection_evidence_complete": False,
        "transformer_reference": None,
        "transformer_rated_power_kva": None,
        "transformer_primary_voltage_v": None,
        "transformer_secondary_voltage_v": None,
        "transformer_vector_group": None,
        "transformer_impedance_percent": None,
        "transformer_inrush_multiplier": None,
        "transformer_inrush_duration_ms": None,
        "transformer_protection_evidence_reference": None,
        "transformer_protection_fault_level_ka": None,
        "generator_protection_evidence_complete": False,
        "generator_reference": None,
        "generator_rated_power_kva": None,
        "generator_rated_voltage_v": None,
        "generator_subtransient_fault_current_ka": None,
        "generator_subtransient_duration_ms": None,
        "generator_transient_fault_current_ka": None,
        "generator_transient_duration_ms": None,
        "generator_steady_fault_current_ka": None,
        "generator_decrement_curve_reference": None,
        "generator_protection_evidence_reference": None,
        "generator_protection_fault_level_ka": None,
        "generator_declared_clearing_time_s": None,
        "earthing_system": "TN-S",
        "environment": "industrial",
        "source_type": "generator",
        "criticality": "standard",
        "duty_mode": "continuous",
        "redundancy": "none",
        "thdi_percent": 5,
        "neutral_present": True,
        "neutral_oversizing_percent": 0,
        "arc_flash_risk": "not_specified",
        "dc_time_constant_ms": None,
        "dc_poles_in_series": None,
        "dc_grounding": "not_specified",
        "earth_electrode_resistance_ohm": None,
        "residual_current_protection_present": False,
        "residual_current_settings_complete": False,
        "residual_current_device_type": "NONE",
        "residual_operating_current_ma": None,
        "residual_device_reference": None,
        "residual_evidence_reference": None,
        "residual_declared_operating_time_s": None,
        "touch_voltage_limit_v": 50,
        "manufacturer_product_reference": None,
        "trip_unit_settings_complete": False,
        "trip_unit_model_reference": None,
        "trip_curve_evidence_reference": None,
        "trip_function_profile": "NONE",
        "long_time_pickup_a": None,
        "long_time_delay_s": None,
        "short_time_pickup_a": None,
        "short_time_delay_s": None,
        "instantaneous_pickup_a": None,
        "ground_fault_pickup_a": None,
        "ground_fault_delay_s": None,
        "declared_max_clearing_time_s": None,
        "upstream_protection_reference": None,
        "upstream_protection_settings_complete": False,
        "upstream_rated_current_a": None,
        "selectivity_evidence_type": "NONE",
        "selectivity_evidence_reference": None,
        "selectivity_limit_ka": None,
        "backup_cascading_evidence_reference": None,
        "backup_cascading_limit_ka": None,
    }


def valid_generator_payload() -> dict:
    payload = base_payload()
    payload.update(
        {
            "generator_protection_evidence_complete": True,
            "generator_reference": "GENSET_1000KVA_EXACT",
            "generator_rated_power_kva": 1000,
            "generator_rated_voltage_v": 400,
            "generator_subtransient_fault_current_ka": 18,
            "generator_subtransient_duration_ms": 20,
            "generator_transient_fault_current_ka": 8,
            "generator_transient_duration_ms": 150,
            "generator_steady_fault_current_ka": 3,
            "generator_decrement_curve_reference": (
                "GENERATOR_DECREMENT_CURVE_REV_2026_PAGE_12"
            ),
            "generator_protection_evidence_reference": (
                "MANUFACTURER_PROTECTION_STUDY_REV_2026_PAGE_20"
            ),
            "generator_protection_fault_level_ka": 25,
            "generator_declared_clearing_time_s": 0.15,
        }
    )
    return payload


def assessments_for(payload: dict) -> tuple[dict, dict, dict]:
    response = protection_engineering_analysis(
        ProtectionEngineeringAnalysisRequest(**payload)
    )
    response_payload = response.model_dump()
    assessments = response_payload["analysis"][
        "functional_assessments"
    ]
    return (
        response_payload,
        assessments["generator_protection"],
        assessments["source_behaviour"],
    )


def test_generator_without_evidence_is_fail_closed() -> None:
    response, assessment, source = assessments_for(
        base_payload()
    )

    assert assessment["contract_version"] == (
        "BLOCK4_GENERATOR_SOURCE_PROTECTION_EVIDENCE_V1"
    )
    assert assessment["status"] == (
        "MANUFACTURER_GENERATOR_DATA_REQUIRED"
    )
    assert source["status"] == "SOURCE_ENVELOPE_REQUIRED"
    assert response["decision_status"] == (
        "MANUFACTURER_DATA_REQUIRED"
    )
    assert response["is_final"] is False


def test_exact_generator_evidence_requires_review() -> None:
    response, assessment, source = assessments_for(
        valid_generator_payload()
    )

    assert assessment["status"] == (
        "DECLARED_MANUFACTURER_EVIDENCE_REVIEW_REQUIRED"
    )
    assert source["status"] == (
        "SOURCE_ENVELOPE_DECLARED_EVIDENCE_"
        "REVIEW_REQUIRED"
    )
    assert assessment["references"]["generator"] == (
        "GENSET_1000KVA_EXACT"
    )
    assert assessment["failed_checks"] == []
    assert all(
        value is not False
        for value in assessment["checks"].values()
    )
    assert response["decision_status"] == (
        "ENGINEERING_REVIEW_REQUIRED"
    )
    assert response["is_final"] is False


def test_fault_level_below_project_is_non_final() -> None:
    payload = valid_generator_payload()
    payload["generator_protection_fault_level_ka"] = 10

    response, assessment, _ = assessments_for(payload)

    assert assessment["status"] == "NON_COMPLIANT"
    assert assessment["checks"][
        "declared_fault_level_covers_installation"
    ] is False
    assert response["decision_status"] == (
        "NON_COMPLIANT"
    )
    assert response["is_final"] is True
    assert response["analysis"]["decision"][
        "is_compliant"
    ] is False


def test_clearing_time_above_design_is_non_final() -> None:
    payload = valid_generator_payload()
    payload["generator_declared_clearing_time_s"] = 0.3

    response, assessment, _ = assessments_for(payload)

    assert assessment["status"] == "NON_COMPLIANT"
    assert assessment["checks"][
        "declared_clearing_time_within_design"
    ] is False
    assert response["decision_status"] == (
        "NON_COMPLIANT"
    )
    assert response["is_final"] is True


def test_invalid_generator_envelope_is_rejected() -> None:
    payload = valid_generator_payload()
    payload["generator_subtransient_fault_current_ka"] = 7

    try:
        ProtectionEngineeringAnalysisRequest(**payload)
    except ValidationError as exc:
        assert "I_subtransient" in str(exc)
    else:
        raise AssertionError(
            "Invalid generator current envelope must fail."
        )


def test_incomplete_generator_evidence_is_rejected() -> None:
    payload = valid_generator_payload()
    payload["generator_decrement_curve_reference"] = None

    try:
        ProtectionEngineeringAnalysisRequest(**payload)
    except ValidationError as exc:
        assert (
            "generator_decrement_curve_reference"
            in str(exc)
        )
    else:
        raise AssertionError(
            "Incomplete generator evidence must fail."
        )


def test_generator_evidence_on_other_source_is_rejected() -> None:
    payload = valid_generator_payload()
    payload["source_type"] = "transformer"

    try:
        ProtectionEngineeringAnalysisRequest(**payload)
    except ValidationError as exc:
        assert (
            "only supported for a generator source"
            in str(exc)
        )
    else:
        raise AssertionError(
            "Generator evidence on another source must fail."
        )


def test_frontend_and_engine_markers() -> None:
    workspace = WORKSPACE.read_text(encoding="utf-8-sig")
    types = TYPES.read_text(encoding="utf-8-sig")
    shared_types = SHARED_TYPES.read_text(
        encoding="utf-8-sig"
    )
    engine = ENGINE.read_text(encoding="utf-8-sig")

    required_workspace = (
        "generatorProtectionEvidenceComplete",
        "Référence exacte du groupe",
        "Courant subtransitoire I″k",
        "Courant transitoire I′k",
        "Courant permanent de défaut Ik",
        "Courbe de décroissance constructeur",
        "Temps maximal de coupure déclaré",
    )
    for marker in required_workspace:
        assert marker in workspace, marker

    required_types = (
        "generator_protection_evidence_complete",
        "generator_reference",
        "generator_subtransient_fault_current_ka",
        "generator_declared_clearing_time_s",
    )
    for marker in required_types:
        assert marker in types, marker

    assert (
        "generator_protection?: FunctionalAssessment"
        in shared_types
    )
    assert (
        "BLOCK4_GENERATOR_SOURCE_PROTECTION_EVIDENCE_V1"
        in engine
    )


if __name__ == "__main__":
    test_generator_without_evidence_is_fail_closed()
    test_exact_generator_evidence_is_verified()
    test_fault_level_below_project_is_non_final()
    test_clearing_time_above_design_is_non_final()
    test_invalid_generator_envelope_is_rejected()
    test_incomplete_generator_evidence_is_rejected()
    test_generator_evidence_on_other_source_is_rejected()
    test_frontend_and_engine_markers()
    print("BLOCK4_PHASE9_GENERATOR_SOURCE_EVIDENCE_OK")
