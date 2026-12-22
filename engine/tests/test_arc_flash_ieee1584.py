"""IEEE 1584-2018 model, checked against free reference results.

tests/data/ieee1584_reference_sample.csv: 1 000 of the 144 000 reference
results of the IEEE 1584-2018 calculation spreadsheet (every 144th row), as
published in jgrimard/arc-flash-calculator (MIT licence, Copyright 2023 Jason
Grimard). Columns: kV, kA, mm, ms; energies in J/cm².
"""

import csv
from pathlib import Path

import pytest

from elec_engine.calculations.arc_flash_ieee1584 import (
    J_PER_CAL,
    PROVENANCE,
    Electrodes,
    Enclosure,
    ieee1584_arc_flash,
)
from elec_engine.core.errors import DisputedNormativeDataError, InvalidInputError

SAMPLE = Path(__file__).parent / "data" / "ieee1584_reference_sample.csv"


def _rows() -> list[dict[str, str]]:
    with SAMPLE.open(newline="") as f:
        return [r for r in csv.DictReader(f) if r["EC"] != "HOA"]


@pytest.mark.parametrize("row", _rows(), ids=lambda r: f"{r['EC']}-{r['V_oc']}-{r['I_bf']}")
def test_reference_results(row: dict[str, str]) -> None:
    v = {k: float(x) for k, x in row.items() if k != "EC"}
    study = ieee1584_arc_flash(
        voltage_v=v["V_oc"] * 1000,
        bolted_fault_ka=v["I_bf"],
        gap_mm=v["G"],
        working_distance_mm=v["D"],
        electrodes=Electrodes(row["EC"]),
        arc_duration_ms=v["T"],
        reduced_arc_duration_ms=v["T"],
        enclosure=Enclosure(v["width"], v["height"], v["depth"]),
    )
    rel = 1e-5
    assert study.arcing_current.value == pytest.approx(v["I_arc_max"], rel=rel)
    assert study.reduced_arcing_current.value == pytest.approx(v["I_arc_min"], rel=rel)
    assert study.energy_at_arcing_current.value * J_PER_CAL == pytest.approx(
        v["E_joules_max"], rel=rel
    )
    reduced = study.energy_at_reduced_current
    assert reduced is not None
    assert reduced.value * J_PER_CAL == pytest.approx(v["E_joules_min"], rel=rel)
    assert study.flash_boundary.value == pytest.approx(max(v["AFB_max"], v["AFB_min"]), rel=rel)


def test_annex_d1_worked_example() -> None:
    # 4.16 kV, 15 kA, VCB, gap 104 mm, 914.4 mm, 197 ms, box 762 × 1143 mm:
    # Iarc = 12.979 kA, CF = 1.284, E = 12.152 J/cm² (values of Annex D.1).
    study = ieee1584_arc_flash(
        4160, 15, 104, 914.4, Electrodes.VCB, 197, enclosure=Enclosure(762, 1143, 762)
    )
    assert study.arcing_current.value == pytest.approx(12.979, abs=0.001)
    assert study.enclosure_factor == pytest.approx(1.284, abs=0.001)
    assert study.incident_energy.value * J_PER_CAL == pytest.approx(12.152, abs=0.001)
    assert study.energy_at_reduced_current is None
    assert any("Iarc,min" in u for u in study.unchecked)
    assert PROVENANCE in dict(study.incident_energy.inputs).values()


def test_slower_device_at_reduced_current_governs() -> None:
    box = Enclosure(508, 508, 508)
    study = ieee1584_arc_flash(400, 20, 25, 457.2, Electrodes.VCB, 50, 300, box)
    assert study.governing_case == "reduced"
    reduced = study.energy_at_reduced_current
    assert reduced is not None
    assert study.incident_energy.value == reduced.value
    assert reduced.value > study.energy_at_arcing_current.value


def test_refusals() -> None:
    box = Enclosure(508, 508, 508)
    with pytest.raises(DisputedNormativeDataError, match="HOA"):
        ieee1584_arc_flash(400, 20, 25, 457.2, Electrodes.HOA, 100, 100)
    with pytest.raises(InvalidInputError, match="enclosure"):
        ieee1584_arc_flash(400, 20, 25, 457.2, Electrodes.VCB, 100)
    with pytest.raises(InvalidInputError, match="208 V"):
        ieee1584_arc_flash(20_000, 20, 152, 914.4, Electrodes.VCB, 100, enclosure=box)
    with pytest.raises(InvalidInputError, match="0.5 to 106"):
        ieee1584_arc_flash(400, 120, 25, 457.2, Electrodes.VCB, 100, enclosure=box)
    with pytest.raises(InvalidInputError, match="19.05 to 254"):
        ieee1584_arc_flash(4160, 20, 10, 914.4, Electrodes.VCB, 100, enclosure=box)
    with pytest.raises(InvalidInputError, match="305 mm"):
        ieee1584_arc_flash(400, 20, 25, 200, Electrodes.VCB, 100, enclosure=box)


def test_open_air_needs_no_enclosure() -> None:
    study = ieee1584_arc_flash(480, 20, 32, 457.2, Electrodes.VOA, 100, 100)
    assert study.enclosure_factor == 1.0
