from fastapi.testclient import TestClient

from elec_api.main import create_app

client = TestClient(create_app())
CIRCUIT = {"known": "active", "value": 7500, "phases": 3, "voltage_v": 400, "length_m": 50}


def test_guided_circuit() -> None:
    body = client.post("/guided/circuit", json=CIRCUIT).json()
    assert body["needs"] is None
    result = body["result"]
    assert result["compliant"] and result["rating_a"] == 16
    assert result["section_mm2"] in [o["section_mm2"] for o in result["options"]]
    assert "pf_prudent" in [a["key"] for a in result["assumptions"]]
    assert result["sources"]


def test_guided_circuit_breaking_capacity() -> None:
    body = {**CIRCUIT, "origin": "transformer", "transformer_kva": 400, "breaker_capacity_ka": 6}
    result = client.post("/guided/circuit", json=body).json()["result"]
    assert result["breaking_capacity_ka"] == 20
    assert not result["compliant"]
    assert client.post("/guided/circuit", json=CIRCUIT).json()["result"]["short_circuit"] is None


def test_guided_circuit_asks_for_the_missing_figure() -> None:
    body = client.post("/guided/circuit", json={**CIRCUIT, "known": "useful"}).json()
    assert body["result"] is None
    assert body["needs"]["key"] == "efficiency"


def test_guided_circuit_rejects_bad_input() -> None:
    assert client.post("/guided/circuit", json={**CIRCUIT, "value": 0}).status_code == 422


def test_off_grid() -> None:
    body = {
        "appliances": [{"name": "fridge", "power_w": 100, "hours_per_day": 10, "motor": True}],
        "peak_sun_hours": 5,
        "battery": "lithium",
        "panel_w": 400,
        "sheet": {
            "voc_v": 49.5,
            "vmp_v": 41,
            "isc_a": 13.9,
            "voc_coefficient_per_k": -0.0027,
            "minimum_cell_temperature_c": 10,
            "controller_max_voltage_v": 150,
            "cable_length_m": 10,
        },
    }
    result = client.post("/guided/off-grid", json=body).json()
    assert result["system_voltage_v"] == 12
    assert result["panels"] >= 1
    assert result["layout"]["max_voltage_v"] < 150
    assert client.post("/guided/off-grid", json={**body, "appliances": []}).status_code == 422


def test_sunshine_of_a_town() -> None:
    dakar = client.get("/guided/sunshine", params={"q": "dakar"}).json()[0]
    assert dakar["country"] == "SN" and len(dakar["monthly"]) == 12
    assert dakar["peak_sun_hours"] == min(dakar["monthly"])
    assert [s["document"] for s in dakar["sources"]]
    assert client.get("/guided/sunshine", params={"q": "d"}).json() == []
    assert client.get("/guided/sunshine").status_code == 422
