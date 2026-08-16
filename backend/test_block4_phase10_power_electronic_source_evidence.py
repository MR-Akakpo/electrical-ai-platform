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
        "fault_current_min_ka": 0.6,
        "design_fault_duration_s": 0.2,
        "source_type": "ups",
        "earthing_system": "TN-S",
    }


def valid_power_electronic_payload() -> dict:
    payload = base_payload()
    payload.update(
        {
            "power_electronic_source_evidence_complete": True,
            "power_electronic_source_reference": (
                "UPS_500KVA_EXACT_REFERENCE"
            ),
            "power_electronic_source_topology": (
                "ONLINE_DOUBLE_CONVERSION"
            ),
            "power_electronic_rated_power_kva": 500,
            "power_electronic_rated_voltage_v": 400,
            "power_electronic_current_limit_a": 900,
            "power_electronic_current_limit_duration_ms": 200,
            "power_electronic_protection_trip_current_a": 750,
            "power_electronic_bypass_available": True,
            "power_electronic_bypass_fault_level_ka": 25,
            "power_electronic_bypass_protection_reference": (
                "UPS_BYPASS_PROTECTION_STUDY_PAGE_18"
            ),
            "power_electronic_protection_evidence_reference": (
                "UPS_CURRENT_LIMIT_CURVE_REV_2026_PAGE_12"
            ),
            "power_electronic_declared_clearing_time_s": 0.15,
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
        assessments["power_electronic_source"],
        assessments["source_behaviour"],
    )


def test_source_without_evidence_is_fail_closed() -> None:
    response, assessment, source = assessments_for(
        base_payload()
    )

    assert assessment["contract_version"] == (
        "BLOCK4_POWER_ELECTRONIC_SOURCE_"
        "PROTECTION_EVIDENCE_V1"
    )
    assert assessment["status"] == (
        "MANUFACTURER_POWER_ELECTRONIC_DATA_REQUIRED"
    )
    assert source["status"] == "SOURCE_ENVELOPE_REQUIRED"
    assert response["decision_status"] == (
        "MANUFACTURER_DATA_REQUIRED"
    )
    assert response["is_final"] is False


def test_exact_source_evidence_requires_review() -> None:
    response, assessment, source = assessments_for(
        valid_power_electronic_payload()
    )

    assert assessment["status"] == (
        "DECLARED_MANUFACTURER_EVIDENCE_REVIEW_REQUIRED"
    )
    assert source["status"] == (
        "SOURCE_ENVELOPE_DECLARED_EVIDENCE_"
        "REVIEW_REQUIRED"
    )
    assert assessment["references"]["source"] == (
        "UPS_500KVA_EXACT_REFERENCE"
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


def test_current_limit_below_trip_threshold_is_non_final() -> None:
    payload = valid_power_electronic_payload()
    payload["power_electronic_current_limit_a"] = 700

    response, assessment, _ = assessments_for(payload)

    assert assessment["status"] == "NON_COMPLIANT"
    assert assessment["checks"][
        "current_limit_reaches_protection_trip_threshold"
    ] is False
    assert response["decision_status"] == (
        "NON_COMPLIANT"
    )
    assert response["is_final"] is True


def test_limit_duration_below_clearing_time_is_non_final() -> None:
    payload = valid_power_electronic_payload()
    payload["power_electronic_current_limit_duration_ms"] = 100

    response, assessment, _ = assessments_for(payload)

    assert assessment["status"] == "NON_COMPLIANT"
    assert assessment["checks"][
        "current_limit_duration_supports_clearing"
    ] is False
    assert response["decision_status"] == (
        "NON_COMPLIANT"
    )
    assert response["is_final"] is True


def test_bypass_fault_level_below_project_is_non_final() -> None:
    payload = valid_power_electronic_payload()
    payload["power_electronic_bypass_fault_level_ka"] = 10

    response, assessment, _ = assessments_for(payload)

    assert assessment["status"] == "NON_COMPLIANT"
    assert assessment["checks"][
        "bypass_evidence_coherent"
    ] is False
    assert response["decision_status"] == (
        "NON_COMPLIANT"
    )
    assert response["is_final"] is True


def test_no_bypass_evidence_is_supported() -> None:
    payload = valid_power_electronic_payload()
    payload.update(
        {
            "power_electronic_bypass_available": False,
            "power_electronic_bypass_fault_level_ka": None,
            "power_electronic_bypass_protection_reference": None,
        }
    )

    _, assessment, _ = assessments_for(payload)

    assert assessment["status"] == (
        "DECLARED_MANUFACTURER_EVIDENCE_REVIEW_REQUIRED"
    )
    assert assessment["checks"][
        "bypass_evidence_coherent"
    ] is True


def test_incomplete_source_evidence_is_rejected() -> None:
    payload = valid_power_electronic_payload()
    payload["power_electronic_protection_evidence_reference"] = None

    try:
        ProtectionEngineeringAnalysisRequest(**payload)
    except ValidationError as exc:
        assert (
            "power_electronic_protection_evidence_reference"
            in str(exc)
        )
    else:
        raise AssertionError(
            "Incomplete power-electronic evidence must fail."
        )


def test_source_evidence_on_other_source_is_rejected() -> None:
    payload = valid_power_electronic_payload()
    payload["source_type"] = "transformer"

    try:
        ProtectionEngineeringAnalysisRequest(**payload)
    except ValidationError as exc:
        assert "only supported for a UPS" in str(exc)
    else:
        raise AssertionError(
            "UPS evidence on another source must fail."
        )


def test_topology_current_type_mismatch_is_rejected() -> None:
    payload = valid_power_electronic_payload()
    payload.update(
        {
            "current_type": "DC",
            "system_type": "dc",
        }
    )

    try:
        ProtectionEngineeringAnalysisRequest(**payload)
    except ValidationError as exc:
        assert "requires an AC application" in str(exc)
    else:
        raise AssertionError(
            "AC UPS topology on DC must fail."
        )


def test_frontend_and_engine_markers() -> None:
    workspace = WORKSPACE.read_text(encoding="utf-8-sig")
    types = TYPES.read_text(encoding="utf-8-sig")
    shared_types = SHARED_TYPES.read_text(
        encoding="utf-8-sig"
    )
    engine = ENGINE.read_text(encoding="utf-8-sig")

    required_workspace = (
        "powerElectronicSourceEvidenceComplete",
        "Référence exacte de la source",
        "Limitation de courant",
        "Durée de limitation",
        "Seuil de déclenchement à atteindre",
        "Niveau de défaut en bypass",
        "Temps maximal de coupure déclaré",
    )
    for marker in required_workspace:
        assert marker in workspace, marker

    required_types = (
        "ProtectionPowerElectronicSourceTopology",
        "power_electronic_source_evidence_complete",
        "power_electronic_current_limit_a",
        "power_electronic_bypass_fault_level_ka",
    )
    for marker in required_types:
        assert marker in types, marker

    assert (
        "power_electronic_source?: FunctionalAssessment"
        in shared_types
    )
    assert (
        "BLOCK4_POWER_ELECTRONIC_SOURCE_"
        "PROTECTION_EVIDENCE_V1"
        in engine
    )


if __name__ == "__main__":
    test_source_without_evidence_is_fail_closed()
    test_exact_source_evidence_is_verified()
    test_current_limit_below_trip_threshold_is_non_final()
    test_limit_duration_below_clearing_time_is_non_final()
    test_bypass_fault_level_below_project_is_non_final()
    test_no_bypass_evidence_is_supported()
    test_incomplete_source_evidence_is_rejected()
    test_source_evidence_on_other_source_is_rejected()
    test_topology_current_type_mismatch_is_rejected()
    test_frontend_and_engine_markers()
    print("BLOCK4_PHASE10_POWER_ELECTRONIC_SOURCE_EVIDENCE_OK")
