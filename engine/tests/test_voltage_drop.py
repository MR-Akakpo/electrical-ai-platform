"""Checks against the Schneider Electric Electrical Installation Guide, chapter G,
"Calculation of voltage drop in steady load conditions" (Figures G29 to G32):
copper, R = 23.7 Ω·mm²/km ÷ S, X = 0.08 Ω/km."""

import math

import pytest

from elec_engine.calculations import SystemType, drop_per_amp_km, voltage_drop
from elec_engine.core.errors import InvalidInputError

RHO_EIG_COPPER = 23.7  # Ω·mm²/km, the guide's convention
X_EIG = 0.08  # Ω/km


@pytest.mark.parametrize(
    ("section", "system", "cos_phi", "tabulated"),
    [
        (35, SystemType.THREE_PHASE, 0.8, 1.0),  # motor, normal service
        (35, SystemType.THREE_PHASE, 0.35, 0.54),  # motor, start-up
        (35, SystemType.THREE_PHASE, 1.0, 1.2),  # lighting
        (70, SystemType.THREE_PHASE, 1.0, 0.59),  # lighting
        (2.5, SystemType.SINGLE_PHASE, 1.0, 19),  # single-phase lighting
    ],
)
def test_reproduces_the_guide_drop_per_amp_km(
    section: float, system: SystemType, cos_phi: float, tabulated: float
) -> None:
    k = drop_per_amp_km(system, RHO_EIG_COPPER / section, X_EIG, cos_phi)
    # The guide prints two significant figures.
    assert float(f"{k:.2g}") == tabulated


def test_guide_example_1_motor_feeder() -> None:
    # 35 mm², 50 m, 100 A at cos φ 0.8; the guide uses its rounded 1 V/A/km → 5 V.
    drop = voltage_drop(100, 50, 400, SystemType.THREE_PHASE, RHO_EIG_COPPER / 35, X_EIG, 0.8)
    assert drop.volts.value == pytest.approx(5.0, rel=0.03)
    assert drop.percent.value == pytest.approx(1.28, abs=0.02)


def test_guide_example_2_lighting_circuit() -> None:
    # 2.5 mm², 20 m, 20 A single-phase: 19 V/A/km × 20 A × 0.02 km = 7.6 V.
    drop = voltage_drop(20, 20, 230, SystemType.SINGLE_PHASE, RHO_EIG_COPPER / 2.5, X_EIG, 1.0)
    assert drop.volts.value == pytest.approx(7.6, rel=0.01)


def test_dc_and_input_checks() -> None:
    drop = voltage_drop(10, 100, 48, SystemType.DC, 1.83)
    assert drop.volts.value == pytest.approx(2 * 1.83 * 10 * 0.1)
    assert "R" in drop.volts.formula
    with pytest.raises(InvalidInputError):
        voltage_drop(10, 100, 48, SystemType.DC, 1.83, power_factor=0.9)
    with pytest.raises(InvalidInputError):
        voltage_drop(10, 100, 400, SystemType.THREE_PHASE, 1.83)
    with pytest.raises(InvalidInputError):
        voltage_drop(10, -1, 400, SystemType.THREE_PHASE, 1.83, power_factor=0.9)


def test_three_phase_is_sqrt3_over_2_of_single_phase() -> None:
    three = drop_per_amp_km(SystemType.THREE_PHASE, 1.0, 0.08, 0.9)
    single = drop_per_amp_km(SystemType.SINGLE_PHASE, 1.0, 0.08, 0.9)
    assert three / single == pytest.approx(math.sqrt(3) / 2)
