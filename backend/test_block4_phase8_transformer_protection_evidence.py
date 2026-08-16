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
        "load_type": "transformer",
        "protection_type": "MCCB",
        "rated_current_a": 160,
        "breaking_capacity_ka": 36,
        "design_current_a": 125,
        "corrected_ampacity_a": 190,
        "fault_current_max_ka": 15,
        "fault_current_min_ka": 2.5,
        "design_fault_duration_s": 0.2,
        "inrush_current_multiplier": 10,
        "inrush_duration_ms": 200,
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
        "earthing_system": "TN-S",
        "environment": "industrial",
        "source_type": "transformer",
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


def valid_transformer_payload() -> dict:
    payload = base_payload()
    payload.update(
        {
            "transformer_protection_evidence_complete": True,
            "transformer_reference": "TR_1000KVA_EXACT",
            "transformer_rated_power_kva": 1000,
            "transformer_primary_voltage_v": 20000,
            "transformer_secondary_voltage_v": 400,
            "transformer_vector_group": "Dyn11",
            "transformer_impedance_percent": 6,
            "transformer_inrush_multiplier": 10,
            "transformer_inrush_duration_ms": 200,
            "transformer_protection_evidence_reference": (
                "MANUFACTURER_CURVE_REV_2026_PAGE_18"
            ),
            "transformer_protection_fault_level_ka": 25,
        }
    )
    return payload


def assessment_for(payload: dict) -> tuple[dict, dict]:
    response = protection_engineering_analysis(
        ProtectionEngineeringAnalysisRequest(**payload)
    )
    response_payload = response.model_dump()
    assessment = response_payload["analysis"][
        "functional_assessments"
    ]["transformer_protection"]
    return response_payload, assessment


def test_transformer_without_evidence_is_fail_closed() -> None:
    response, assessment = assessment_for(base_payload())

    assert assessment["contract_version"] == (
        "BLOCK4_TRANSFORMER_PROTECTION_EVIDENCE_V1"
    )
    assert assessment["status"] == (
        "MANUFACTURER_TRANSFORMER_DATA_REQUIRED"
    )
    assert response["decision_status"] == (
        "MANUFACTURER_DATA_REQUIRED"
    )
    assert response["is_final"] is False


def test_exact_transformer_evidence_requires_review() -> None:
    response, assessment = assessment_for(
        valid_transformer_payload()
    )

    assert assessment["status"] == (
        "DECLARED_MANUFACTURER_EVIDENCE_REVIEW_REQUIRED"
    )
    assert assessment["references"]["transformer"] == (
        "TR_1000KVA_EXACT"
    )
    assert assessment["references"]["vector_group"] == "Dyn11"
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
    payload = valid_transformer_payload()
    payload["transformer_protection_fault_level_ka"] = 10

    response, assessment = assessment_for(payload)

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


def test_equal_primary_secondary_voltage_is_rejected() -> None:
    payload = valid_transformer_payload()
    payload["transformer_primary_voltage_v"] = 400

    try:
        ProtectionEngineeringAnalysisRequest(**payload)
    except ValidationError as exc:
        assert "voltages must differ" in str(exc)
    else:
        raise AssertionError(
            "Equal transformer voltages must be rejected."
        )


def test_incomplete_transformer_evidence_is_rejected() -> None:
    payload = valid_transformer_payload()
    payload["transformer_vector_group"] = None

    try:
        ProtectionEngineeringAnalysisRequest(**payload)
    except ValidationError as exc:
        assert "transformer_vector_group" in str(exc)
    else:
        raise AssertionError(
            "Incomplete transformer evidence must fail."
        )


def test_transformer_evidence_on_other_load_is_rejected() -> None:
    payload = valid_transformer_payload()
    payload["load_type"] = "general_distribution"

    try:
        ProtectionEngineeringAnalysisRequest(**payload)
    except ValidationError as exc:
        assert (
            "only supported for transformer loads"
            in str(exc)
        )
    else:
        raise AssertionError(
            "Transformer evidence on another load must fail."
        )


def test_frontend_and_engine_markers() -> None:
    workspace = WORKSPACE.read_text(encoding="utf-8-sig")
    types = TYPES.read_text(encoding="utf-8-sig")
    shared_types = SHARED_TYPES.read_text(
        encoding="utf-8-sig"
    )
    engine = ENGINE.read_text(encoding="utf-8-sig")

    required_workspace = (
        "transformerProtectionEvidenceComplete",
        "Référence exacte du transformateur",
        "Groupe vectoriel",
        "Impédance de court-circuit uk",
        "Appel magnétisant",
        "Preuve constructeur de protection",
        "Niveau de défaut couvert",
    )
    for marker in required_workspace:
        assert marker in workspace, marker

    required_types = (
        "transformer_protection_evidence_complete",
        "transformer_reference",
        "transformer_inrush_multiplier",
        "transformer_protection_fault_level_ka",
    )
    for marker in required_types:
        assert marker in types, marker

    assert (
        "transformer_protection?: FunctionalAssessment"
        in shared_types
    )
    assert (
        "BLOCK4_TRANSFORMER_PROTECTION_EVIDENCE_V1"
        in engine
    )


if __name__ == "__main__":
    test_transformer_without_evidence_is_fail_closed()
    test_exact_transformer_evidence_is_verified()
    test_fault_level_below_project_is_non_final()
    test_equal_primary_secondary_voltage_is_rejected()
    test_incomplete_transformer_evidence_is_rejected()
    test_transformer_evidence_on_other_load_is_rejected()
    test_frontend_and_engine_markers()
    print("BLOCK4_PHASE8_TRANSFORMER_PROTECTION_EVIDENCE_OK")
