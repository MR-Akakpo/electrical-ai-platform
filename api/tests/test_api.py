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
    assert iec["tables_required"] == 18
    assert iec["tables_verified"] == 0
    assert iec["tables_provisional"] == 18


def test_tables_of_a_standard() -> None:
    tables = client.get("/standards/iec/tables").json()
    k_values = next(t for t in tables if t["table_id"] == "iec_60364_4_43.k_values")
    assert k_values["state"] == "provisional"
    harmonics = next(t for t in tables if t["table_id"] == "iec_60364_5_52.harmonic_reduction")
    assert harmonics["state"] == "provisional"
    assert not [t for t in tables if t["state"] == "missing"]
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


def test_iec_cable_section_and_refusal() -> None:
    body = {
        "rated_current_a": 90,
        "method": "C",
        "conductor_material": "copper",
        "insulation": "XLPE",
        "loaded_conductors": 3,
    }
    out = client.post("/calculations/iec/cable-section", json=body).json()
    assert out["cross_section_mm2"] == 16
    assert out["capacity"]["sources"]
    small_al = {**body, "method": "A1", "conductor_material": "aluminium", "rated_current_a": 10}
    refused = client.post("/calculations/iec/cable-section", json=small_al)
    assert refused.status_code == 409  # one free source only below 16 mm² aluminium
    fuse = {**body, "device": "fuse"}
    assert (
        client.post("/calculations/iec/cable-section", json=fuse).json()["cross_section_mm2"] == 25
    )
    trefoil = {**body, "rated_current_a": 1000, "method": "F", "single_core_arrangement": "trefoil"}
    assert (
        client.post("/calculations/iec/cable-section", json=trefoil).json()["cross_section_mm2"]
        == 630
    )


def test_iec_voltage_drop_check() -> None:
    body = {
        "current_a": 16,
        "length_m": 60,
        "nominal_voltage_v": 230,
        "system": "single_phase",
        "conductor_material": "copper",
        "cross_section_mm2": 1.5,
        "power_factor": 1,
        "installation_type": "A: supplied directly from a public LV distribution system",
        "use": "lighting",
    }
    out = client.post("/calculations/iec/voltage-drop", json=body).json()
    assert out["limit"]["value"] == 3
    assert out["compliant"] is False


def test_iec_short_circuit() -> None:
    body = {
        "feeder_voltage_v": 20000,
        "feeder_sc_current_a": 10000,
        "transformer_power_va": 630000,
        "transformer_lv_voltage_v": 410,
        "transformer_ukr_percent": 4,
        "transformer_losses_w": 6500,
        "nominal_voltage_v": 400,
        "lv_tolerance_percent": 6,
        "cables": [
            {
                "resistance_ohm_per_km": 0.077,
                "reactance_ohm_per_km": 0.079,
                "length_m": 10,
                "parallel": 2,
            }
        ],
    }
    out = client.post("/calculations/iec/short-circuit", json=body).json()
    assert round(out["ik3"]["value"] / 1000, 2) == 21.24


def test_tn_max_length() -> None:
    body = {"phase_section_mm2": 2.5, "pe_section_mm2": 2.5, "curve": "C", "rated_current_a": 16}
    out = client.post("/calculations/tn-max-length", json=body).json()
    assert int(out["value"]) == 62
    assert (
        client.post(
            "/calculations/tn-max-length", json={"phase_section_mm2": 2.5, "pe_section_mm2": 2.5}
        ).status_code
        == 422
    )


def test_selectivity() -> None:
    body = {
        "upstream": {"ir_a": 250, "instantaneous_a": 2500},
        "downstream": {"ir_a": 32, "standard": "iec_60898_1", "curve": "C"},
        "max_fault_current_a": 1500,
    }
    out = client.post("/calculations/selectivity", json=body).json()
    assert (out["method"], out["total"]) == ("current", True)
    assert out["limit"]["value"] == 2000
    bad = {**body, "downstream": {"ir_a": 32, "standard": "iec_60898_1"}}
    assert client.post("/calculations/selectivity", json=bad).status_code == 422


