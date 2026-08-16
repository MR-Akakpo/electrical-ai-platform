from __future__ import annotations

import hashlib
from pathlib import Path

from pydantic import ValidationError

from app.engineering.short_circuit.short_circuit_engine import (
    run_short_circuit_analysis,
)
from app.engineering.short_circuit_engineering.engine import (
    CONTRACT_VERSION,
    ENGINE_VERSION,
    run_short_circuit_engineering,
)
from app.schemas.short_circuit_engineering_schema import (
    ShortCircuitEngineeringRequest,
    ShortCircuitEngineeringResponse,
)


ROOT = Path(__file__).resolve().parents[1]

LEGACY_HASHES = {
    "backend/app/api/routes/short_circuit_routes.py": (
        "b9daa351700470a37d33bf564aace894"
        "5294acaa12dee4a7c14a8860f8a0e5a5"
    ),
    "backend/app/api/router_registry.py": (
        "841ca222326ab10b1523275c664dd117c"
        "b4c070a68e9e6293c02ce50f4d4def5"
    ),
    "backend/app/engineering/short_circuit/formulas.py": (
        "1d6ae3f7cd3e8616a61c7e481c88595"
        "5246dfb40463484ae429bf3c2a9683d6c"
    ),
    "backend/app/engineering/short_circuit/"
    "schneider_icc_engine.py": (
        "aef4ab7a78114e22e001ded4d7bd91fe"
        "1a3575f5c4e59b688e1d6136275e7ae4"
    ),
    "backend/app/engineering/short_circuit/"
    "schneider_icc_tables.py": (
        "b2550cfff875d84d1fc6b37ae3a56345"
        "eb568f295bb67d5270b8233a0cc6e74a"
    ),
    "backend/app/engineering/short_circuit/"
    "short_circuit_engine.py": (
        "68d531867491f0c5a4c34a537e1613cb"
        "0288e7bab945feee54cd93a4f4a4fddc"
    ),
    "frontend/app/engineering/short-circuit/page.tsx": (
        "3b116d7346c0e1809b9dc4ae4ca97ccf"
        "78181e8b98eddf3a2968bb92e3425aea"
    ),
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


def transformer_payload() -> dict[str, object]:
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
        "declared_ik_max_ka": None,
        "declared_ik_min_ka": None,
        "evidence_reference": None,
        "calculation_reference": (
            "LEGACY_TRANSFORMER_SCREENING_CASE_001"
        ),
        "assumptions_acknowledged": False,
    }


def test_contract_identity() -> None:
    assert CONTRACT_VERSION == (
        "BLOCK5_SHORT_CIRCUIT_CONTRACT_V1"
    )
    assert ENGINE_VERSION == (
        "BLOCK5_SHORT_CIRCUIT_ENGINE_V1"
    )


def test_schema_is_strict_and_ordered() -> None:
    try:
        ShortCircuitEngineeringRequest(
            study_mode="declared_fault_levels",
            source_type="utility",
            voltage_v=400,
            declared_ik_max_ka=10,
            declared_ik_min_ka=12,
        )
    except ValidationError:
        pass
    else:
        raise AssertionError(
            "Ik min greater than Ik max must be rejected."
        )

    try:
        ShortCircuitEngineeringRequest(
            study_mode="iec60909",
            voltage_v=400,
            hidden_default=123,
        )
    except ValidationError:
        pass
    else:
        raise AssertionError(
            "Unknown fields must be rejected."
        )


def test_legacy_short_circuit_files_are_unchanged() -> None:
    for relative_path, expected_hash in LEGACY_HASHES.items():
        path = ROOT / relative_path
        assert path.exists(), relative_path
        assert sha256_file(path) == expected_hash, relative_path


def test_incomplete_transformer_screening_fails_closed() -> None:
    request = ShortCircuitEngineeringRequest(
        study_mode="transformer_screening",
        source_type="transformer",
        voltage_v=400,
    )
    result = run_short_circuit_engineering(
        request.to_engine_payload()
    )

    assert result["decision"]["status"] == (
        "INPUT_DATA_REQUIRED"
    )
    assert result["decision"]["is_final"] is False
    assert result["calculation_performed"] is False
    assert result["normative_claim"] is False
    assert "transformer_power_kva" in result[
        "missing_fields"
    ]


def test_transformer_screening_source_is_explicit() -> None:
    payload = transformer_payload()
    payload["source_type"] = "utility"

    request = ShortCircuitEngineeringRequest(**payload)
    result = run_short_circuit_engineering(
        request.to_engine_payload()
    )

    assert result["decision"]["status"] == (
        "UNSUPPORTED_SOURCE_CONFIGURATION"
    )
    assert result["calculation_performed"] is False


