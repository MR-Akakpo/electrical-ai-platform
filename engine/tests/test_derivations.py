import copy
import json
from typing import Any

import pytest

from elec_engine.core import DisputedNormativeDataError, UnverifiedDataError
from elec_engine.data import load_table
from elec_engine.data.tables import BUNDLED_DATA_DIR, Provenance, parse_table
from elec_engine.derivations import build
from elec_engine.derivations.physics import adiabatic_k, round_half_up, temperature_correction


def test_committed_tables_and_report_are_up_to_date() -> None:
    assert build.main(["--check"]) == 0


def test_temperature_correction_physics() -> None:
    assert temperature_correction(70, 40, 30) == pytest.approx((30 / 40) ** 0.5)
    assert round_half_up(temperature_correction(70, 35, 30), 2) == 0.94  # 0.9354


def test_round_half_up_is_not_bankers_rounding() -> None:
    assert round_half_up(0.125, 2) == 0.13
    assert round_half_up(94.5, 0) == 95


def test_adiabatic_k_copper_pvc() -> None:
    assert adiabatic_k(3.45e-3, 234.5, 17.241e-6, 70, 160) == pytest.approx(114.84, abs=0.01)


def test_provisional_values_are_usable_and_marked() -> None:
    table = load_table("iec_60364_5_52.ambient_air_correction")
    assert table.provenance is Provenance.COMPUTED_CROSS_CHECKED
    assert table.is_provisional
    assert table.lookup(ambient_temperature=40, insulation="XLPE/EPR") == 0.91
    assert "pending comparison" in table.content.source.note


def test_rulings_settle_flagged_cells_and_stay_recorded() -> None:
    table = load_table("iec_60364_4_43.k_values")
    assert table.derivation is not None
    at = {
        "insulation": "XLPE/EPR 90 °C",
        "conductor_material": "aluminium",
        "section_band": "up_to_300mm2",
    }
    assert table.lookup(**at) == 94
    [ruling] = [r for r in table.derivation.rulings if dict(r.at) == at]
    assert ruling.decided_by.startswith("MOUHAMED")
    assert ruling.value == 94


def test_flagged_cells_raise() -> None:
    raw = copy.deepcopy(_raw("iec_60909_0.voltage_factor_c"))
    raw["derivation"]["rulings"] = []
    raw["values"][3] = [None, None]
    raw["derivation"]["flags"] = [
        {
            "at": {"nominal_voltage_range": "HV above 35 kV up to 230 kV", "case": case},
            "reason": "unconfirmed",
            "detail": "only 1 source",
        }
        for case in ("cmax", "cmin")
    ]
    table = parse_table(raw, "test")
    assert table.lookup(nominal_voltage_range="LV 100 V-1 kV, tolerance +6 %", case="cmax") == 1.05
    with pytest.raises(DisputedNormativeDataError, match="unconfirmed"):
        table.lookup(nominal_voltage_range="HV above 35 kV up to 230 kV", case="cmax")


def _raw(table_id: str) -> dict[str, Any]:
    text = (BUNDLED_DATA_DIR / f"{table_id}.json").read_text(encoding="utf-8")
    data: dict[str, Any] = json.loads(text)
    return data


@pytest.mark.parametrize(
    "change",
    [
        lambda t: t["derivation"].update(status="approved"),
        lambda t: t["derivation"].update(cross_checks=t["derivation"]["cross_checks"][:1]),
        lambda t: t["derivation"].update(kind="guessed"),
        lambda t: t["values"][0][1].__setitem__(0, 78.0),  # contradict a ruling
        lambda t: t.update(
            verification={"entered_by": "A", "checked_by": "B", "checked_on": "2026-12-18"}
        ),
    ],
)
def test_loader_refuses_tampered_derived_tables(change: Any) -> None:
    table = copy.deepcopy(_raw("iec_60364_4_43.k_values"))
    change(table)
    with pytest.raises(UnverifiedDataError):
        parse_table(table, "tampered")


