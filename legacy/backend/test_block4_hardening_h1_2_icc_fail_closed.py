from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.engineering.cable_sizing_premium import cable_sizing_premium_engine as premium_engine
from app.main import app
from app.schemas.premium_cable_sizing_schema import PremiumCableSizingRequest

ROOT = Path(__file__).resolve().parents[1]
ENDPOINT = "/engineering/cable-sizing/analysis"
client = TestClient(app)


def base_payload() -> dict:
    return {
        "input_mode": "current_a",
        "current_a": 63,
        "voltage_v": 400,
        "frequency_hz": 50,
        "power_factor": 0.9,
        "system_type": "three_phase",
        "current_type": "AC",
        "conductor_material": "copper",
        "insulation_type": "xlpe",
        "installation_method": "perforated_tray",
        "ambient_temperature_c": 30,
        "grouped_circuits": 1,
        "cable_length_m": 30,
        "max_voltage_drop_percent": 5,
        "icc_source_mode": "manual",
        "source_type": "transformer",
        "fault_current_ka": 36,
        "fault_current_min_ka": 2,
        "fault_duration_s": 0.2,
        "earthing_system": "TN-S",
        "load_type": "general_distribution",
        "environment": "industrial",
        "criticality": "standard",
        "duty_mode": "continuous",
        "redundancy": "none",
        "arc_flash_risk": "not_specified",
        "thdi_percent": 5,
        "neutral_present": True,
        "neutral_oversizing_percent": 0,
        "dc_grounding": "not_specified",
        "future_margin_percent": 20,
        "parallel_cables": 1,
    }


def auto_payload() -> dict:
    payload = base_payload()
    payload.update({
        "icc_source_mode": "auto",
        "fault_current_ka": 1,
        "fault_current_min_ka": 0.5,
        "transformer_kva": 630,
        "transformer_uk_percent": 4,
        "transformer_voltage_v": 400,
        "transformer_copper_losses_w": 0,
        "upstream_network_scc_mva": 500,
        "upstream_cable_length_m": 0,
        "upstream_cable_section_mm2": 240,
        "upstream_cable_material": "copper",
        "upstream_parallel_count": 1,
    })
    return payload


def test_manual_icc_mode_is_unchanged() -> None:
    response = client.post(ENDPOINT, json=base_payload())
    assert response.status_code == 200, response.text
    body = response.json()
    calculation = body["icc_amont_calculation"]
    assert calculation["mode"] == "manual"
    assert calculation["status"] == "USER_INPUT"
    assert calculation["fallback_used"] is False
    assert body["effective_icc_amont_ka"] == pytest.approx(36)


def test_auto_mode_requires_transformer_data_at_schema_boundary() -> None:
    payload = base_payload()
    payload["icc_source_mode"] = "auto"
    response = client.post(ENDPOINT, json=payload)
    assert response.status_code == 422
    assert "transformer_kva" in response.text
    assert "transformer_uk_percent" in response.text
    assert "Manual fallback is forbidden" in response.text


def test_auto_mode_calculates_and_ignores_manual_placeholder() -> None:
    response = client.post(ENDPOINT, json=auto_payload())
    assert response.status_code == 200, response.text
    body = response.json()
    calculation = body["icc_amont_calculation"]
    assert calculation["mode"] == "automatic_schneider_a48"
    assert calculation["status"] == "CALCULATED"
    assert calculation["fallback_used"] is False
    assert body["icc_amont_input_ka"] == pytest.approx(1)
    assert body["effective_icc_amont_ka"] != pytest.approx(1)
    assert body["effective_icc_amont_ka"] > 0


def test_direct_engine_call_cannot_fallback_when_auto_data_is_missing() -> None:
    payload = base_payload()
    payload["icc_source_mode"] = "auto"
    with pytest.raises(ValueError, match="Manual fallback is forbidden"):
        premium_engine.run_premium_cable_sizing(**payload)


def test_internal_auto_calculation_error_returns_422_without_fallback(monkeypatch) -> None:
    def fail_calculation(*args, **kwargs):
        raise RuntimeError("forced automatic Icc failure")

    monkeypatch.setattr(premium_engine, "calculate_icc_from_components", fail_calculation)
    response = client.post(ENDPOINT, json=auto_payload())
    assert response.status_code == 422
    body = response.json()
    assert body["detail"]["code"] == "PREMIUM_CABLE_ENGINEERING_INPUT_ERROR"
    assert "Automatic Icc calculation failed" in body["detail"]["message"]
    assert "Manual fallback is forbidden" in body["detail"]["message"]


def test_auto_minimum_icc_is_checked_against_calculated_maximum() -> None:
    payload = auto_payload()
    payload["fault_current_min_ka"] = 200
    response = client.post(ENDPOINT, json=payload)
    assert response.status_code == 422
    assert "automatically calculated maximum Icc" in response.text


def test_schema_rejects_auto_mode_for_dc() -> None:
    payload = auto_payload()
    payload.update({"current_type": "DC", "system_type": "dc"})
    with pytest.raises(ValueError, match="not available for DC"):
        PremiumCableSizingRequest(**payload)


def test_forbidden_manual_fallback_markers_are_absent() -> None:
    engine_path = ROOT / "backend/app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py"
    text = engine_path.read_text(encoding="utf-8-sig")
    forbidden = {
        "automatic_schneider_a48_error_fallback_manual",
        "automatic_data_incomplete_fallback_manual",
        "Fallback to user input fault_current_ka",
    }
    assert not [marker for marker in forbidden if marker in text]


if __name__ == "__main__":
    test_manual_icc_mode_is_unchanged()
    test_auto_mode_requires_transformer_data_at_schema_boundary()
    test_auto_mode_calculates_and_ignores_manual_placeholder()
    test_direct_engine_call_cannot_fallback_when_auto_data_is_missing()
    test_auto_minimum_icc_is_checked_against_calculated_maximum()
    test_schema_rejects_auto_mode_for_dc()
    test_forbidden_manual_fallback_markers_are_absent()
    print("BLOCK4_HARDENING_H1_2_ICC_FAIL_CLOSED_OK")
