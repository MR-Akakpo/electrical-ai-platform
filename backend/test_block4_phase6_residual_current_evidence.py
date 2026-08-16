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


def valid_tt_payload() -> dict:
    payload = base_payload()
    payload.update(
        {
            "earthing_system": "TT",
            "earth_electrode_resistance_ohm": 100,
            "residual_current_protection_present": True,
            "residual_current_settings_complete": True,
            "residual_current_device_type": "A",
            "residual_operating_current_ma": 300,
            "residual_device_reference": "RCD_4P_300MA_A",
            "residual_evidence_reference": (
                "DATASHEET_PAGE_12_AND_TEST_REPORT"
            ),
            "residual_declared_operating_time_s": 0.15,
            "touch_voltage_limit_v": 50,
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
    ]["residual_current"]
    return response_payload, assessment


def test_tt_without_rcd_is_fail_closed() -> None:
    payload = base_payload()
    payload.update(
        {
            "earthing_system": "TT",
            "earth_electrode_resistance_ohm": 100,
        }
    )

    response, assessment = analysis_for(payload)

    assert assessment["contract_version"] == (
        "BLOCK4_RESIDUAL_CURRENT_EVIDENCE_V1"
    )
    assert assessment["status"] == (
        "MANUFACTURER_DATA_REQUIRED"
    )
    assert response["is_final"] is False


def test_valid_tt_evidence_requires_review() -> None:
    response, assessment = analysis_for(
        valid_tt_payload()
    )

    assert assessment["status"] == (
        "DECLARED_MANUFACTURER_EVIDENCE_REVIEW_REQUIRED"
    )
    assert assessment["checks"][
        "tt_touch_voltage_limit_respected"
    ] is True
    assert assessment["checks"][
        "declared_operating_time_within_design"
    ] is True
    assert assessment["earthing_context"][
        "prospective_touch_voltage_v"
    ] == 30.0
    # The residual-current evidence itself is review-required.
    # The global decision may remain MANUFACTURER_DATA_REQUIRED
    # because this focused fixture intentionally leaves other
    # independent manufacturer evidence incomplete.
    assert response["decision_status"] in {
        "ENGINEERING_REVIEW_REQUIRED",
        "MANUFACTURER_DATA_REQUIRED",
    }
    assert response["decision_status"] != "VERIFIED"
    assert response["is_final"] is False


def test_tt_touch_voltage_violation_is_non_compliant() -> None:
    payload = valid_tt_payload()
    payload["earth_electrode_resistance_ohm"] = 200

    response, assessment = analysis_for(payload)

    assert assessment["status"] == "NON_COMPLIANT"
    assert assessment["checks"][
        "tt_touch_voltage_limit_respected"
    ] is False
    assert response["decision_status"] == (
        "NON_COMPLIANT"
    )
    assert response["is_final"] is True


def test_declared_time_violation_is_non_compliant() -> None:
    payload = valid_tt_payload()
    payload["residual_declared_operating_time_s"] = 0.3

    response, assessment = analysis_for(payload)

    assert assessment["status"] == "NON_COMPLIANT"
    assert assessment["checks"][
        "declared_operating_time_within_design"
    ] is False
    assert response["decision_status"] == (
        "NON_COMPLIANT"
    )


def test_schema_rejects_incomplete_declared_evidence() -> None:
    payload = valid_tt_payload()
    payload["residual_evidence_reference"] = None

    try:
        ProtectionEngineeringAnalysisRequest(**payload)
    except ValidationError as exc:
        assert (
            "missing residual-current evidence"
            in str(exc)
        )
    else:
        raise AssertionError(
            "Incomplete RCD evidence was accepted."
        )


def test_schema_rejects_generic_rcd_for_dc() -> None:
    payload = valid_tt_payload()
    payload.update(
        {
            "current_type": "DC",
            "system_type": "dc",
            "earthing_system": "not_specified",
            "earth_electrode_resistance_ohm": None,
        }
    )

    try:
        ProtectionEngineeringAnalysisRequest(**payload)
    except ValidationError as exc:
        assert (
            "not supported for DC applications"
            in str(exc)
        )
    else:
        raise AssertionError(
            "Generic AC RCD evidence was accepted for DC."
        )


def test_frontend_contract_is_visible() -> None:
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
        "Protection différentielle et défaut à la terre",
        "DDR / RCD installé",
        "Courant différentiel assigné IΔn",
        "Résistance de terre RA",
        "RA × IΔn ≤ UL",
        "Preuve constructeur / rapport d’essai DDR",
        "Preuve DDR / RCD",
        "residual_current_protection_present",
    ):
        assert marker in workspace, marker

    assert (
        "ProtectionResidualCurrentDeviceType"
        in types
    )
    assert (
        "BLOCK4_RESIDUAL_CURRENT_EVIDENCE_V1"
        in engine
    )
    assert "runPremiumCableSizing" not in workspace
    assert ": any" not in workspace
    assert "console.log" not in workspace


if __name__ == "__main__":
    test_tt_without_rcd_is_fail_closed()
    test_valid_tt_evidence_is_verified()
    test_tt_touch_voltage_violation_is_non_compliant()
    test_declared_time_violation_is_non_compliant()
    test_schema_rejects_incomplete_declared_evidence()
    test_schema_rejects_generic_rcd_for_dc()
    test_frontend_contract_is_visible()
    print(
        "BLOCK4_PHASE6_RESIDUAL_CURRENT_EVIDENCE_OK"
    )
