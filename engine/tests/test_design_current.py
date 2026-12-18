import math

import pytest

from elec_engine.calculations import SystemType, design_current
from elec_engine.core import InvalidInputError


def test_three_phase() -> None:
    result = design_current(100_000, 400, SystemType.THREE_PHASE, power_factor=0.8)
    assert result.value == pytest.approx(100_000 / (math.sqrt(3) * 400 * 0.8))
    assert result.unit == "A"
    assert "√3" in result.formula


def test_single_phase() -> None:
    assert design_current(2300, 230, SystemType.SINGLE_PHASE, 1.0).value == pytest.approx(10.0)


def test_dc_rejects_power_factor() -> None:
    assert design_current(480, 48, SystemType.DC).value == pytest.approx(10.0)
    with pytest.raises(InvalidInputError):
        design_current(480, 48, SystemType.DC, power_factor=0.9)


@pytest.mark.parametrize("pf", [None, 0, -0.5, 1.2])
def test_ac_requires_valid_power_factor(pf: float | None) -> None:
    with pytest.raises(InvalidInputError):
        design_current(1000, 230, SystemType.SINGLE_PHASE, power_factor=pf)


@pytest.mark.parametrize(("power", "voltage"), [(0, 230), (-1, 230), (1000, 0)])
def test_rejects_non_positive_inputs(power: float, voltage: float) -> None:
    with pytest.raises(InvalidInputError):
        design_current(power, voltage, SystemType.SINGLE_PHASE, power_factor=1)
