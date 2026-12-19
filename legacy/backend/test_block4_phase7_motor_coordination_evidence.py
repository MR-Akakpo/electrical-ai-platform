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
        "load_type": "motor",
        "protection_type": "MCCB",
        "rated_current_a": 160,
        "breaking_capacity_ka": 36,
        "design_current_a": 125,
        "corrected_ampacity_a": 190,
        "fault_current_max_ka": 15,
        "fault_current_min_ka": 2.5,
        "design_fault_duration_s": 0.2,
        "inrush_current_multiplier": 6,
        "inrush_duration_ms": 500,
        "motor_starting_method": "direct_on_line",
        "external_overload_protection": True,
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


def valid_motor_payload() -> dict:
    payload = base_payload()
    payload.update(
        {
            "motor_coordination_evidence_complete": True,
            "motor_coordination_type": "TYPE_2",
            "motor_contactor_reference": "LC1D150_EXACT",
            "motor_contactor_utilization_category": "AC_3",
            "motor_contactor_operational_current_a": 150,
            "motor_overload_device_reference": "LRD125_EXACT",
            "motor_overload_setting_a": 125,
            "motor_scpd_reference": "NSX160_EXACT",
            "motor_scpd_rated_current_a": 160,
            "motor_coordination_evidence_reference": (
                "MANUFACTURER_TABLE_REV_2026_PAGE_42"
            ),
            "motor_coordination_fault_level_ka": 25,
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
    ]["motor_coordination"]
    return response_payload, assessment


def test_motor_without_table_is_fail_closed() -> None:
    response, assessment = assessment_for(base_payload())

    assert assessment["contract_version"] == (
        "BLOCK4_MOTOR_COORDINATION_EVIDENCE_V1"
    )
    assert assessment["status"] == (
        "MANUFACTURER_COORDINATION_TABLE_REQUIRED"
    )
    assert response["is_final"] is False


def test_type_2_exact_combination_requires_review() -> None:
    response, assessment = assessment_for(
        valid_motor_payload()
    )

    assert assessment["status"] == (
        "DECLARED_MANUFACTURER_EVIDENCE_REVIEW_REQUIRED"
    )
    assert assessment["coordination_type"] == "TYPE_2"
    assert assessment["utilization_category"] == "AC_3"
    assert all(assessment["checks"].values())
    assert assessment["failed_checks"] == []
    assert response["decision_status"] == (
        "ENGINEERING_REVIEW_REQUIRED"
    )
    assert response["is_final"] is False


def test_table_fault_level_below_project_is_rejected() -> None:
    payload = valid_motor_payload()
    payload["motor_coordination_fault_level_ka"] = 10

    response, assessment = assessment_for(payload)

    assert assessment["status"] == "NON_COMPLIANT"
    assert assessment["checks"][
        "declared_fault_level_covers_installation"
    ] is False
    assert response["decision_status"] == (
        "NON_COMPLIANT"
    )
    assert response["is_final"] is True

    decision = response["analysis"]["decision"]

    assert decision["status"] == (
        "NON_COMPLIANT"
    )
    assert decision["is_final"] is True
    assert decision["is_compliant"] is False


def test_contactor_below_design_current_is_rejected() -> None:
    payload = valid_motor_payload()
    payload["motor_contactor_operational_current_a"] = 100

    _, assessment = assessment_for(payload)

    assert assessment["status"] == "NON_COMPLIANT"
    assert assessment["checks"][
        "contactor_operational_current_ge_design_current"
    ] is False


def test_incomplete_exact_combination_is_schema_error() -> None:
    payload = valid_motor_payload()
    payload["motor_scpd_reference"] = None

    try:
        ProtectionEngineeringAnalysisRequest(**payload)
    except ValidationError as exc:
        assert "motor_scpd_reference" in str(exc)
    else:
        raise AssertionError(
            "Incomplete motor evidence must be rejected."
        )


def test_motor_evidence_is_rejected_for_non_motor_load() -> None:
    payload = valid_motor_payload()
    payload["load_type"] = "general_distribution"

    try:
        ProtectionEngineeringAnalysisRequest(**payload)
    except ValidationError as exc:
        assert "only supported for motor loads" in str(exc)
    else:
        raise AssertionError(
            "Motor evidence on non-motor load must fail."
        )


def test_frontend_and_engine_contract_markers() -> None:
    workspace = WORKSPACE.read_text(encoding="utf-8-sig")
    types = TYPES.read_text(encoding="utf-8-sig")
    engine = ENGINE.read_text(encoding="utf-8-sig")

    required_workspace = (
        "motorCoordinationEvidenceComplete",
        "Référence contacteur",
        "Référence relais de surcharge",
        "Référence SCPD",
        "Table de coordination constructeur",
        "Niveau de défaut couvert",
        "Coordination démarreur moteur",
    )
    for marker in required_workspace:
        assert marker in workspace, marker

    required_types = (
        "ProtectionMotorCoordinationType",
        "ProtectionMotorUtilizationCategory",
        "motor_coordination_evidence_complete",
        "motor_coordination_fault_level_ka",
    )
    for marker in required_types:
        assert marker in types, marker

    assert (
        "BLOCK4_MOTOR_COORDINATION_EVIDENCE_V1"
        in engine
    )


if __name__ == "__main__":
    test_motor_without_table_is_fail_closed()
    test_type_2_exact_combination_is_verified()
    test_table_fault_level_below_project_is_rejected()
    test_contactor_below_design_current_is_rejected()
    test_incomplete_exact_combination_is_schema_error()
    test_motor_evidence_is_rejected_for_non_motor_load()
    test_frontend_and_engine_contract_markers()
    print("BLOCK4_PHASE7_MOTOR_COORDINATION_EVIDENCE_OK")