def test_power_factor_correction_and_balance() -> None:
    out = client.post(
        "/calculations/power-factor-correction",
        json={
            "active_power_kw": 100,
            "pf_initial": 0.8,
            "pf_target": 1.0,
            "short_circuit_power_kva": 7500,
        },
    ).json()
    assert round(out["reactive_power"]["value"], 6) == 75
    assert round(out["resonance_order"]["value"], 6) == 10
    body = {
        "root": {
            "name": "main",
            "simultaneity_factor": 0.9,
            "loads": [{"name": "heaters", "rated_power_kw": 100, "power_factor": 1.0}],
            "groups": [
                {
                    "name": "board",
                    "loads": [{"name": "m", "rated_power_kw": 40, "power_factor": 0.8}],
                }
            ],
        },
        "reserve_factor": 1.2,
    }
    res = client.post("/calculations/power-balance", json=body).json()
    assert round(res["active_kw"]["value"], 6) == 126
    assert res["transformer_kva"] == 160  # 0.9 × |140 + 30j| × 1.2 = 154.7
    bad = {**body, "root": {**body["root"], "simultaneity_factor": 0}}
    assert client.post("/calculations/power-balance", json=bad).status_code == 422


def test_it_and_tt() -> None:
    base = {"phase_section_mm2": 16, "pe_section_mm2": 16, "curve": "C", "rated_current_a": 32}
    tn = client.post("/calculations/tn-max-length", json=base).json()["value"]
    it = client.post(
        "/calculations/it-max-length", json={**base, "distributed_neutral": True}
    ).json()["value"]
    assert round(it / tn, 6) == 0.5
    tt = client.post(
        "/calculations/tt-max-earth-resistance", json={"rcd_rated_residual_current_a": 0.5}
    )
    assert tt.json()["value"] == 100


def test_pv_string() -> None:
    body = {
        "modules_in_series": 20,
        "open_circuit_voltage_stc_v": 49.5,
        "voltage_temperature_coefficient_per_k": -0.0029,
        "minimum_cell_temperature_c": -10,
        "parallel_strings": 4,
        "module_short_circuit_current_a": 13.9,
        "module_max_overcurrent_protection_a": 25,
    }
    out = client.post("/calculations/pv-string", json=body).json()
    assert out["protection_required"] is True
    assert out["fuse_max_a"] == 25
    assert round(out["max_voltage"]["value"], 1) == 1090.5


CIRCUIT_BODY = {
    "name": "Atelier",
    "design_current_a": 39,
    "installation": {
        "rated_current_a": 40,
        "method": "C",
        "conductor_material": "copper",
        "insulation": "PVC",
        "loaded_conductors": 3,
    },
    "length_m": 80,
    "nominal_voltage_v": 400,
    "system": "three_phase",
    "power_factor": 0.85,
    "installation_type": "B: supplied from a private LV supply",
    "use": "other uses",
    "trip_current_a": 400,
    "pe_section_mm2": 6,
}


def test_circuit_note() -> None:
    body = CIRCUIT_BODY
    out = client.post("/calculations/circuit-note", json=body).json()
    assert out["cross_section_mm2"] == 6
    assert out["compliant"] is False  # 80 m > Lmax 60 m
    assert "NON CONFORME" in out["markdown"]


def test_network() -> None:
    body = {
        "source": {
            "feeder_voltage_v": 20000,
            "feeder_sc_max_a": 10000,
            "feeder_sc_min_a": 8000,
            "transformer_power_va": 630000,
            "transformer_lv_voltage_v": 410,
            "transformer_ukr_percent": 4,
            "transformer_losses_w": 6500,
            "lv_tolerance_percent": 6,
        },
        "links": [
            {
                "board": "TGBT",
                "cable": {
                    "resistance_ohm_per_km": 0.077,
                    "reactance_ohm_per_km": 0.079,
                    "length_m": 10,
                    "parallel": 2,
                },
                "insulation": "XLPE",
                "current_a": 800,
                "power_factor": 0.9,
            },
            {
                "board": "TD1",
                "parent": "TGBT",
                "cable": {
                    "resistance_ohm_per_km": 0.387,
                    "reactance_ohm_per_km": 0.08,
                    "length_m": 60,
                },
                "insulation": "PVC",
                "current_a": 100,
                "power_factor": 0.85,
            },
        ],
        "end_of_fault_temperature_c": 160,
    }
    out = client.post("/calculations/network", json=body).json()
    boards = {b["board"]: b for b in out}
    assert round(boards["TGBT"]["ik3_max_a"] / 1000, 2) == 21.24
    assert boards["TD1"]["path"] == ["TGBT", "TD1"]
    body["links"][1]["parent"] = "missing"
    assert client.post("/calculations/network", json=body).status_code == 422


