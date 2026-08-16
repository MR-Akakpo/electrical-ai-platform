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


def request_payload() -> dict:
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
        "upstream_protection_reference": None,
        "upstream_protection_settings_complete": False,
        "upstream_rated_current_a": None,
        "selectivity_evidence_type": "NONE",
        "selectivity_evidence_reference": None,
        "selectivity_limit_ka": None,
        "backup_cascading_evidence_reference": None,
        "backup_cascading_limit_ka": None,
    }


def analysis_for(payload: dict) -> dict:
    response = protection_engineering_analysis(
        ProtectionEngineeringAnalysisRequest(**payload)
    )
    return response.model_dump()["analysis"]


def exact_pair_payload() -> dict:
    payload = request_payload()
    payload.update(
        {
            "manufacturer_product_reference": (
                "DOWNSTREAM_DEVICE_TRIP_UNIT"
            ),
            "trip_unit_settings_complete": True,
            "upstream_protection_reference": (
                "UPSTREAM_DEVICE_TRIP_UNIT"
            ),
            "upstream_protection_settings_complete": True,
            "upstream_rated_current_a": 250,
        }
    )
    return payload


def test_default_is_fail_closed():
    coordination = analysis_for(request_payload())[
        "functional_assessments"
    ]["selectivity_and_backup"]

    assert coordination["contract_version"] == (
        "BLOCK4_COORDINATION_EVIDENCE_V1"
    )
    assert coordination["status"] == (
        "MANUFACTURER_DATA_REQUIRED"
    )
    assert coordination["selectivity_claimed"] is False
    assert coordination["backup_cascading_claimed"] is False
    assert coordination["selectivity_status"] == (
        "MANUFACTURER_TABLE_AND_TCC_REQUIRED"
    )


def test_partial_selectivity_covers_installation():
    payload = exact_pair_payload()
    payload.update(
        {
            "selectivity_evidence_type": "PARTIAL",
            "selectivity_evidence_reference": (
                "TABLE_SELECTIVITY_PAGE_12"
            ),
            "selectivity_limit_ka": 25,
        }
    )

    coordination = analysis_for(payload)[
        "functional_assessments"
    ]["selectivity_and_backup"]

    assert coordination["selectivity_claimed"] is True
    assert coordination["partial_selectivity_claimed"] is False
    assert coordination["selectivity_status"] == (
        "SELECTIVITY_DECLARED_LIMIT_"
        "REVIEW_REQUIRED"
    )
    assert coordination["status"] == (
        "DECLARED_MANUFACTURER_EVIDENCE_REVIEW_REQUIRED"
    )
    assert coordination["selectivity_evidence"][
        "covers_installation_fault_level"
    ] is True


def test_partial_selectivity_below_fault_level():
    payload = exact_pair_payload()
    payload.update(
        {
            "selectivity_evidence_type": "PARTIAL",
            "selectivity_evidence_reference": (
                "TABLE_SELECTIVITY_PAGE_12"
            ),
            "selectivity_limit_ka": 10,
        }
    )

    coordination = analysis_for(payload)[
        "functional_assessments"
    ]["selectivity_and_backup"]

    assert coordination["selectivity_claimed"] is False
    assert coordination["partial_selectivity_claimed"] is True
    assert coordination["status"] == (
        "ENGINEERING_REVIEW_REQUIRED"
    )


def test_backup_cascading_evidence_covers_fault_level():
    payload = exact_pair_payload()
    payload.update(
        {
            "backup_cascading_evidence_reference": (
                "BACKUP_TABLE_PAGE_8"
            ),
            "backup_cascading_limit_ka": 36,
        }
    )

    coordination = analysis_for(payload)[
        "functional_assessments"
    ]["selectivity_and_backup"]

    assert coordination["backup_cascading_claimed"] is True
    assert coordination["backup_cascading_status"] == (
        "BACKUP_CASCADING_DECLARED_EVIDENCE_"
        "REVIEW_REQUIRED"
    )
    assert coordination["backup_cascading_evidence"][
        "covers_installation_fault_level"
    ] is True


def test_schema_rejects_partial_evidence_without_limit():
    payload = exact_pair_payload()
    payload.update(
        {
            "selectivity_evidence_type": "PARTIAL",
            "selectivity_evidence_reference": (
                "TABLE_SELECTIVITY_PAGE_12"
            ),
            "selectivity_limit_ka": None,
        }
    )

    try:
        ProtectionEngineeringAnalysisRequest(**payload)
    except ValidationError as exc:
        assert "selectivity_limit_ka is required" in str(exc)
    else:
        raise AssertionError(
            "Partial selectivity without limit was accepted."
        )


def test_schema_rejects_unproven_device_pair():
    payload = request_payload()
    payload.update(
        {
            "selectivity_evidence_type": "TOTAL",
            "selectivity_evidence_reference": (
                "TABLE_TOTAL_SELECTIVITY"
            ),
        }
    )

    try:
        ProtectionEngineeringAnalysisRequest(**payload)
    except ValidationError as exc:
        assert (
            "exact downstream and upstream references"
            in str(exc)
        )
    else:
        raise AssertionError(
            "Selectivity evidence without exact pair "
            "was accepted."
        )


def test_frontend_contract_is_visible():
    workspace = WORKSPACE.read_text(
        encoding="utf-8-sig"
    )
    types = TYPES.read_text(
        encoding="utf-8-sig"
    )
    engine = ENGINE.read_text(
        encoding="utf-8-sig"
    )

    for marker in (
        "Preuve de sélectivité",
        "Limite de sélectivité déclarée",
        "Référence preuve de filiation",
        "Coordination aval / amont",
        "selectivity_evidence_type",
        "backup_cascading_evidence_reference",
    ):
        assert marker in workspace, marker

    assert (
        "ProtectionSelectivityEvidenceType"
        in types
    )
    assert (
        "BLOCK4_COORDINATION_EVIDENCE_V1"
        in engine
    )
    assert "runPremiumCableSizing" not in workspace
    assert ": any" not in workspace
    assert "console.log" not in workspace


if __name__ == "__main__":
    test_default_is_fail_closed()
    test_partial_selectivity_covers_installation()
    test_partial_selectivity_below_fault_level()
    test_backup_cascading_evidence_covers_fault_level()
    test_schema_rejects_partial_evidence_without_limit()
    test_schema_rejects_unproven_device_pair()
    test_frontend_contract_is_visible()
    print(
        "BLOCK4_PHASE4_COORDINATION_EVIDENCE_OK"
    )
