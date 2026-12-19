import pytest

from elec_engine.core.errors import InvalidInputError
from elec_engine.standards.iec.thermal_withstand import thermal_withstand


def test_k_squared_s_squared() -> None:
    # Cu PVC, 10 mm²: k = 115 → k²S² = 1 322 500 A²s
    check = thermal_withstand(10, "copper", "PVC", fault_current_a=5000, clearing_time_s=0.05)
    assert check.allowed_energy.value == pytest.approx(1_322_500)
    assert check.let_through_energy_a2s == pytest.approx(1_250_000)
    assert check.compliant
    assert not thermal_withstand(10, "copper", "PVC", let_through_energy_a2s=2e6).compliant
    # Above 300 mm², PVC copper k = 103
    big = thermal_withstand(400, "copper", "PVC", let_through_energy_a2s=1e9)
    assert big.allowed_energy.value == pytest.approx((103 * 400) ** 2)


def test_inputs() -> None:
    with pytest.raises(InvalidInputError):
        thermal_withstand(10, "copper", "PVC")
    with pytest.raises(InvalidInputError):
        thermal_withstand(10, "copper", "PVC", fault_current_a=1000, clearing_time_s=6)