def test_ampacity_tables_keep_agreeing_cells_and_flag_single_source_ones() -> None:
    xlpe = load_table("iec_60364_5_52.ampacity_xlpe_3_loaded")
    assert (
        xlpe.lookup(installation_method="D2", conductor_material="copper", cross_section=95) == 226
    )
    assert (
        xlpe.lookup(installation_method="C", conductor_material="aluminium", cross_section=240)
        == 382
    )
    # A1/A2 for XLPE: Prysmian and ABB (handbook Table 8) agree.
    assert (
        xlpe.lookup(installation_method="A1", conductor_material="copper", cross_section=16) == 73
    )
    assert (
        xlpe.lookup(installation_method="A2", conductor_material="aluminium", cross_section=240)
        == 273
    )
    # Small aluminium sections in A1/A2 XLPE: ABB alone gives them.
    with pytest.raises(DisputedNormativeDataError, match="unconfirmed|disputed"):
        xlpe.lookup(installation_method="A1", conductor_material="aluminium", cross_section=10)
    pvc = load_table("iec_60364_5_52.ampacity_pvc_3_loaded")
    assert (
        pvc.lookup(installation_method="A1", conductor_material="copper", cross_section=1.5) == 13.5
    )
    # Eupen and Schneider agree; Prysmian lists no 16 mm² aluminium cable, so it does
    # not cover that row (no ruling needed).
    assert (
        pvc.lookup(installation_method="B1", conductor_material="aluminium", cross_section=16) == 53
    )
    # A1 aluminium 16 mm²: Schneider and ABB agree (Prysmian lists no 16 mm² aluminium).
    assert (
        pvc.lookup(installation_method="A1", conductor_material="aluminium", cross_section=16) == 43
    )


def test_cells_confirmed_by_a_second_source_on_2026_12_22() -> None:
    def rating(table: str, method: str, section: float) -> float:
        return load_table(f"iec_60364_5_52.ampacity_{table}").lookup(
            installation_method=method, conductor_material="aluminium", cross_section=section
        )

    assert rating("xlpe_3_loaded", "D1", 16) == 59  # Eupen, Siemens
    assert rating("xlpe_2_loaded", "B2", 16) == 72  # Eupen, ABB
    assert rating("pvc_3_loaded", "A2", 10) == 31  # ABB, Schneider
    ducts = load_table("iec_60364_5_52.grouping_buried_ducts")
    assert (
        ducts.lookup(number_of_circuits=10, spacing="multi-core cables, one per duct: 0.25 m")
        == 0.72
    )
    # Eupen 0.83, Siemens 0.84: kept refused, not averaged.
    with pytest.raises(DisputedNormativeDataError, match="disputed"):
        ducts.lookup(number_of_circuits=14, spacing="single-core cables, non-magnetic ducts: 1.0 m")


def test_grouping_and_soil_factors() -> None:
    direct = load_table("iec_60364_5_52.grouping_buried_direct")
    assert direct.lookup(number_of_circuits=3, spacing="0.25 m") == 0.80
    soil = load_table("iec_60364_5_52.soil_resistivity_correction")
    assert soil.lookup(laying="Cables direct in the ground", soil_thermal_resistivity=1.0) == 1.50
    air = load_table("iec_60364_5_52.grouping_in_air")
    ladder = "5. single layer on ladder support or cleats (methods E, F)"
    assert air.lookup(arrangement=ladder, number_of_circuits=4) == 0.80
    # The sources' own note: no further reduction beyond nine circuits (no ruling needed).
    assert air.lookup(arrangement=ladder, number_of_circuits=12) == 0.78
    assert direct.lookup(number_of_circuits=16, spacing="0.5 m") == 0.68


def test_note_and_coverage_cells_need_no_ruling() -> None:
    air = load_table("iec_60364_5_52.grouping_in_air")
    assert air.derivation is not None
    assert not air.derivation.rulings


def test_delegated_rulings_await_validation() -> None:
    record = {
        "at": {"x": 1},
        "value": 1,
        "decided_by": "someone, on delegation",
        "decided_on": "d",
        "rule": "r",
        "reason": "r",
    }
    assert build.validation_text(record) == "human validation pending"
    build._check_validation(
        {**record, "validation": {"by": "A", "qualification": "Eng.", "on": "d"}}
    )
    with pytest.raises(ValueError, match="validation lacks"):
        build._check_validation({**record, "validation": {"by": "A"}})
    validated = {**record, "validation": {"by": "A", "qualification": "Eng.", "on": "d"}}
    assert build.validation_text(validated).startswith("validated by A")
