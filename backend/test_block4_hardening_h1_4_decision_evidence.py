from pathlib import Path

from app.engineering.protection_engineering.engine import (
    DECLARED_EVIDENCE_REVIEW_STATUS,
    SOURCE_ENVELOPE_DECLARED_EVIDENCE_REVIEW_STATUS,
    _coverage_summary,
    _finish_protection_result,
)
from app.engineering.protection_engineering.qualification import (
    build_protection_engineering_qualification,
)


ROOT = Path(__file__).resolve().parents[1]
ENGINE_PATH = (
    ROOT
    / "backend/app/engineering/protection_engineering/engine.py"
)
QUALIFICATION_PATH = (
    ROOT
    / "backend/app/engineering/protection_engineering/"
    "qualification.py"
)


def base_payload() -> dict:
    return {
        "fault_currents": {
            "fault_current_max_ka": 20.0,
        },
        "manufacturer_limits": {},
    }


def selection(
    *,
    i2_multiple: float | None = 1.45,
) -> dict:
    return {
        "status": "SELECTED",
        "curve": "C",
        "profile_key": "iec60898_ac",
        "i2_multiple": i2_multiple,
        "missing_data": [],
        "reasons": [],
    }


def finish(
    *,
    design_current_a: float = 50.0,
    rated: float = 63.0,
    corrected_ampacity_a: float = 70.0,
    i2_multiple: float | None = 1.45,
    breaking_check: bool | None = True,
) -> dict:
    return _finish_protection_result(
        base=base_payload(),
        selection=selection(
            i2_multiple=i2_multiple,
        ),
        protection={
            "compliant": True,
            "breaking_capacity_ka": 25.0,
            "icu_ge_ik": breaking_check,
        },
        rated=rated,
        design_current_a=design_current_a,
        corrected_ampacity_a=corrected_ampacity_a,
        icc_min=5.0,
        duration=0.1,
        current_type="AC",
        external_overload_protection=True,
        curve_analysis=None,
    )


def test_overload_status_follows_ib_in_iz_result() -> None:
    result = finish(
        design_current_a=80.0,
        rated=63.0,
        corrected_ampacity_a=70.0,
    )

    assert result["overload_check"][
        "ib_le_in_le_iz"
    ] is False
    assert result["overload_check"]["status"] == (
        "NON_COMPLIANT"
    )
    assert result["overall_status"] == "NON_COMPLIANT"


def test_missing_i2_cannot_be_reported_verified() -> None:
    result = finish(i2_multiple=None)

    assert result["overload_check"][
        "i2_le_1_45_iz"
    ] is None
    assert result["overload_check"]["status"] == (
        "MANUFACTURER_DATA_REQUIRED"
    )
    assert result["overall_status"] == (
        "MANUFACTURER_DATA_REQUIRED"
    )


def test_breaking_capacity_false_is_non_compliant() -> None:
    result = finish(breaking_check=False)

    assert result["breaking_capacity_check"][
        "compliant"
    ] is False
    assert result["breaking_capacity_check"]["status"] == (
        "NON_COMPLIANT"
    )
    assert result["overall_status"] == "NON_COMPLIANT"


def test_declared_evidence_is_pending_not_verified() -> None:
    summary = _coverage_summary(
        {
            "overload": {
                "status": "VERIFIED",
            },
            "motor_coordination": {
                "status": DECLARED_EVIDENCE_REVIEW_STATUS,
            },
            "source_behaviour": {
                "status": (
                    SOURCE_ENVELOPE_DECLARED_EVIDENCE_REVIEW_STATUS
                ),
            },
        }
    )

    assert summary["verified_functions"] == [
        "overload"
    ]
    assert set(summary["pending_functions"]) == {
        "motor_coordination",
        "source_behaviour",
    }
    assert summary["verified_count"] == 1
    assert summary["coverage_percent"] == 33.3


def qualification_for_status(raw_status: str) -> dict:
    return build_protection_engineering_qualification(
        {
            "overall_status": (
                "ENGINEERING_REVIEW_REQUIRED"
            ),
            "decision": {
                "status": (
                    "ENGINEERING_REVIEW_REQUIRED"
                ),
                "is_final": False,
                "is_compliant": None,
            },
            "overload_check": {
                "status": "VERIFIED",
                "ib_le_in_le_iz": True,
                "i2_le_1_45_iz": True,
            },
            "breaking_capacity_check": {
                "status": "VERIFIED",
                "compliant": True,
            },
            "functional_assessments": {
                "motor_coordination": {
                    "status": raw_status,
                    "missing_data": [],
                    "failed_checks": [],
                },
            },
            "missing_data": [],
            "selected_device": {},
            "traceability": {},
            "fault_currents": {},
        }
    )


def test_new_declared_status_blocks_final_validation() -> None:
    qualification = qualification_for_status(
        DECLARED_EVIDENCE_REVIEW_STATUS
    )
    category = next(
        item
        for item in qualification["categories"]
        if item["code"] == "motor_coordination"
    )

    assert category["status"] == (
        "ENGINEERING_REVIEW_REQUIRED"
    )
    assert category["verified"] is False
    assert category[
        "blocking_for_final_validation"
    ] is True
    assert qualification[
        "final_validation_allowed"
    ] is False


def test_legacy_declared_verified_label_is_defensively_blocked() -> None:
    legacy = (
        "VERIFIED_FROM_"
        "DECLARED_MANUFACTURER_EVIDENCE"
    )
    qualification = qualification_for_status(legacy)
    category = next(
        item
        for item in qualification["categories"]
        if item["code"] == "motor_coordination"
    )

    assert category["status"] == (
        "ENGINEERING_REVIEW_REQUIRED"
    )
    assert category["verified"] is False


def test_production_source_has_no_misleading_declared_verified_status() -> None:
    engine = ENGINE_PATH.read_text(
        encoding="utf-8-sig"
    )
    qualification = QUALIFICATION_PATH.read_text(
        encoding="utf-8-sig"
    )

    assert "VERIFIED_FROM_DECLARED_" not in engine
    assert (
        "SOURCE_ENVELOPE_VERIFIED_FROM_DECLARED_"
        not in engine
    )
    assert (
        "VERIFIED_FROM_DECLARED_MANUFACTURER_EVIDENCE"
        not in qualification
    )


if __name__ == "__main__":
    test_overload_status_follows_ib_in_iz_result()
    test_missing_i2_cannot_be_reported_verified()
    test_breaking_capacity_false_is_non_compliant()
    test_declared_evidence_is_pending_not_verified()
    test_new_declared_status_blocks_final_validation()
    test_legacy_declared_verified_label_is_defensively_blocked()
    test_production_source_has_no_misleading_declared_verified_status()

    print(
        "BLOCK4_HARDENING_H1_4_DECISION_EVIDENCE_OK"
    )
