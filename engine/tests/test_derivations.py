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


def test_disputed_cells_raise_with_the_observations() -> None:
    table = load_table("iec_60364_4_43.k_values")
    assert (
        table.lookup(
            insulation="PVC 70 °C", conductor_material="copper", section_band="up_to_300mm2"
        )
        == 115
    )
    with pytest.raises(DisputedNormativeDataError, match="myelectrical_fault_ratings: 78"):
        table.lookup(
            insulation="PVC 70 °C", conductor_material="aluminium", section_band="up_to_300mm2"
        )


def test_unconfirmed_cells_raise() -> None:
    table = load_table("iec_60909_0.voltage_factor_c")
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
        lambda t: t["values"][0][1].__setitem__(0, 76.0),  # fill a flagged cell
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
