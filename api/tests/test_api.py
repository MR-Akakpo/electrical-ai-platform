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


def test_coverage_is_reported() -> None:
    iec = client.get("/standards/iec").json()
    assert iec["data_status"] == "partial"
    assert iec["tables_required"] == 15
    assert iec["tables_verified"] == 0
    assert iec["tables_provisional"] == 12


def test_tables_of_a_standard() -> None:
    tables = client.get("/standards/iec/tables").json()
    k_values = next(t for t in tables if t["table_id"] == "iec_60364_4_43.k_values")
    assert k_values["state"] == "provisional"
    grouping = next(t for t in tables if t["table_id"] == "iec_60364_5_52.harmonic_reduction")
    assert grouping["state"] == "missing"
    assert k_values["locator"] == "Clause 434.5.2, Table 43A"
    assert k_values["locator_confirmed"] is False


def test_voltage_drop_is_traced_and_validated() -> None:
    body = {
        "current_a": 20,
        "length_m": 20,
        "nominal_voltage_v": 230,
        "system": "single_phase",
        "resistance_ohm_per_km": 9.48,
        "reactance_ohm_per_km": 0.08,
        "power_factor": 1,
    }
    out = client.post("/calculations/voltage-drop", json=body).json()
    assert round(out["volts"]["value"], 2) == 7.58
    assert out["percent"]["unit"] == "%"
    missing_pf = {**body, "power_factor": None}
    assert client.post("/calculations/voltage-drop", json=missing_pf).status_code == 422
