import math

import pytest

from elec_engine.calculations.motors import full_load_current, starting_voltage_dip
from elec_engine.core.errors import InvalidInputError


def test_full_load_current() -> None:
    # 75 kW, 400 V, η 0.95, cos φ 0.86: 75000 / (√3 · 400 · 0.817) = 132.5 A
    current = full_load_current(75, 400, 0.95, 0.86).value
    assert current == pytest.approx(75000 / (math.sqrt(3) * 400 * 0.95 * 0.86))
    assert current == pytest.approx(132.5, abs=0.1)


def test_starting_dip_projects_on_the_impedance() -> None:
    # Pure reactance, cos φd = 0.6 (sin 0.8): ΔU = √3 · 600 · 0.01 · 0.8
    dip = starting_voltage_dip(100, 6, 0.6, 400, 0.0, 0.01).value
    assert dip == pytest.approx(100 * math.sqrt(3) * 600 * 0.01 * 0.8 / 400)
    with_load = starting_voltage_dip(100, 6, 0.6, 400, 0.0, 0.01, base_current_a=200).value
    assert with_load == pytest.approx(dip)  # cos φ 1 on a pure reactance adds nothing
    resistive = starting_voltage_dip(100, 6, 0.6, 400, 0.01, 0.0, base_current_a=200).value
    assert resistive == pytest.approx(100 * math.sqrt(3) * (600 * 0.6 + 200) * 0.01 / 400)


def test_bad_inputs() -> None:
    with pytest.raises(InvalidInputError):
        full_load_current(10, 400, 1.2, 0.8)
    with pytest.raises(InvalidInputError):
        starting_voltage_dip(100, 0.5, 0.3, 400, 0.01, 0.01)
