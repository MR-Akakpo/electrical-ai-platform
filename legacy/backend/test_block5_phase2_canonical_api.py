from __future__ import annotations

import hashlib
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app
from app.engineering.short_circuit.short_circuit_engine import (
    run_short_circuit_analysis,
)


ROOT = Path(__file__).resolve().parents[1]

CANONICAL_ENDPOINT = "/engineering/short-circuit/study"
LEGACY_ENDPOINT = "/engineering/short-circuit/analysis"

EXPECTED_HASHES = {
    "backend/app/api/routes/short_circuit_routes.py": (
        "b9daa351700470a37d33bf564aace8945294acaa12dee4a7c14a8860f8a0e5a5"
    ),
    "backend/app/api/router_registry.py": (
        "841ca222326ab10b1523275c664dd117cb4c070a68e9e6293c02ce50f4d4def5"
    ),
    "backend/app/engineering/short_circuit_engineering/engine.py": (
        "ff39f111e27b12849c5765a00b39e1d83b8024c1a924a6f18beb9a620d847ef9"
    ),
    "backend/app/schemas/short_circuit_engineering_schema.py": (
        "4c44f40555b4e75aa81e2111dd63aee8b201ac250ab6a085cba4ebfd6443ef9b"
    ),
    "backend/app/engineering/short_circuit/short_circuit_engine.py": (
        "68d531867491f0c5a4c34a537e1613cb0288e7bab945feee54cd93a4f4a4fddc"
    ),
    "docs/releases/block4_protection_rc_v1_manifest.json": (
        "60c128f4ff6a7d589d4ada11f9bae9ee104608a46ee5d34bb0e1aca55bf6c529"
    ),
}


client = TestClient(app)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()

    with path.open("rb") as stream:
        for chunk in iter(
            lambda: stream.read(1024 * 1024),
            b"",
        ):
            digest.update(chunk)

    return digest.hexdigest()


def transformer_study_payload() -> dict[str, object]:
    return {
        "study_mode": "transformer_screening",
        "source_type": "transformer",
        "current_type": "AC",
        "phase_system": "three_phase",
        "voltage_v": 400,
        "frequency_hz": 50,
        "transformer_power_kva": 1000,
        "transformer_impedance_percent": 6,
        "xr_ratio": 10,
        "breaker_capacity_ka": 36,
        "fault_duration_s": 0.2,
        "declared_ik_min_ka": None,
        "calculation_reference": (
            "BLOCK5_PHASE2_HTTP_TRANSFORMER_CASE"
        ),
        "assumptions_acknowledged": False,
    }


def legacy_payload() -> dict[str, object]:
    return {
        "transformer_power_kva": 1000,
        "voltage_v": 400,
        "impedance_percent": 6,
        "xr_ratio": 10,
        "breaker_capacity_ka": 36,
        "fault_duration_s": 0.2,
    }


def test_critical_hashes_and_block4_freeze() -> None:
    for relative_path, expected_hash in EXPECTED_HASHES.items():
        path = ROOT / relative_path

        assert path.exists(), relative_path
        assert sha256_file(path) == expected_hash, (
            relative_path
        )


def test_canonical_transformer_study_over_http() -> None:
    response = client.post(
        CANONICAL_ENDPOINT,
        json=transformer_study_payload(),
    )

    assert response.status_code == 200, response.text

    body = response.json()

    assert body["module"] == "SHORT_CIRCUIT_ENGINEERING"
    assert body["contract_version"] == (
        "BLOCK5_SHORT_CIRCUIT_CONTRACT_V1"
    )
    assert body["engine_version"] == (
        "BLOCK5_SHORT_CIRCUIT_ENGINE_V1"
    )
    assert body["decision"]["status"] == (
        "MINIMUM_FAULT_CURRENT_REQUIRED"
    )
    assert body["decision"]["is_final"] is False
    assert body["calculation_performed"] is True
    assert body["normative_claim"] is False
    assert body["results"]["ik_max_ka"] is not None
    assert body["results"]["ik_min_ka"] is None


