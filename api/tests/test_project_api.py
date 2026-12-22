from fastapi.testclient import TestClient

from elec_api.main import create_app

client = TestClient(create_app())

SUPPLY = {
    "feeder_voltage_v": 20_000,
    "feeder_sc_max_a": 14_434,
    "feeder_sc_min_a": 11_547,
    "transformer_power_va": 630_000,
    "transformer_lv_voltage_v": 410,
    "transformer_ukr_percent": 4,
    "transformer_losses_w": 6_500,
}
BODY = {
    "supply": SUPPLY,
    "boards": [
        {"name": "TGBT", "length_m": 10, "laying": {"method": "E", "insulation": "XLPE"}},
        {"name": "TD1", "parent": "TGBT", "length_m": 40, "laying": {"method": "C"}},
    ],
    "loads": [
        {
            "name": "Lighting",
            "board": "TD1",
            "power_w": 2_000,
            "power_factor": 0.9,
            "phases": 1,
            "length_m": 30,
            "laying": {"method": "B1"},
            "use": "lighting",
        },
        {
            "name": "Pump",
            "board": "TGBT",
            "power_w": 30_000,
            "power_factor": 0.85,
            "phases": 3,
            "length_m": 250,
            "laying": {"method": "C"},
        },
    ],
}


def test_project_design_returns_the_sized_diagram() -> None:
    response = client.post("/projects/design", json=BODY)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["compliant"] is True
    names = [e["name"] for e in data["elements"]]
    assert names == ["TGBT", "TD1", "Lighting", "Pump"]
    pump = data["elements"][3]
    assert pump["device"]["rating_a"] == 63
    assert pump["corrections"][0]["key"].startswith("section_raised_")
    assert pump["max_length_m"] >= 250
    assert pump["short_circuit_max_length_m"] >= 250
    assert pump["selectivity"]["upstream"] == "TGBT"
    tgbt = data["elements"][0]
    assert tgbt["ik3_max_a"] > data["elements"][1]["ik3_max_a"] > 0
    assert 0 < data["summary"]["power_factor"] <= 1
    assert data["summary"]["transformer_loading_percent"] < 100
    assert any("IEC 60228" in s["document"] or "60228" in s["locator"] for s in data["sources"])


def test_project_structure_error_is_422() -> None:
    body = {**BODY, "loads": [{**BODY["loads"][0], "board": "missing"}]}  # type: ignore[dict-item]
    assert client.post("/projects/design", json=body).status_code == 422


def test_project_schema_documents_table_keys() -> None:
    schema = client.get("/openapi.json").json()["components"]["schemas"]
    assert "lighting" in schema["ProjectLoadIn"]["properties"]["use"]["enum"]


def test_motor_starting_drop_is_returned() -> None:
    motor = {
        **BODY["loads"][1],  # type: ignore[index]
        "starting_current_ratio": 6,
        "starting_power_factor": 0.35,
        "starting_drop_limit_percent": 15,
    }
    body = {**BODY, "loads": [BODY["loads"][0], motor]}  # type: ignore[index]
    data = client.post("/projects/design", json=body).json()
    pump = data["elements"][-1]
    assert pump["starting_drop_percent"] > pump["drop_from_origin_percent"]
    assert any(c["key"] == "starting_drop" for c in pump["checks"])


def test_cables_in_parallel_are_returned_and_can_be_imposed() -> None:
    ladder = {
        "method": "E",
        "insulation": "XLPE",
        "grouping_arrangement": "5. single layer on ladder support or cleats (methods E, F)",
    }
    big = {
        "name": "Compressor",
        "board": "TGBT",
        "power_w": 400_000,
        "power_factor": 0.85,
        "phases": 3,
        "length_m": 60,
        "laying": ladder,
    }
    tgbt = {**BODY["boards"][0], "laying": ladder}  # type: ignore[index, dict-item]
    body = {**BODY, "boards": [tgbt, BODY["boards"][1]], "loads": [*BODY["loads"], big]}  # type: ignore[index, misc]
    data = client.post("/projects/design", json=body).json()
    element = data["elements"][-1]
    assert element["parallel"] == 2 and element["section_mm2"] <= 240
    big["parallel_cables"] = 3
    big["section_mm2"] = 185
    data = client.post("/projects/design", json=body).json()
    assert (data["elements"][-1]["parallel"], data["elements"][-1]["section_mm2"]) == (3, 185)
    big["parallel_cables"] = 9
    assert client.post("/projects/design", json=body).status_code == 422


def test_phases_are_returned_and_can_be_imposed() -> None:
    data = client.post("/projects/design", json=BODY).json()
    lighting = data["elements"][2]
    assert lighting["phase"] == "L1" and lighting["phase_assigned"] is True
    assert len(data["elements"][1]["phase_currents_a"]) == 3
    body = {**BODY, "loads": [{**BODY["loads"][0], "phase": "L3"}, BODY["loads"][1]]}  # type: ignore[index, dict-item]
    data = client.post("/projects/design", json=body).json()
    assert data["elements"][2]["phase"] == "L3" and data["elements"][2]["phase_assigned"] is False
    body = {**BODY, "loads": [{**BODY["loads"][0], "phase": "L4"}, BODY["loads"][1]]}  # type: ignore[index, dict-item]
    assert client.post("/projects/design", json=body).status_code == 422


