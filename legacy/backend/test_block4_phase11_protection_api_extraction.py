from pathlib import Path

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
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
PREMIUM_ROUTE = (
    BACKEND
    / "app/api/routes/premium_cable_sizing_routes.py"
)
CANONICAL_ROUTE = (
    BACKEND
    / "app/api/routes/protection_engineering_routes.py"
)
ROUTER_REGISTRY = (
    BACKEND
    / "app/api/router_registry.py"
)
SERVICE = (
    FRONTEND
    / "services/api/protection-engineering.ts"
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
    }


def post_routes(path: str):
    return [
        route
        for route in app.routes
        if route.path == path
        and "POST" in (route.methods or set())
    ]


def test_canonical_and_legacy_routes_are_registered_once():
    canonical = post_routes(
        "/engineering/protection/analysis"
    )
    legacy = post_routes(
        "/engineering/cable-sizing/protection/analysis"
    )

    assert len(canonical) == 1
    assert len(legacy) == 1
    assert canonical[0].name == (
        "canonical_protection_engineering_analysis"
    )
    assert legacy[0].name == (
        "protection_engineering_analysis"
    )


def test_canonical_and_legacy_contracts_are_identical():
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

    assert canonical == legacy
    assert canonical["module"] == (
        "PROTECTION_ENGINEERING"
    )
    assert canonical["endpoint_contract_version"] == (
        "BLOCK4_PROTECTION_ENDPOINT_V1"
    )


def test_business_logic_is_extracted_from_premium_router():
    premium = PREMIUM_ROUTE.read_text(
        encoding="utf-8-sig"
    )
    canonical = CANONICAL_ROUTE.read_text(
        encoding="utf-8-sig"
    )

    assert (
        "build_protection_engineering_result"
        not in premium
    )
    assert (
        "canonical_protection_engineering_analysis"
        in premium
    )
    assert "deprecated=True" in premium

    assert (
        "build_protection_engineering_result"
        in canonical
    )
    assert (
        'prefix="/engineering/protection"'
        in canonical
    )
    assert (
        "BLOCK4_PROTECTION_ENDPOINT_V1"
        in canonical
    )


def test_router_registry_contains_dedicated_module_once():
    registry = ROUTER_REGISTRY.read_text(
        encoding="utf-8-sig"
    )
    module_name = (
        "app.api.routes.protection_engineering_routes"
    )

    assert registry.count(module_name) == 1
    assert "protection_engineering_router" in registry


def test_frontend_uses_canonical_endpoint_only():
    service = SERVICE.read_text(
        encoding="utf-8-sig"
    )

    assert "/engineering/protection/analysis" in service
    assert (
        "/engineering/cable-sizing/protection/analysis"
        not in service
    )


if __name__ == "__main__":
    test_canonical_and_legacy_routes_are_registered_once()
    test_canonical_and_legacy_contracts_are_identical()
    test_business_logic_is_extracted_from_premium_router()
    test_router_registry_contains_dedicated_module_once()
    test_frontend_uses_canonical_endpoint_only()
    print("BLOCK4_PHASE11_PROTECTION_API_EXTRACTION_OK")