def test_declared_fault_levels_over_http() -> None:
    payload = {
        "study_mode": "declared_fault_levels",
        "source_type": "utility",
        "current_type": "AC",
        "phase_system": "three_phase",
        "voltage_v": 400,
        "frequency_hz": 50,
        "xr_ratio": 10,
        "breaker_capacity_ka": 36,
        "fault_duration_s": 0.2,
        "declared_ik_max_ka": 25,
        "declared_ik_min_ka": 3,
        "evidence_reference": (
            "NETWORK_STUDY_REV_A_PAGE_18"
        ),
        "assumptions_acknowledged": True,
    }

    response = client.post(
        CANONICAL_ENDPOINT,
        json=payload,
    )

    assert response.status_code == 200, response.text

    body = response.json()

    assert body["decision"]["status"] == (
        "DECLARED_FAULT_LEVELS_ACCEPTED"
    )
    assert body["decision"]["is_final"] is True
    assert body["decision"]["claim_level"] == (
        "DECLARED_EVIDENCE"
    )
    assert body["calculation_performed"] is False
    assert body["normative_claim"] is False
    assert body["results"]["ik_max_ka"] == 25
    assert body["results"]["ik_min_ka"] == 3


def test_iec60909_remains_fail_closed_over_http() -> None:
    response = client.post(
        CANONICAL_ENDPOINT,
        json={
            "study_mode": "iec60909",
            "source_type": "mixed",
            "current_type": "AC",
            "phase_system": "three_phase",
            "voltage_v": 400,
            "frequency_hz": 50,
            "assumptions_acknowledged": True,
        },
    )

    assert response.status_code == 200, response.text

    body = response.json()

    assert body["decision"]["status"] == (
        "IEC60909_METHOD_REQUIRED"
    )
    assert body["decision"]["is_final"] is False
    assert body["calculation_performed"] is False
    assert body["normative_claim"] is False
    assert body["method"]["standard"] == "IEC 60909"
    assert body["method"]["status"] == "NOT_IMPLEMENTED"


def test_invalid_contract_payloads_return_422() -> None:
    extra_field_payload = transformer_study_payload()
    extra_field_payload["hidden_default"] = 123

    response = client.post(
        CANONICAL_ENDPOINT,
        json=extra_field_payload,
    )

    assert response.status_code == 422

    inconsistent_payload = {
        "study_mode": "declared_fault_levels",
        "source_type": "utility",
        "voltage_v": 400,
        "fault_duration_s": 0.2,
        "declared_ik_max_ka": 5,
        "declared_ik_min_ka": 8,
        "evidence_reference": "INVALID_ORDER_CASE",
        "assumptions_acknowledged": True,
    }

    response = client.post(
        CANONICAL_ENDPOINT,
        json=inconsistent_payload,
    )

    assert response.status_code == 422


def test_legacy_endpoint_is_behaviorally_unchanged() -> None:
    payload = legacy_payload()

    response = client.post(
        LEGACY_ENDPOINT,
        json=payload,
    )

    assert response.status_code == 200, response.text

    expected = run_short_circuit_analysis(
        transformer_power_kva=1000,
        voltage_v=400,
        impedance_percent=6,
        xr_ratio=10,
        breaker_capacity_ka=36,
        fault_duration_s=0.2,
    )

    assert response.json() == expected


def test_openapi_and_route_registration() -> None:
    schema = app.openapi()

    assert CANONICAL_ENDPOINT in schema["paths"]
    assert LEGACY_ENDPOINT in schema["paths"]

    canonical = schema["paths"][CANONICAL_ENDPOINT]["post"]
    legacy = schema["paths"][LEGACY_ENDPOINT]["post"]

    assert canonical.get("deprecated") is not True
    assert legacy.get("deprecated") is not True
    assert canonical["operationId"] != legacy["operationId"]

    canonical_schema = canonical["responses"]["200"][
        "content"
    ]["application/json"]["schema"]

    assert canonical_schema["$ref"].endswith(
        "/ShortCircuitEngineeringResponse"
    )

    for endpoint in (
        CANONICAL_ENDPOINT,
        LEGACY_ENDPOINT,
    ):
        matches = [
            route
            for route in app.routes
            if route.path == endpoint
            and "POST" in (route.methods or set())
        ]

        assert len(matches) == 1


if __name__ == "__main__":
    test_critical_hashes_and_block4_freeze()
    test_canonical_transformer_study_over_http()
    test_declared_fault_levels_over_http()
    test_iec60909_remains_fail_closed_over_http()
    test_invalid_contract_payloads_return_422()
    test_legacy_endpoint_is_behaviorally_unchanged()
    test_openapi_and_route_registration()

    print("BLOCK5_PHASE2_CANONICAL_API_OK")