def test_transformer_screening_matches_legacy_engine() -> None:
    payload = transformer_payload()
    request = ShortCircuitEngineeringRequest(**payload)

    result = run_short_circuit_engineering(
        request.to_engine_payload()
    )
    response = ShortCircuitEngineeringResponse(
        **result
    )

    legacy = run_short_circuit_analysis(
        transformer_power_kva=1000,
        voltage_v=400,
        impedance_percent=6,
        xr_ratio=10,
        breaker_capacity_ka=36,
        fault_duration_s=0.2,
    )

    assert response.module == "SHORT_CIRCUIT_ENGINEERING"
    assert response.results["ik_max_ka"] == legacy[
        "three_phase_short_circuit_ka"
    ]
    assert response.results[
        "peak_current_ka"
    ] == legacy["peak_short_circuit_ka"]
    assert response.results[
        "thermal_stress_ka2s"
    ] == legacy["thermal_stress_kA2s"]
    assert response.decision.status == (
        "MINIMUM_FAULT_CURRENT_REQUIRED"
    )
    assert response.decision.is_final is False
    assert response.normative_claim is False
    assert response.traceability[
        "legacy_short_circuit_engine_reused"
    ] is True
    assert response.traceability[
        "iec60909_claimed"
    ] is False


def test_screening_with_declared_minimum_is_non_normative() -> None:
    payload = transformer_payload()
    payload["declared_ik_min_ka"] = 5

    request = ShortCircuitEngineeringRequest(**payload)
    result = run_short_circuit_engineering(
        request.to_engine_payload()
    )

    assert result["decision"]["status"] == (
        "SCREENING_COMPLETE_NON_NORMATIVE"
    )
    assert result["decision"]["is_final"] is False
    assert result["decision"]["claim_level"] == (
        "SCREENING_ONLY"
    )
    assert result["results"]["ik_min_ka"] == 5
    assert result["normative_claim"] is False


def test_inconsistent_screening_levels_are_rejected() -> None:
    payload = transformer_payload()
    payload["declared_ik_min_ka"] = 100

    request = ShortCircuitEngineeringRequest(**payload)
    result = run_short_circuit_engineering(
        request.to_engine_payload()
    )

    assert result["decision"]["status"] == (
        "INCONSISTENT_FAULT_LEVELS"
    )
    assert result["decision"]["is_final"] is False


def test_declared_levels_require_traceability() -> None:
    request = ShortCircuitEngineeringRequest(
        study_mode="declared_fault_levels",
        source_type="utility",
        voltage_v=400,
        declared_ik_max_ka=25,
        declared_ik_min_ka=3,
        fault_duration_s=0.2,
    )
    result = run_short_circuit_engineering(
        request.to_engine_payload()
    )

    assert result["decision"]["status"] == (
        "DECLARED_EVIDENCE_REQUIRED"
    )
    assert result["decision"]["is_final"] is False
    assert "evidence_reference" in result[
        "missing_fields"
    ]
    assert "assumptions_acknowledged" in result[
        "missing_fields"
    ]


def test_declared_levels_are_accepted_as_evidence_only() -> None:
    request = ShortCircuitEngineeringRequest(
        study_mode="declared_fault_levels",
        source_type="utility",
        voltage_v=400,
        xr_ratio=10,
        breaker_capacity_ka=36,
        fault_duration_s=0.2,
        declared_ik_max_ka=25,
        declared_ik_min_ka=3,
        evidence_reference=(
            "NETWORK_STUDY_REV_A_PAGE_18"
        ),
        assumptions_acknowledged=True,
    )
    result = run_short_circuit_engineering(
        request.to_engine_payload()
    )
    response = ShortCircuitEngineeringResponse(
        **result
    )

    assert response.decision.status == (
        "DECLARED_FAULT_LEVELS_ACCEPTED"
    )
    assert response.decision.is_final is True
    assert response.decision.claim_level == (
        "DECLARED_EVIDENCE"
    )
    assert response.calculation_performed is False
    assert response.normative_claim is False
    assert response.results["ik_max_ka"] == 25
    assert response.results["ik_min_ka"] == 3
    assert response.traceability[
        "evidence_reference"
    ] == "NETWORK_STUDY_REV_A_PAGE_18"


def test_iec60909_mode_is_explicitly_reserved() -> None:
    request = ShortCircuitEngineeringRequest(
        study_mode="iec60909",
        source_type="mixed",
        voltage_v=400,
        assumptions_acknowledged=True,
    )
    result = run_short_circuit_engineering(
        request.to_engine_payload()
    )

    assert result["decision"]["status"] == (
        "IEC60909_METHOD_REQUIRED"
    )
    assert result["decision"]["is_final"] is False
    assert result["calculation_performed"] is False
    assert result["normative_claim"] is False
    assert result["method"]["standard"] == "IEC 60909"
    assert result["method"]["status"] == (
        "NOT_IMPLEMENTED"
    )
    assert result["traceability"][
        "iec60909_claimed"
    ] is False


if __name__ == "__main__":
    test_contract_identity()
    test_schema_is_strict_and_ordered()
    test_legacy_short_circuit_files_are_unchanged()
    test_incomplete_transformer_screening_fails_closed()
    test_transformer_screening_source_is_explicit()
    test_transformer_screening_matches_legacy_engine()
    test_screening_with_declared_minimum_is_non_normative()
    test_inconsistent_screening_levels_are_rejected()
    test_declared_levels_require_traceability()
    test_declared_levels_are_accepted_as_evidence_only()
    test_iec60909_mode_is_explicitly_reserved()

    print("BLOCK5_PHASE1_CONTRACT_STATUS_TRACEABILITY_OK")
