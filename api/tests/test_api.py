from fastapi.testclient import TestClient

from elec_api.main import create_app

client = TestClient(create_app())


def test_health() -> None:
    assert client.get("/health").json()["status"] == "ok"


def test_lists_the_four_standard_modules() -> None:
    ids = [s["id"] for s in client.get("/standards").json()]
    assert ids == ["bs_7671", "iec", "nec", "nf_c_15_100"]


def test_unknown_standard_is_422() -> None:
    response = client.get("/standards/unknown")
    assert response.status_code == 422
    assert response.json()["error"] == "InvalidInputError"


def test_design_current_is_traced() -> None:
    response = client.post(
        "/calculations/design-current",
        json={
            "active_power_w": 2300,
            "voltage_v": 230,
            "system": "single_phase",
            "power_factor": 1,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["value"] == 10.0
    assert body["formula"] == "I = P / (U · cos φ)"
    assert body["inputs"]["U"] == "230.0 V"


def test_engine_validation_errors_are_422() -> None:
    response = client.post(
        "/calculations/design-current",
        json={"active_power_w": 2300, "voltage_v": 230, "system": "single_phase"},
    )
    assert response.status_code == 422
