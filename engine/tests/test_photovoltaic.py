import pytest

from elec_engine.calculations.photovoltaic import max_string_voltage, string_protection
from elec_engine.core.errors import InvalidInputError


def test_cold_string_voltage() -> None:
    # 20 modules, 49.5 V, -0.29 %/K, -10 °C: 990 · (1 + 0.0029 · 35) = 1090.5 V
    result = max_string_voltage(20, 49.5, -0.0029, -10)
    assert result.value == pytest.approx(990 * 1.1015)


def test_string_protection_rules() -> None:
    two = string_protection(2, 13.9, 25)
    assert not two.required  # reverse current 13.9 A ≤ 25 A
    four = string_protection(4, 13.9, 25)
    assert four.required  # 41.7 A > 25 A
    assert four.min_rating_a == pytest.approx(20.85)
    assert four.max_rating_a == 25  # IMOD_MAX_OCPR below 2.4 · Isc = 33.4 A
    assert not four.notes
    tight = string_protection(4, 13.9, 20)
    assert tight.notes  # 20.85 A > 20 A: no rating fits


def test_inputs_checked() -> None:
    with pytest.raises(InvalidInputError):
        max_string_voltage(20, 49.5, 0.003, -10)
    with pytest.raises(InvalidInputError):
        string_protection(0, 10, 20)