def test_pe_section() -> None:
    out = client.post(
        "/calculations/iec/pe-section",
        json={"phase_section_mm2": 95, "let_through_energy_a2s": 1e6},
    ).json()
    assert out["simplified"]["value"] == 50
    assert out["adiabatic"]["value"] == 10


def test_cable_schedule() -> None:
    out = client.post(
        "/calculations/cable-schedule",
        json={"circuits": [CIRCUIT_BODY, {**CIRCUIT_BODY, "name": "B", "length_m": 30}]},
    ).json()
    assert [r["compliant"] for r in out["rows"]] == ["no", "yes"]
    assert out["csv"].startswith("circuit,method")


def test_earth_rod_against_tt_limit() -> None:
    body = {
        "soil_resistivity_ohm_m": 100,
        "rod_length_m": 3,
        "rod_diameter_m": 0.016,
        "rcd_rated_residual_current_a": 0.5,
    }
    out = client.post("/calculations/earth-rod", json=body).json()
    assert round(out["resistance"]["value"], 1) == 33.5
    assert out["tt_compliant"] is True  # ≤ 100 Ω


def test_load_flow_two_buses() -> None:
    body = {
        "buses": [
            {"id": 1, "type": "slack", "voltage_pu": 1.0},
            {"id": 2, "type": "pq", "load_mw": 50, "load_mvar": 20},
        ],
        "branches": [{"from_bus": 1, "to_bus": 2, "r_pu": 0.01, "x_pu": 0.1}],
    }
    out = client.post("/calculations/load-flow", json=body).json()
    v2 = next(b for b in out["buses"] if b["id"] == 2)["voltage_pu"]
    assert 0.97 < v2 < 0.99
    assert 0 < out["losses_mw"] < 1


def test_arc_flash_lee() -> None:
    body = {
        "voltage_v": 480,
        "bolted_fault_ka": 25,
        "arcing_time_s": 0.1,
        "working_distance_mm": 457,
        "enclosed": False,
        "boundary_energy_cal_cm2": 1.2,
    }
    out = client.post("/calculations/arc-flash-lee", json=body).json()
    assert round(out["incident_energy"]["value"], 2) == 2.94
    assert (
        client.post("/calculations/arc-flash-lee", json={**body, "enclosed": True}).status_code
        == 422
    )


def test_nf_dwelling_circuit() -> None:
    body = {
        "circuit_type": "sockets 16 A on 1.5 mm²",
        "section_mm2": 1.5,
        "breaker_a": 20,
        "points": 9,
    }
    out = client.post("/calculations/nf-c-15-100/dwelling-circuit", json=body).json()
    assert out["compliant"] is False
    assert len(out["failures"]) == 2
    vmc = {"circuit_type": "ventilation (VMC)", "section_mm2": 1.5, "breaker_a": 2}
    out = client.post("/calculations/nf-c-15-100/dwelling-circuit", json=vmc).json()
    assert out["compliant"] is True


def test_bs7671_max_zs() -> None:
    out = client.post("/calculations/bs-7671/max-zs", json={"curve": "B", "rated_current_a": 32})
    assert round(out.json()["value"], 2) == 1.37


def test_nec_conductor_size() -> None:
    body = {"material": "copper", "insulation_rating_c": 90, "continuous_a": 40, "ocpd_a": 50}
    out = client.post("/calculations/nec/conductor-size", json=body)
    assert out.status_code == 200
    data = out.json()
    assert data["size"] == "6"
    assert data["column_c"] == 60
    assert data["required_ampacity"]["value"] == 50
    hot = client.post("/calculations/nec/conductor-size", json={**body, "ambient_c": 63})
    assert hot.status_code == 409  # single-source cell, refused


