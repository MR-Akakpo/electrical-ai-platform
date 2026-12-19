import pytest

from elec_engine.calculations.power_balance import Group, Load, balance, standard_transformer_rating
from elec_engine.core.errors import InvalidInputError


def test_vector_sum_with_factors() -> None:
    motors = Load("pumps", 30, 0.8, efficiency=0.9, utilisation_factor=0.75, quantity=4)
    lighting = Load("lighting", 20, 1.0)
    group = Group("workshop", [motors, lighting], simultaneity_factor=0.9)
    result = balance(group)
    p_motors = 4 * 30 / 0.9 * 0.75  # 100 kW
    assert result.active_kw.value == pytest.approx((p_motors + 20) * 0.9)
    assert result.reactive_kvar.value == pytest.approx(p_motors * 0.75 * 0.9)
    assert result.apparent_kva.value == pytest.approx(0.9 * abs(complex(120, 75)))
    assert result.power_factor == pytest.approx(120 / abs(complex(120, 75)))


def test_nested_groups() -> None:
    inner = Group("board 1", [Load("a", 10, 1.0), Load("b", 10, 1.0)], simultaneity_factor=0.5)
    outer = Group("main", [inner, Load("c", 10, 1.0)], simultaneity_factor=0.8)
    assert balance(outer).active_kw.value == pytest.approx((10 + 10) * 0.8)


def test_transformer_rating_r10() -> None:
    assert standard_transformer_rating(141.6) == 160
    assert standard_transformer_rating(500, reserve_factor=1.25) == 630
    assert standard_transformer_rating(1000) == 1000
    assert standard_transformer_rating(20) == 25
    with pytest.raises(InvalidInputError):
        standard_transformer_rating(3500)


def test_bad_inputs() -> None:
    with pytest.raises(InvalidInputError):
        Load("x", 10, 1.2)
    with pytest.raises(InvalidInputError):
        Group("g", [], 1.0)
    with pytest.raises(InvalidInputError):
        Group("g", [Load("x", 1, 1.0)], 0)
