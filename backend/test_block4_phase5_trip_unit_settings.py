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


def valid_li_payload() -> dict:
    payload = base_payload()
    payload.update(
        {
            "manufacturer_product_reference": (
                "MCCB_FRAME_160A"
            ),
            "trip_unit_settings_complete": True,
            "trip_unit_model_reference": (
                "ELECTRONIC_TRIP_UNIT_LI"
            ),
            "trip_curve_evidence_reference": (
                "TCC_DOCUMENT_PAGE_14"
            ),
            "trip_function_profile": "LI",
            "long_time_pickup_a": 140,
            "long_time_delay_s": 10,
            "instantaneous_pickup_a": 2000,
            "declared_max_clearing_time_s": 0.15,
        }
    )
    return payload


def analysis_for(payload: dict) -> tuple[dict, dict]:
    response = protection_engineering_analysis(
        ProtectionEngineeringAnalysisRequest(**payload)
    )
    response_payload = response.model_dump()
    assessment = response_payload["analysis"][
        "functional_assessments"
    ]["trip_unit_settings"]
    return response_payload, assessment


def test_default_is_fail_closed():
    _, assessment = analysis_for(base_payload())

    assert assessment["contract_version"] == (
        "BLOCK4_TRIP_UNIT_SETTINGS_EVIDENCE_V1"
    )
    assert assessment["status"] == (
        "MANUFACTURER_DATA_REQUIRED"
    )
    assert "trip_unit_model_reference" in (
        assessment["missing_data"]
    )


def test_valid_li_settings_are_verified_from_evidence():
    response, assessment = analysis_for(
        valid_li_payload()
    )

    assert assessment["status"] == (
        "DECLARED_MANUFACTURER_EVIDENCE_REVIEW_REQUIRED"
    )
    assert assessment["profile"] == "LI"
    assert assessment["checks"][
        "long_time_pickup_within_ib_in_iz"
    ] is True
    assert assessment["checks"][
        "minimum_fault_pickup_detected"
    ] is True
    assert assessment["checks"][
        "declared_clearing_time_within_design"
    ] is True
    assert response["analysis"]["selection"][
        "status"
    ] == (
        "DECLARED_MANUFACTURER_EVIDENCE_REVIEW_REQUIRED"
    )
    assert response["decision_status"] == (
        "ENGINEERING_REVIEW_REQUIRED"
    )
    assert response["is_final"] is False


def test_ir_above_ampacity_is_non_compliant():
    payload = valid_li_payload()
    payload["long_time_pickup_a"] = 200

    response, assessment = analysis_for(payload)

    assert assessment["status"] == "NON_COMPLIANT"
    assert assessment["checks"][
        "long_time_pickup_within_ib_in_iz"
    ] is False
    assert response["decision_status"] == (
        "NON_COMPLIANT"
    )
    assert response["is_final"] is True


def test_minimum_fault_must_reach_a_trip_pickup():
    payload = valid_li_payload()
    payload["instantaneous_pickup_a"] = 3000

    response, assessment = analysis_for(payload)

    assert assessment["status"] == "NON_COMPLIANT"
    assert assessment["checks"][
        "minimum_fault_pickup_detected"
    ] is False
    assert response["decision_status"] == (
        "NON_COMPLIANT"
    )


def test_declared_clearing_time_must_fit_design():
    payload = valid_li_payload()
    payload["declared_max_clearing_time_s"] = 0.3

    response, assessment = analysis_for(payload)

    assert assessment["status"] == "NON_COMPLIANT"
    assert assessment["checks"][
        "declared_clearing_time_within_design"
    ] is False
    assert response["decision_status"] == (
        "NON_COMPLIANT"
    )


def test_schema_rejects_incomplete_detailed_profile():
    payload = valid_li_payload()
    payload["trip_curve_evidence_reference"] = None

    try:
        ProtectionEngineeringAnalysisRequest(**payload)
    except ValidationError as exc:
        assert (
            "trip_curve_evidence_reference is required"
            in str(exc)
        )
    else:
        raise AssertionError(
            "Detailed settings without TCC evidence "
            "were accepted."
        )


def test_schema_rejects_invalid_pickup_order():
    payload = valid_li_payload()
    payload.update(
        {
            "trip_function_profile": "LSI",
            "short_time_pickup_a": 2100,
            "short_time_delay_s": 0.1,
            "instantaneous_pickup_a": 2000,
        }
    )

    try:
        ProtectionEngineeringAnalysisRequest(**payload)
    except ValidationError as exc:
        assert "Ir < Isd < Ii" in str(exc)
    else:
        raise AssertionError(
            "Invalid trip pickup ordering was accepted."
        )


def test_frontend_contract_is_visible():
    workspace = WORKSPACE.read_text(
        encoding="utf-8-sig"
    )
    types = TYPES.read_text(
        encoding="utf-8-sig"
    )
    shared_types = SHARED_TYPES.read_text(
        encoding="utf-8-sig"
    )
    engine = ENGINE.read_text(
        encoding="utf-8-sig"
    )

    for marker in (
        "Réglages détaillés du déclencheur",
        "Profil de fonctions",
        "Seuil long retard Ir",
        "Seuil court retard Isd",
        "Seuil instantané Ii",
        "Preuve courbe / TCC",
        "Temps de coupure maximal déclaré",
        "trip_unit_settings",
    ):
        assert marker in workspace, marker

    assert (
        "ProtectionTripFunctionProfile"
        in types
    )
    assert (
        "trip_unit_settings?: FunctionalAssessment"
        in shared_types
    )
    assert (
        "BLOCK4_TRIP_UNIT_SETTINGS_EVIDENCE_V1"
        in engine
    )
    assert "runPremiumCableSizing" not in workspace
    assert ": any" not in workspace
    assert "console.log" not in workspace


if __name__ == "__main__":
    test_default_is_fail_closed()
    test_valid_li_settings_are_verified_from_evidence()
    test_ir_above_ampacity_is_non_compliant()
    test_minimum_fault_must_reach_a_trip_pickup()
    test_declared_clearing_time_must_fit_design()
    test_schema_rejects_incomplete_detailed_profile()
    test_schema_rejects_invalid_pickup_order()
    test_frontend_contract_is_visible()
    print(
        "BLOCK4_PHASE5_TRIP_UNIT_SETTINGS_OK"
    )