def test_bs_voltage_drop() -> None:
    body = {"mv_per_a_m": 18, "design_current_a": 20, "length_m": 30}
    data = client.post("/calculations/bs-7671/voltage-drop", json=body).json()
    assert data["compliant"] is True
    assert data["limit"]["value"] == 5
    lighting = {**body, "use": "lighting"}
    assert (
        client.post("/calculations/bs-7671/voltage-drop", json=lighting).json()["compliant"]
        is False
    )


def test_nf_voltage_drop() -> None:
    body = {
        "current_a": 16,
        "length_m": 40,
        "nominal_voltage_v": 230,
        "system": "single_phase",
        "conductor_material": "copper",
        "cross_section_mm2": 2.5,
        "power_factor": 1,
        "use": "lighting",
    }
    out = client.post("/calculations/nf-c-15-100/voltage-drop", json=body).json()
    assert out["limit"]["value"] == 3
    assert out["compliant"] is False
    assert "52W" in out["limit"]["formula"]


def test_emergency_lighting_route() -> None:
    lum = {"height_m": 2.5, "y_m": 0, "intensity_cd": [[0, 100], [90, 100]]}
    body = {
        "regime": "en_1838",
        "luminaires": [{**lum, "x_m": 0}, {**lum, "x_m": 10}],
        "start": [0, 0],
        "end": [10, 0],
    }
    data = client.post("/calculations/emergency-lighting/route", json=body).json()
    assert data["compliant"] is True
    assert data["minimum_lx"] > 1
    nfpa = client.post(
        "/calculations/emergency-lighting/route", json={**body, "regime": "nfpa_101"}
    ).json()
    assert nfpa["compliant"] is False  # average below 1 fc


def test_fr_erp_ambiance() -> None:
    body = {
        "floor_area_m2": 200,
        "luminaire_flux_lm": 360,
        "luminaires": 2,
        "mounting_height_m": 3,
        "spacing_m": 10,
    }
    data = client.post("/calculations/emergency-lighting/fr-erp-ambiance", json=body).json()
    assert data["compliant"] is False
    assert data["required_flux"]["value"] == 1000


def test_openapi_lists_accepted_values() -> None:
    schemas = client.get("/openapi.json").json()["components"]["schemas"]
    section = schemas["IecSectionIn"]["properties"]
    assert section["method"]["enum"][0] == "A1"
    grouping = section["grouping_arrangement"]
    assert any("tray" in key for key in grouping["enum"])
    dwelling = schemas["DwellingIn"]["properties"]["circuit_type"]["enum"]
    assert "lighting" in dwelling


def test_unknown_material_is_rejected_at_the_edge() -> None:
    body = {
        "rated_current_a": 40,
        "method": "C",
        "conductor_material": "gold",
        "insulation": "PVC",
        "loaded_conductors": 3,
    }
    assert client.post("/calculations/iec/cable-section", json=body).status_code == 422


def test_arc_flash_ieee_1584() -> None:
    body = {
        "voltage_v": 4160,
        "bolted_fault_ka": 15,
        "electrodes": "VCB",
        "gap_mm": 104,
        "working_distance_mm": 914.4,
        "arc_duration_ms": 197,
        "enclosure_width_mm": 762,
        "enclosure_height_mm": 1143,
        "enclosure_depth_mm": 762,
    }
    out = client.post("/calculations/arc-flash-ieee-1584", json=body).json()
    assert abs(out["arcing_current"]["value"] - 12.979) < 0.001
    assert abs(out["incident_energy"]["value"] * 4.184 - 12.152) < 0.001
    assert out["energy_at_reduced_current"] is None
    assert "not taken from the IEEE 1584-2018 standard" in out["provenance"]
    assert (
        client.post(
            "/calculations/arc-flash-ieee-1584", json={**body, "electrodes": "HOA"}
        ).status_code
        == 409
    )
    no_box = {k: v for k, v in body.items() if not k.startswith("enclosure")}
    assert client.post("/calculations/arc-flash-ieee-1584", json=no_box).status_code == 422
