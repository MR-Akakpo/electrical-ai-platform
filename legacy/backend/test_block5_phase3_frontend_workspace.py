from __future__ import annotations

import hashlib
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app


ROOT = Path(__file__).resolve().parents[1]

CANONICAL_ENDPOINT = "/engineering/short-circuit/study"
LEGACY_ENDPOINT = "/engineering/short-circuit/analysis"

EXPECTED_HASHES = {
    "frontend/app/engineering/short-circuit/page.tsx": (
        "3b116d7346c0e1809b9dc4ae4ca97ccf78181e8b98eddf3a2968bb92e3425aea"
    ),
    "frontend/types/short-circuit-engineering.ts": (
        "e17f3416a8381454df3f7bf8a7d7d4d44ba53df223b4a42edde4d5d69df41313"
    ),
    "frontend/services/api/short-circuit-engineering.ts": (
        "4e8a584773b0c8033fc0b440a89c8e5d370871a8749176902b3ba2b527ef5f36"
    ),
    "frontend/components/engineering/short-circuit/"
    "short-circuit-engineering-workspace.tsx": (
        "9ab40142b3b936e3665f10d5097bca98f90943dd37b584275c50072277c9a6ab"
    ),
    "backend/app/api/routes/short_circuit_routes.py": (
        "b9daa351700470a37d33bf564aace8945294acaa12dee4a7c14a8860f8a0e5a5"
    ),
    "backend/app/engineering/short_circuit_engineering/engine.py": (
        "ff39f111e27b12849c5765a00b39e1d83b8024c1a924a6f18beb9a620d847ef9"
    ),
    "backend/app/schemas/short_circuit_engineering_schema.py": (
        "4c44f40555b4e75aa81e2111dd63aee8b201ac250ab6a085cba4ebfd6443ef9b"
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


def test_exact_hashes_and_block4_freeze() -> None:
    for relative_path, expected_hash in EXPECTED_HASHES.items():
        path = ROOT / relative_path

        assert path.exists(), relative_path
        assert sha256_file(path) == expected_hash, (
            relative_path
        )


def test_frontend_page_uses_workspace() -> None:
    text = (
        ROOT
        / "frontend/app/engineering/short-circuit/page.tsx"
    ).read_text(encoding="utf-8-sig")

    assert "ShortCircuitEngineeringWorkspace" in text
    assert (
        "@/components/engineering/short-circuit/"
        "short-circuit-engineering-workspace"
        in text
    )
    assert "Module en cours d’industrialisation" not in text


def test_frontend_service_uses_only_canonical_endpoint() -> None:
    text = (
        ROOT
        / "frontend/services/api/"
        "short-circuit-engineering.ts"
    ).read_text(encoding="utf-8-sig")

    assert CANONICAL_ENDPOINT in text
    assert LEGACY_ENDPOINT not in text
    assert "runShortCircuitEngineeringStudy" in text


def test_workspace_exposes_all_contract_modes() -> None:
    text = (
        ROOT
        / "frontend/components/engineering/"
        "short-circuit/"
        "short-circuit-engineering-workspace.tsx"
    ).read_text(encoding="utf-8-sig")

    for marker in (
        '"transformer_screening"',
        '"declared_fault_levels"',
        '"iec60909"',
        "runShortCircuitEngineeringStudy",
        "BLOCK5_SHORT_CIRCUIT_CONTRACT_V1",
        "Ik max",
        "Ik min",
        "normative_claim",
    ):
        assert marker in text, marker

    assert "fetch(" not in text
    assert LEGACY_ENDPOINT not in text


def test_frontend_types_match_backend_contract() -> None:
    text = (
        ROOT
        / "frontend/types/short-circuit-engineering.ts"
    ).read_text(encoding="utf-8-sig")

    for marker in (
        "ShortCircuitEngineeringRequest",
        "ShortCircuitEngineeringResponse",
        "ShortCircuitDecision",
        "ShortCircuitStudyMode",
        "declared_ik_max_ka",
        "declared_ik_min_ka",
        "normative_claim",
        "missing_fields",
        "traceability",
    ):
        assert marker in text, marker


def test_canonical_endpoint_still_operates() -> None:
    response = client.post(
        CANONICAL_ENDPOINT,
        json={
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
            "calculation_reference": (
                "BLOCK5_PHASE3_FRONTEND_HTTP_CASE"
            ),
            "assumptions_acknowledged": False,
        },
    )

    assert response.status_code == 200, response.text
    body = response.json()

    assert body["contract_version"] == (
        "BLOCK5_SHORT_CIRCUIT_CONTRACT_V1"
    )
    assert body["decision"]["status"] == (
        "MINIMUM_FAULT_CURRENT_REQUIRED"
    )


if __name__ == "__main__":
    test_exact_hashes_and_block4_freeze()
    test_frontend_page_uses_workspace()
    test_frontend_service_uses_only_canonical_endpoint()
    test_workspace_exposes_all_contract_modes()
    test_frontend_types_match_backend_contract()
    test_canonical_endpoint_still_operates()

    print("BLOCK5_PHASE3_FRONTEND_WORKSPACE_OK")
