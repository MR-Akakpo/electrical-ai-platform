import dataclasses
import math

import pytest

from elec_engine.calculations.design_current import SystemType
from elec_engine.core.errors import InvalidInputError
from elec_engine.reports.circuit_note import Circuit, circuit_note, to_markdown
from elec_engine.standards.iec.cable_sizing import Installation

CIRCUIT = Circuit(
    name="Atelier, prises",
    design_current_a=39,
    rated_current_a=40,
    installation=Installation("C", "copper", "PVC", 3),
    length_m=50,
    nominal_voltage_v=400,
    system=SystemType.THREE_PHASE,
    power_factor=0.85,
    installation_type="B: supplied from a private LV supply",
    use="other uses",
    upstream_drop_percent=1.0,
    let_through_energy_a2s=1e5,
    trip_current_a=400,  # curve C, 10 · In
    pe_section_mm2=6,
)


def test_full_note() -> None:
    note = circuit_note(CIRCUIT)
    assert note.cross_section_mm2 == 6  # 41 A ≥ 40 A
    keys = [c.key for c in note.checks]
    assert keys == ["ib_le_in", "section", "voltage_drop", "thermal_withstand", "tn_length"]
    assert note.compliant
    drop = next(c for c in note.checks if c.key == "voltage_drop")
    expected = 100 * math.sqrt(3) * 39 * 0.05 * (3.75 * 0.85 + 0.08 * math.sqrt(1 - 0.85**2)) / 400
    assert drop.traces[0].value == pytest.approx(expected)
    tn = next(c for c in note.checks if c.key == "tn_length")
    assert tn.traces[0].value == pytest.approx(0.8 * 230 * 6 / (0.023 * 2 * 400))  # 60 m


def test_markdown_flags_a_failure_and_lists_sources() -> None:
    note = circuit_note(dataclasses.replace(CIRCUIT, length_m=80))
    assert not note.compliant
    text = to_markdown(note)
    assert "NON CONFORME" in text
    assert "## Sources" in text
    assert "IEC 60364-5-52" in text
    assert "Calculation note" in to_markdown(note, "en")
    assert "NO CONFORME" in to_markdown(note, "es")
    with pytest.raises(InvalidInputError):
        to_markdown(note, "de")


def test_tn_check_needs_pe() -> None:
    with pytest.raises(InvalidInputError):
        circuit_note(dataclasses.replace(CIRCUIT, pe_section_mm2=None))
