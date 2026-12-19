from pathlib import Path

from pydantic import ValidationError

from app.api.routes.premium_cable_sizing_routes import (
    protection_engineering_analysis as legacy_protection_engineering_analysis,
)
from app.api.routes.protection_engineering_routes import (
    canonical_protection_engineering_analysis,
)
from app.main import app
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
SERVICE = (
    FRONTEND
    / "services/api/protection-engineering.ts"
)
TYPES = FRONTEND / "types/protection-engineering.ts"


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
    }


def test_dedicated_routes_are_registered_once():
    canonical_path = "/engineering/protection/analysis"
    legacy_path = (
        "/engineering/cable-sizing/protection/analysis"
    )

    canonical_routes = [
        route
        for route in app.routes
        if route.path == canonical_path
        and "POST" in (route.methods or set())
    ]
    legacy_routes = [
        route
        for route in app.routes
        if route.path == legacy_path
        and "POST" in (route.methods or set())
    ]

    assert len(canonical_routes) == 1
    assert len(legacy_routes) == 1
    assert canonical_routes[0].name == (
        "canonical_protection_engineering_analysis"
    )
    assert legacy_routes[0].name == (
        "protection_engineering_analysis"
    )


def test_direct_contract_does_not_execute_cable_sizing():
    response = canonical_protection_engineering_analysis(
        ProtectionEngineeringAnalysisRequest(
            **request_payload()
        )
    )
    payload = response.model_dump()
    analysis = payload["analysis"]

    assert payload["module"] == "PROTECTION_ENGINEERING"
    assert payload["endpoint_contract_version"] == (
        "BLOCK4_PROTECTION_ENDPOINT_V1"
    )
    assert payload["engine_contract_version"] == (
        "BLOCK4_PROTECTION_CONTRACT_V1"
    )

    assert "selected_cable" not in analysis
    assert "optimized_cable" not in analysis
    assert "evaluated_options" not in analysis

    assert analysis["overload_check"]["ib_a"] == 125
    assert analysis["overload_check"]["in_a"] == 160
    assert analysis["overload_check"]["iz_a"] == 190
    assert (
        analysis["breaking_capacity_check"]["compliant"]
        is True
    )
    assert payload["decision_status"] != "VERIFIED"
    assert payload["is_final"] is False


def test_breaking_capacity_failure_is_final_negative():
    payload = request_payload()
    payload["breaking_capacity_ka"] = 10

    response = canonical_protection_engineering_analysis(
        ProtectionEngineeringAnalysisRequest(**payload)
    )
    result = response.model_dump()

    assert result["decision_status"] == "NON_COMPLIANT"
    assert result["is_final"] is True
    assert (
        result["analysis"]["breaking_capacity_check"][
            "compliant"
        ]
        is False
    )


def test_schema_rejects_inconsistent_fault_currents():
    payload = request_payload()
    payload["fault_current_min_ka"] = 20

    try:
        ProtectionEngineeringAnalysisRequest(**payload)
    except ValidationError as exc:
        assert (
            "fault_current_min_ka must be "
            "<= fault_current_max_ka"
        ) in str(exc)
    else:
        raise AssertionError(
            "Inconsistent fault currents were accepted."
        )


def test_frontend_uses_only_dedicated_protection_api():
    workspace = WORKSPACE.read_text(encoding="utf-8-sig")
    service = SERVICE.read_text(encoding="utf-8-sig")
    types = TYPES.read_text(encoding="utf-8-sig")

    assert "runProtectionEngineeringAnalysis" in workspace
    assert "runPremiumCableSizing" not in workspace
    assert "PremiumCableSizingRequest" not in workspace
    assert "Ampacité corrigée Iz" in workspace
    assert "Calibre de protection In" in workspace
    assert "Pouvoir de coupure" in workspace

    assert "/engineering/protection/analysis" in service
    assert (
        "/engineering/cable-sizing/protection/analysis"
        not in service
    )
    assert "BLOCK4_PROTECTION_ENDPOINT_V1" in types
    assert ": any" not in workspace
    assert "console.log" not in workspace


def test_legacy_alias_matches_canonical_contract():
    request = ProtectionEngineeringAnalysisRequest(
        **request_payload()
    )

    canonical = (
        canonical_protection_engineering_analysis(
            request
        ).model_dump()
    )
    legacy = (
        legacy_protection_engineering_analysis(
            request
        ).model_dump()
    )

    assert legacy == canonical


if __name__ == "__main__":
    test_dedicated_routes_are_registered_once()
    test_direct_contract_does_not_execute_cable_sizing()
    test_breaking_capacity_failure_is_final_negative()
    test_schema_rejects_inconsistent_fault_currents()
    test_frontend_uses_only_dedicated_protection_api()
    test_legacy_alias_matches_canonical_contract()
    print("BLOCK4_PHASE3_DEDICATED_PROTECTION_API_OK")
