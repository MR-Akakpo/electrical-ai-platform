import math

import pytest

from elec_engine.calculations.compensation import (
    correction_effect,
    required_reactive_power,
    resonance_order,
    transformer_short_circuit_power,
)
from elec_engine.core.errors import InvalidInputError


def test_reactive_power_from_tangents() -> None:
    # cos φ 0.8 → 1: tan φ1 = 0.75 exactly (3-4-5 triangle)
    assert required_reactive_power(100, 0.8, 1.0).value == pytest.approx(75)
    # 0.6 → 0.8: tan 4/3 → 3/4
    assert required_reactive_power(300, 0.6, 0.8).value == pytest.approx(300 * (4 / 3 - 3 / 4))


def test_effect_on_current_and_losses() -> None:
    effect = correction_effect(400, 0.8, 1.0)
    assert effect.current_ratio == pytest.approx(0.8)
    assert effect.loss_ratio == pytest.approx(0.64)
    assert (effect.apparent_power_kva_before, effect.apparent_power_kva_after) == (500, 400)


def test_resonance_with_a_transformer() -> None:
    ssc = transformer_short_circuit_power(1000, 6)  # 16 667 kVA
    assert ssc == pytest.approx(100000 / 6)
    assert resonance_order(ssc, 400).value == pytest.approx(math.sqrt(ssc / 400))  # ≈ 6.45


def test_inputs_are_checked() -> None:
    with pytest.raises(InvalidInputError):
        required_reactive_power(100, 0.9, 0.8)
    with pytest.raises(InvalidInputError):
        required_reactive_power(100, 0, 0.9)
    with pytest.raises(InvalidInputError):
        resonance_order(0, 100)
    with pytest.raises(InvalidInputError):
        transformer_short_circuit_power(1000, 0)
