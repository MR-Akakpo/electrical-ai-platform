from __future__ import annotations

import json
from pathlib import Path

from app.engineering.protection_engineering.qualification import (
    CONTRACT_VERSION,
    build_protection_engineering_qualification,
)


ROOT = Path(__file__).resolve().parents[1]

ENGINE = (
    ROOT
    / "backend/app/engineering/"
    "protection_engineering/engine.py"
)
QUALIFICATION = (
    ROOT
    / "backend/app/engineering/"
    "protection_engineering/qualification.py"
)
CABLE_UI = (
    ROOT
    / "frontend/components/engineering/"
    "cable-sizing/protection-section.tsx"
)
WORKSPACE = (
    ROOT
    / "frontend/components/engineering/"
    "protection/protection-engineering-workspace.tsx"
)
EXPORT_MODAL = (
    ROOT
    / "frontend/components/engineering/"
    "cable-sizing/export-modal.tsx"
)
TYPES = (
    ROOT
    / "frontend/types/cable-sizing-ui.ts"
)
MANIFEST = (
    ROOT
    / "docs/releases/"
    "block4_protection_rc_v1_manifest.json"
)


def base_analysis() -> dict:
    not_applicable = {
        "status": "NOT_APPLICABLE",
    }

    functional = {
        "magnetic_or_short_time_trip": {
            "status": "REFERENCE_FAULT_PROOF_AVAILABLE",
        },
        "trip_unit_settings": {
            "status": "VERIFIED_FROM_DECLARED_MANUFACTURER_EVIDENCE",
        },
        "earth_fault": {
            "status": "VERIFIED",
        },
        "residual_current": not_applicable,
        "neutral_harmonics": {
            "status": "NO_SPECIAL_NEUTRAL_ALERT_FROM_THDI",
        },
        "source_behaviour": {
            "status": "STANDARD_SOURCE_MODEL",
        },
        "voltage_frequency_scope": {
            "status": "WITHIN_MODELED_LV_SCOPE",
        },
        "service_context": {
            "status": "STANDARD_SERVICE_CONTEXT",
        },
        "dc_application": not_applicable,
        "motor_coordination": not_applicable,
        "transformer_protection": not_applicable,
        "generator_protection": not_applicable,
        "power_electronic_source": not_applicable,
        "selectivity_and_backup": not_applicable,
    }

    return {
        "decision": {
            "status": "VERIFIED",
            "is_final": True,
            "is_compliant": True,
        },
        "overall_status": "VERIFIED",
        "overload_check": {
            "ib_le_in_le_iz": True,
            "i2_le_1_45_iz": True,
        },
        "breaking_capacity_check": {
            "compliant": True,
        },
        "functional_assessments": functional,
        "missing_data": [],
        "selected_device": {
            "manufacturer_product_reference": (
                "EXACT_DEVICE_REFERENCE"
            ),
        },
        "fault_currents": {
            "fault_current_min_ka": 1.2,
            "fault_current_min_source": (
                "DECLARED_CALCULATION"
            ),
        },
        "traceability": {
            "engine_version": "ENGINE_TEST",
            "contract_version": (
                "BLOCK4_PROTECTION_CONTRACT_V1"
            ),
        },
    }


def test_declared_evidence_keeps_final_gate_closed() -> None:
    result = build_protection_engineering_qualification(
        base_analysis()
    )

    assert result["contract_version"] == CONTRACT_VERSION
    assert result["status"] == (
        "ENGINEERING_REVIEW_REQUIRED"
    )
    assert result["final_validation_allowed"] is False
    assert result["pending_function_count"] >= 1



def test_breaking_capacity_failure_is_critical() -> None:
    analysis = base_analysis()
    analysis["decision"] = {
        "status": "NON_COMPLIANT",
        "is_final": True,
        "is_compliant": False,
    }
    analysis["breaking_capacity_check"] = {
        "status": "VERIFIED",
        "compliant": False,
    }

    result = build_protection_engineering_qualification(
        analysis
    )

    assert result["status"] == "NON_COMPLIANT"
    assert result["critical_issue_count"] >= 1
    assert result["final_validation_allowed"] is False
    assert any(
        action["code"]
        == "CORRECT_BREAKING_CAPACITY"
        for action in result["required_actions"]
    )


