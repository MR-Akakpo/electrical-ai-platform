import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app


ROOT = Path(__file__).resolve().parents[1]
FRONTEND_SERVICE = (
    ROOT
    / "frontend/services/api/protection-engineering.ts"
)

CANONICAL_ENDPOINT = "/engineering/protection/analysis"
LEGACY_ENDPOINT = (
    "/engineering/cable-sizing/protection/analysis"
)

client = TestClient(app)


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
        "upstream_protection_reference": None,
        "upstream_protection_settings_complete": False,
    }


def valid_ups_payload() -> dict:
    payload = base_payload()
    payload.update(
        {
            "source_type": "ups",
            "fault_current_min_ka": 0.6,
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


def post(path: str, payload: dict):
    return client.post(path, json=payload)


def test_canonical_http_contract() -> None:
    response = post(CANONICAL_ENDPOINT, base_payload())

    assert response.status_code == 200, response.text

    body = response.json()

    required_keys = {
        "module",
        "endpoint_contract_version",
        "engine_contract_version",
        "decision_status",
        "is_final",
        "analysis",
    }

    assert required_keys.issubset(body)
    assert body["module"] == "PROTECTION_ENGINEERING"
    assert body["endpoint_contract_version"] == (
        "BLOCK4_PROTECTION_ENDPOINT_V1"
    )

    decision = body["analysis"]["decision"]

    assert body["decision_status"] == decision["status"]
    assert body["is_final"] == decision["is_final"]


def test_canonical_and_legacy_http_equivalence() -> None:
    for payload in (
        base_payload(),
        valid_ups_payload(),
    ):
        canonical = post(CANONICAL_ENDPOINT, payload)
        legacy = post(LEGACY_ENDPOINT, payload)

        assert canonical.status_code == 200, canonical.text
        assert legacy.status_code == 200, legacy.text
        assert legacy.json() == canonical.json()


def test_openapi_deprecation_and_response_contract() -> None:
    schema = app.openapi()

    canonical = schema["paths"][CANONICAL_ENDPOINT]["post"]
    legacy = schema["paths"][LEGACY_ENDPOINT]["post"]

    assert canonical.get("deprecated") is not True
    assert legacy.get("deprecated") is True

    canonical_response = canonical["responses"]["200"][
        "content"
    ]["application/json"]["schema"]
    legacy_response = legacy["responses"]["200"][
        "content"
    ]["application/json"]["schema"]

    assert canonical_response == legacy_response


def test_invalid_payload_returns_422_on_both_routes() -> None:
    payload = base_payload()
    payload.pop("design_current_a")

    for endpoint in (
        CANONICAL_ENDPOINT,
        LEGACY_ENDPOINT,
    ):
        response = post(endpoint, payload)

        assert response.status_code == 422
        body = response.json()
        assert "detail" in body


def test_source_evidence_fail_closed_matrix() -> None:
    expected = {
        "transformer": {
            "assessment_key": "transformer_protection",
            "status": (
                "MANUFACTURER_TRANSFORMER_DATA_REQUIRED"
            ),
            "not_claimed_key": (
                "transformer_inrush_not_claimed"
            ),
        },
        "generator": {
            "assessment_key": "generator_protection",
            "status": (
                "MANUFACTURER_GENERATOR_DATA_REQUIRED"
            ),
            "not_claimed_key": (
                "source_envelope_not_claimed"
            ),
        },
        "ups": {
            "assessment_key": (
                "power_electronic_source"
            ),
            "status": (
                "MANUFACTURER_POWER_ELECTRONIC_DATA_REQUIRED"
            ),
            "not_claimed_key": (
                "source_envelope_not_claimed"
            ),
        },
    }

    for source_type, contract in expected.items():
        payload = base_payload()
        payload["source_type"] = source_type

        if source_type == "transformer":
            payload["load_type"] = "transformer"
        elif source_type == "ups":
            payload["fault_current_min_ka"] = 0.6

        response = post(CANONICAL_ENDPOINT, payload)

        assert response.status_code == 200, response.text

        body = response.json()
        assessment = body["analysis"][
            "functional_assessments"
        ][contract["assessment_key"]]

        assert body["decision_status"] == (
            "MANUFACTURER_DATA_REQUIRED"
        )
        assert body["is_final"] is False

        if source_type == "transformer":
            assert body["analysis"][
                "application_profile"
            ]["code"] == "TRANSFORMER"

        assert assessment["status"] == contract["status"]
        assert assessment[
            contract["not_claimed_key"]
        ] is True
        assert assessment["missing_data"]


def test_valid_ups_evidence_over_http() -> None:
    response = post(
        CANONICAL_ENDPOINT,
        valid_ups_payload(),
    )

    assert response.status_code == 200, response.text

    assessment = response.json()["analysis"][
        "functional_assessments"
    ]["power_electronic_source"]

    assert assessment["status"] == (
        "DECLARED_MANUFACTURER_EVIDENCE_REVIEW_REQUIRED"
    )
    assert assessment["failed_checks"] == []
    assert assessment["references"]["source"] == (
        "UPS_500KVA_EXACT_REFERENCE"
    )
    assert response.json()["decision_status"] == (
        "ENGINEERING_REVIEW_REQUIRED"
    )
    assert response.json()["is_final"] is False


def test_route_registration_is_unique() -> None:
    for endpoint in (
        CANONICAL_ENDPOINT,
        LEGACY_ENDPOINT,
    ):
        routes = [
            route
            for route in app.routes
            if route.path == endpoint
            and "POST" in (route.methods or set())
        ]

        assert len(routes) == 1


def test_frontend_targets_canonical_endpoint_only() -> None:
    service = FRONTEND_SERVICE.read_text(
        encoding="utf-8-sig"
    )

    assert CANONICAL_ENDPOINT in service
    assert LEGACY_ENDPOINT not in service


if __name__ == "__main__":
    test_canonical_http_contract()
    test_canonical_and_legacy_http_equivalence()
    test_openapi_deprecation_and_response_contract()
    test_invalid_payload_returns_422_on_both_routes()
    test_source_evidence_fail_closed_matrix()
    test_valid_ups_evidence_over_http()
    test_route_registration_is_unique()
    test_frontend_targets_canonical_endpoint_only()

    summary = {
        "release_candidate": "BLOCK4_PROTECTION_RC_V1",
        "canonical_endpoint": CANONICAL_ENDPOINT,
        "legacy_alias": LEGACY_ENDPOINT,
        "http_contract": "PASS",
        "openapi_contract": "PASS",
        "invalid_payload_422": "PASS",
        "source_fail_closed_matrix": [
            "transformer_load_profile",
            "generator_source",
            "ups_source",
        ],
        "frontend_endpoint": "CANONICAL_ONLY",
    }

    print(json.dumps(summary, indent=2))
    print("BLOCK4_PROTECTION_RELEASE_CANDIDATE_V1_OK")