def test_project_arc_flash_per_board() -> None:
    arc = {
        "electrodes": "VCB",
        "gap_mm": 32,
        "working_distance_mm": 609.6,
        "arc_duration_ms": 60,
        "reduced_arc_duration_ms": 250,
        "enclosure_width_mm": 508,
        "enclosure_height_mm": 508,
        "enclosure_depth_mm": 508,
    }
    boards = [BODY["boards"][0], {**BODY["boards"][1], "arc_flash": arc}]  # type: ignore[index, dict-item]
    data = client.post("/projects/design", json={**BODY, "boards": boards}).json()
    td1 = data["elements"][1]
    assert td1["arc_flash"]["incident_energy_cal_cm2"] > 0
    assert td1["arc_flash"]["flash_boundary_mm"] > 0
    assert "not taken from the IEEE 1584-2018 standard" in td1["arc_flash"]["provenance"]
    assert data["elements"][0]["arc_flash"] is None
    assert any("1584" in s["document"] for s in data["sources"])
    assert td1["arc_flash"]["durations_derived"] is False
    derived = {k: v for k, v in arc.items() if "duration" not in k}
    boards = [BODY["boards"][0], {**BODY["boards"][1], "arc_flash": derived}]  # type: ignore[index, dict-item]
    data = client.post("/projects/design", json={**BODY, "boards": boards}).json()
    assert data["elements"][1]["arc_flash"]["durations_derived"] is True
    assert data["elements"][1]["arc_flash"]["arc_duration_ms"] == 100


def test_project_backup_generator() -> None:
    gen = {"board": "TGBT", "rated_power_va": 100_000, "sustained_sc_current_a": 433}
    data = client.post("/projects/design", json={**BODY, "generator": gen}).json()
    tgbt = data["elements"][0]
    assert any(c["key"] == "generator_loading" for c in tgbt["checks"])
    assert tgbt["backup_ik3_min_a"] > 0
    pump = data["elements"][3]
    assert any(c["key"] == "backup_fault_trip" for c in pump["checks"])
    bad = client.post("/projects/design", json={**BODY, "generator": {**gen, "board": "X"}})
    assert bad.status_code == 422


def test_project_nf_c_15_100_dwelling_circuit() -> None:
    plugs = {
        "name": "Plugs",
        "board": "TD1",
        "power_w": 1_500,
        "power_factor": 1,
        "phases": 1,
        "length_m": 20,
        "laying": {"method": "B1"},
        "dwelling_circuit": "sockets 16 A on 2.5 mm²",
        "points": 13,
    }
    body = {**BODY, "loads": [*BODY["loads"], plugs], "standard": "nf_c_15_100"}  # type: ignore[list-item]
    data = client.post("/projects/design", json=body).json()
    element = next(e for e in data["elements"] if e["name"] == "Plugs")
    assert element["section_mm2"] == 2.5
    points = next(c for c in element["checks"] if c["key"] == "dwelling_points")
    assert not points["compliant"]
    iec = client.post("/projects/design", json={**body, "standard": "iec"})
    assert iec.status_code == 422


def test_project_transformers_in_parallel() -> None:
    body = {**BODY, "transformers": 2, "transformers_min_in_service": 1}
    data = client.post("/projects/design", json=body).json()
    assert data["summary"]["transformers"] == 2
    assert data["summary"]["transformers_in_service"] == 1
    bad = client.post("/projects/design", json={**body, "transformers_min_in_service": 3})
    assert bad.status_code == 422


def test_project_ups_on_battery() -> None:
    ups = {"board": "TD1", "rated_power_va": 40_000, "sc_current_a": 144, "sc_duration_ms": 100}
    data = client.post("/projects/design", json={**BODY, "ups": ups}).json()
    td1 = next(e for e in data["elements"] if e["name"] == "TD1")
    assert any(c["key"] == "ups_loading" for c in td1["checks"])
    lighting = next(e for e in data["elements"] if e["name"] == "Lighting")
    assert lighting["ups_ik_min_a"] > 0
    assert any(c["key"] == "ups_fault_trip" for c in lighting["checks"])


def test_a_refused_circuit_says_why_in_three_languages() -> None:
    pump = {**BODY["loads"][1], "section_mm2": 1.5}  # type: ignore[index]
    data = client.post("/projects/design", json={**BODY, "loads": [BODY["loads"][0], pump]}).json()  # type: ignore[index]
    refused = data["elements"][3]
    assert "below" in refused["refused"]
    assert "inférieure" in refused["refused_translations"]["fr"]
    assert "inferior" in refused["refused_translations"]["es"]
    assert data["elements"][0]["refused_translations"] == {}


def test_project_catalogue_reference() -> None:
    catalogue = [
        {
            "manufacturer": "Maker",
            "reference": f"C{r}-{k}",
            "kind": "mcb",
            "rating_a": r,
            "breaking_capacity_ka": k,
            "curve": "C",
        }
        for r in (6, 10, 13, 16, 20, 25, 32, 40, 50, 63, 80, 100, 125)
        for k in (10, 25)
    ]
    data = client.post("/projects/design", json={**BODY, "catalogue": catalogue}).json()
    lighting = next(e for e in data["elements"] if e["name"] == "Lighting")
    assert lighting["reference"]["reference"].endswith("-10")
    assert any(c["key"] == "breaking_capacity" for c in lighting["checks"])


def test_motor_contribution_to_the_fault_level_is_returned() -> None:
    motor = {**BODY["loads"][1], "starting_current_ratio": 7}  # type: ignore[index]
    body = {**BODY, "loads": [BODY["loads"][0], motor]}  # type: ignore[index]
    data = client.post("/projects/design", json=body).json()
    plain = client.post("/projects/design", json=BODY).json()
    tgbt, before = data["elements"][0], plain["elements"][0]
    assert tgbt["ik3_motors_a"] > 0
    assert tgbt["ik3_max_a"] > before["ik3_max_a"]
    assert before["ik3_motors_a"] is None