def test_missing_manufacturer_evidence_is_fail_closed() -> None:
    analysis = base_analysis()
    analysis["decision"] = {
        "status": "MANUFACTURER_DATA_REQUIRED",
        "is_final": False,
        "is_compliant": None,
    }
    analysis["functional_assessments"][
        "trip_unit_settings"
    ] = {
        "status": "MANUFACTURER_DATA_REQUIRED",
        "missing_data": [
            "trip_curve_evidence_reference",
        ],
    }
    analysis["missing_data"] = [
        "trip_curve_evidence_reference",
    ]

    result = build_protection_engineering_qualification(
        analysis
    )

    assert result["status"] == (
        "MANUFACTURER_DATA_REQUIRED"
    )
    assert result["final_validation_allowed"] is False
    assert result["pending_function_count"] >= 1
    assert result["required_actions"]
    assert any(
        "trip_curve_evidence_reference"
        in action["label"]
        for action in result["required_actions"]
    )


def test_engine_attaches_qualification_on_all_returns() -> None:
    source = ENGINE.read_text(encoding="utf-8-sig")

    assert (
        "build_protection_engineering_qualification"
        in source
    )
    assert (
        'incomplete_result[\n'
        '            "engineering_qualification"\n'
        "        ]"
        in source
    )
    assert (
        'final_result[\n'
        '        "engineering_qualification"\n'
        "    ]"
        in source
    )


def test_frontend_is_compact_and_backend_driven() -> None:
    cable_ui = CABLE_UI.read_text(
        encoding="utf-8-sig"
    )
    workspace = WORKSPACE.read_text(
        encoding="utf-8-sig"
    )
    export_modal = EXPORT_MODAL.read_text(
        encoding="utf-8-sig"
    )
    types = TYPES.read_text(
        encoding="utf-8-sig"
    )

    for marker in (
        "PROTECTION_ENGINEERING_FINALIZATION_V1",
        "Qualification, sélection et coordination",
        "Enveloppe de défaut et source",
        "Preuves constructeur et coordination",
        "engineering_qualification",
        "Voir les actions de clôture",
        "Voir le détail technique",
        "Validation fail-closed",
    ):
        assert marker in cable_ui, marker

    assert "buildPreflightIssues" in cable_ui
    assert "fault_current_min_ka" in cable_ui
    assert "FAULT_CURRENT_ENVELOPE_INVALID" in cable_ui
    assert "<details" in cable_ui
    assert "console.log" not in cable_ui

    assert "Qualification de l’étude" in workspace
    assert "engineering_qualification" in workspace
    assert "required_actions" in workspace

    assert "Qualification de protection" in export_modal
    assert "final_validation_allowed" in export_modal

    assert "ProtectionEngineeringQualification" in types
    assert (
        "PROTECTION_ENGINEERING_QUALIFICATION_V1"
        in types
    )


def test_release_manifest_records_finalization() -> None:
    manifest = json.loads(
        MANIFEST.read_text(
            encoding="utf-8-sig"
        )
    )

    assert (
        manifest["contracts"]["qualification"]
        == CONTRACT_VERSION
    )

    amendments = manifest.get(
        "post_release_amendments",
        [],
    )

    assert any(
        item.get("amendment_id")
        == "BLOCK4_PROTECTION_FINALIZATION_V1"
        for item in amendments
    )

    critical = manifest["critical_file_hashes"]

    for relative_path in (
        "backend/app/engineering/"
        "protection_engineering/qualification.py",
        "backend/app/engineering/"
        "protection_engineering/engine.py",
        "frontend/components/engineering/"
        "cable-sizing/protection-section.tsx",
        "frontend/components/engineering/"
        "protection/protection-engineering-workspace.tsx",
        "frontend/components/engineering/"
        "cable-sizing/export-modal.tsx",
        "frontend/types/cable-sizing-ui.ts",
    ):
        assert relative_path in critical


if __name__ == "__main__":
    test_declared_evidence_keeps_final_gate_closed()
    test_breaking_capacity_failure_is_critical()
    test_missing_manufacturer_evidence_is_fail_closed()
    test_engine_attaches_qualification_on_all_returns()
    test_frontend_is_compact_and_backend_driven()
    test_release_manifest_records_finalization()

    print(
        "BLOCK4_PROTECTION_FINALIZATION_V1_OK"
    )
