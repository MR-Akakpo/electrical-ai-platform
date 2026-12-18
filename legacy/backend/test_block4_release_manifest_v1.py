import hashlib
import json
from pathlib import Path

from app.main import app


ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = (
    ROOT
    / "docs/releases/block4_protection_rc_v1_manifest.json"
)
RELEASE_NOTE_PATH = (
    ROOT
    / "docs/releases/BLOCK4_PROTECTION_RC_V1.md"
)

CANONICAL_ENDPOINT = "/engineering/protection/analysis"
LEGACY_ENDPOINT = (
    "/engineering/cable-sizing/protection/analysis"
)

EXPECTED_PHASE_MARKERS = {
    "test_block4_phase1_contract_status_traceability.py":
        "BLOCK4_PHASE1_CONTRACT_STATUS_TRACEABILITY_OK",
    "test_block4_phase2_protection_workspace.py":
        "BLOCK4_PHASE2_PROTECTION_WORKSPACE_OK",
    "test_block4_phase3_dedicated_protection_api.py":
        "BLOCK4_PHASE3_DEDICATED_PROTECTION_API_OK",
    "test_block4_phase4_coordination_evidence.py":
        "BLOCK4_PHASE4_COORDINATION_EVIDENCE_OK",
    "test_block4_phase5_trip_unit_settings.py":
        "BLOCK4_PHASE5_TRIP_UNIT_SETTINGS_OK",
    "test_block4_phase6_residual_current_evidence.py":
        "BLOCK4_PHASE6_RESIDUAL_CURRENT_EVIDENCE_OK",
    "test_block4_phase7_motor_coordination_evidence.py":
        "BLOCK4_PHASE7_MOTOR_COORDINATION_EVIDENCE_OK",
    "test_block4_phase8_transformer_protection_evidence.py":
        "BLOCK4_PHASE8_TRANSFORMER_PROTECTION_EVIDENCE_OK",
    "test_block4_phase9_generator_source_evidence.py":
        "BLOCK4_PHASE9_GENERATOR_SOURCE_EVIDENCE_OK",
    "test_block4_phase10_power_electronic_source_evidence.py":
        "BLOCK4_PHASE10_POWER_ELECTRONIC_SOURCE_EVIDENCE_OK",
    "test_block4_phase11_protection_api_extraction.py":
        "BLOCK4_PHASE11_PROTECTION_API_EXTRACTION_OK",
    "test_block4_release_candidate_v1.py":
        "BLOCK4_PROTECTION_RELEASE_CANDIDATE_V1_OK",
    "test_block4_protection_finalization_v1.py":
        "BLOCK4_PROTECTION_FINALIZATION_V1_OK",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()

    with path.open("rb") as stream:
        for chunk in iter(
            lambda: stream.read(1024 * 1024),
            b"",
        ):
            digest.update(chunk)

    return digest.hexdigest()


def load_manifest() -> dict:
    return json.loads(
        MANIFEST_PATH.read_text(
            encoding="utf-8-sig"
        )
    )


def test_manifest_identity_and_status() -> None:
    manifest = load_manifest()

    assert manifest["manifest_schema"] == (
        "BLOCK4_PROTECTION_RELEASE_MANIFEST_V1"
    )
    assert manifest["release_id"] == (
        "BLOCK4_PROTECTION_RC_V1"
    )
    assert manifest["status"] == (
        "RELEASE_CANDIDATE_VALIDATED"
    )
    assert (
        manifest["production_code_changed_by_phase13"]
        is False
    )


def test_critical_file_hashes_are_immutable() -> None:
    manifest = load_manifest()

    for relative_path, expected_hash in (
        manifest["critical_file_hashes"].items()
    ):
        path = ROOT / relative_path

        assert path.exists(), relative_path
        assert sha256_file(path) == expected_hash, (
            relative_path
        )


def test_openapi_routes_match_manifest() -> None:
    manifest = load_manifest()
    schema = app.openapi()

    canonical = schema["paths"][CANONICAL_ENDPOINT][
        "post"
    ]
    legacy = schema["paths"][LEGACY_ENDPOINT]["post"]

    assert manifest["canonical_endpoint"] == {
        "method": "POST",
        "path": CANONICAL_ENDPOINT,
        "deprecated": False,
    }
    assert manifest["legacy_alias"]["path"] == (
        LEGACY_ENDPOINT
    )
    assert manifest["legacy_alias"]["deprecated"] is True
    assert (
        manifest["legacy_alias"][
            "response_contract_equivalent"
        ]
        is True
    )

    assert canonical.get("deprecated") is not True
    assert legacy.get("deprecated") is True

    canonical_schema = canonical["responses"]["200"][
        "content"
    ]["application/json"]["schema"]
    legacy_schema = legacy["responses"]["200"][
        "content"
    ]["application/json"]["schema"]

    assert canonical_schema == legacy_schema


def test_contracts_are_present_in_source() -> None:
    manifest = load_manifest()

    engine = (
        ROOT
        / "backend/app/engineering/"
        "protection_engineering/engine.py"
    ).read_text(encoding="utf-8-sig")

    route = (
        ROOT
        / "backend/app/api/routes/"
        "protection_engineering_routes.py"
    ).read_text(encoding="utf-8-sig")

    qualification = (
        ROOT
        / "backend/app/engineering/"
        "protection_engineering/qualification.py"
    ).read_text(encoding="utf-8-sig")

    combined = (
        engine
        + "\n"
        + route
        + "\n"
        + qualification
    )

    for contract in manifest["contracts"].values():
        assert contract in combined, contract


def test_all_phase_markers_are_present() -> None:
    backend = ROOT / "backend"

    for filename, marker in (
        EXPECTED_PHASE_MARKERS.items()
    ):
        path = backend / filename

        assert path.exists(), filename
        text = path.read_text(encoding="utf-8-sig")
        assert marker in text, marker


def test_frontend_and_release_note_contract() -> None:
    service = (
        ROOT
        / "frontend/services/api/"
        "protection-engineering.ts"
    ).read_text(encoding="utf-8-sig")

    note = RELEASE_NOTE_PATH.read_text(
        encoding="utf-8-sig"
    )

    assert CANONICAL_ENDPOINT in service
    assert LEGACY_ENDPOINT not in service

    assert "BLOCK4_PROTECTION_RC_V1" in note
    assert CANONICAL_ENDPOINT in note
    assert LEGACY_ENDPOINT in note
    assert "fail-closed" in note
    assert "Aucun commit" in note


def test_quality_gate_is_frozen() -> None:
    quality = load_manifest()["quality_gate"]

    assert quality == {
        "frontend_lint_errors": 0,
        "frontend_lint_warnings": 0,
        "nextjs_build": "PASS",
        "typescript": "PASS",
        "regressions_phases_1_to_11": "PASS",
        "cable_sizing_regressions": "PASS",
        "nf2024_m2_contract": "UNCHANGED",
    }


if __name__ == "__main__":
    test_manifest_identity_and_status()
    test_critical_file_hashes_are_immutable()
    test_openapi_routes_match_manifest()
    test_contracts_are_present_in_source()
    test_all_phase_markers_are_present()
    test_frontend_and_release_note_contract()
    test_quality_gate_is_frozen()

    print("BLOCK4_PROTECTION_RELEASE_MANIFEST_V1_OK")
