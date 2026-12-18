from pathlib import Path

from app.engineering.protection_engineering.engine import (
    build_protection_engineering_result,
)


ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"
PAGE = FRONTEND / "app/engineering/protection/page.tsx"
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


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def direct_result(**overrides):
    payload = {
        "current_type": "AC",
        "load_type": "general_distribution",
        "selected_protection": {
            "protection_type": "MCCB",
            "rated_current_a": 160,
            "breaking_capacity_ka": 36,
            "icu_ge_ik": True,
            "compliant": True,
        },
        "design_current_a": 125,
        "corrected_ampacity_a": 190,
        "fault_current_max_ka": 15,
        "fault_current_min_ka": 2.5,
        "design_fault_duration_s": 0.2,
        "inrush_current_multiplier": 3,
        "inrush_duration_ms": 20,
        "motor_starting_method": None,
        "external_overload_protection": None,
        "voltage_v": 400,
        "system_type": "three_phase",
        "frequency_hz": 50,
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
        "fault_current_max_source": "manual",
        "fault_current_min_source": "USER_INPUT",
    }
    payload.update(overrides)
    return build_protection_engineering_result(**payload)


def test_frontend_workspace_contract():
    page = read(PAGE)
    workspace = read(WORKSPACE)
    service = read(SERVICE)

    assert "ProtectionEngineeringWorkspace" in page
    assert "Module en cours d’industrialisation" not in page

    required_markers = [
        "runProtectionEngineeringAnalysis",
        "Analyser la protection",
        "Icc maximal",
        "Icc minimal",
        "Pouvoir de coupure",
        "Ampacité corrigée Iz",
        "Calibre de protection In",
        "Données constructeur",
        "Traçabilité",
        "functional_assessments",
        "coverage_summary",
        "decision_policy",
    ]

    for marker in required_markers:
        assert marker in workspace, marker

    types = read(TYPES)

    assert "runPremiumCableSizing" not in workspace
    assert "PremiumCableSizingRequest" not in workspace
    assert "console.log" not in workspace
    assert ": any" not in workspace
    assert "<img" not in workspace
    assert "/engineering/protection/analysis" in service
    assert (
        "/engineering/cable-sizing/protection/analysis"
        not in service
    )
    assert "BLOCK4_PROTECTION_ENDPOINT_V1" in types


def test_distribution_is_not_falsely_final_without_product_data():
    result = direct_result()

    assert result["decision"]["status"] in {
        "MANUFACTURER_DATA_REQUIRED",
        "ENGINEERING_REVIEW_REQUIRED",
        "NOT_VERIFIED",
    }
    assert result["decision"]["is_final"] is False
    assert result["traceability"]["contract_version"] == (
        "BLOCK4_PROTECTION_CONTRACT_V1"
    )


def test_breaking_capacity_failure_is_non_compliant():
    result = direct_result(
        selected_protection={
            "protection_type": "MCCB",
            "rated_current_a": 160,
            "breaking_capacity_ka": 10,
            "icu_ge_ik": False,
            "compliant": False,
        }
    )

    assert result["decision"]["status"] == "NON_COMPLIANT"
    assert result["decision"]["is_final"] is True
    assert result["decision"]["is_compliant"] is False


def test_motor_requires_coordination_evidence():
    result = direct_result(
        load_type="motor",
        motor_starting_method=None,
        external_overload_protection=None,
    )

    assessment = result["functional_assessments"]["motor_coordination"]

    assert assessment["status"] == (
        "MANUFACTURER_COORDINATION_TABLE_REQUIRED"
    )
    assert (
        assessment[
            "coordination_type_1_or_2_not_claimed"
        ]
        is True
    )
    assert "motor_starting_method" in assessment["missing_data"]
    assert result["decision"]["status"] == (
        "MANUFACTURER_DATA_REQUIRED"
    )
    assert result["decision"]["is_final"] is False
    assert result["decision"]["is_compliant"] is None


def test_dc_requires_application_specific_evidence():
    result = direct_result(
        current_type="DC",
        system_type="dc",
        voltage_v=220,
        load_type="battery",
        dc_time_constant_ms=None,
        dc_poles_in_series=None,
        dc_grounding="not_specified",
        neutral_present=False,
    )

    dc = result["functional_assessments"]["dc_application"]

    assert dc["status"] != "DC_APPLICATION_DATA_AVAILABLE"
    assert result["decision"]["status"] != "VERIFIED"


if __name__ == "__main__":
    test_frontend_workspace_contract()
    test_distribution_is_not_falsely_final_without_product_data()
    test_breaking_capacity_failure_is_non_compliant()
    test_motor_requires_coordination_evidence()
    test_dc_requires_application_specific_evidence()
    print("BLOCK4_PHASE2_PROTECTION_WORKSPACE_OK")
