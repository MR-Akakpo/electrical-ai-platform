import pytest

from elec_engine.calculations import SystemType
from elec_engine.core.errors import InvalidInputError
from elec_engine.standards.iec.voltage_drop import check_voltage_drop

PUBLIC = "A: supplied directly from a public LV distribution system"
PRIVATE = "B: supplied from a private LV supply"


def test_three_phase_feeder_against_hand_calculation() -> None:
    # u = (0.0225·100/35·0.8 + 0.00008·100·0.6)·100 A = 5.623 V on U0 = 230.94 V
    check = check_voltage_drop(
        100, 100, 400, SystemType.THREE_PHASE, "copper", 35, 0.8, PUBLIC, "other uses"
    )
    u0 = 400 / 3**0.5
    expected = (0.0225 * 100 / 35 * 0.8 + 0.00008 * 100 * 0.6) * 100 / u0 * 100
    assert check.drop.percent.value == pytest.approx(expected)
    assert check.limit.value == 5
    assert check.compliant
    assert check.drop.volts.sources


def test_single_phase_lighting_over_the_limit() -> None:
    check = check_voltage_drop(
        16, 60, 230, SystemType.SINGLE_PHASE, "copper", 1.5, 1.0, PUBLIC, "lighting"
    )
    # u = 2·0.0225·60/1.5·16 = 28.8 V → 12.5 %
    assert check.drop.percent.value == pytest.approx(12.52, abs=0.01)
    assert not check.compliant


def test_private_supply_limit_and_aluminium() -> None:
    check = check_voltage_drop(
        200, 150, 400, SystemType.THREE_PHASE, "aluminium", 150, 0.85, PRIVATE, "other uses"
    )
    assert check.limit.value == 8
    assert check.compliant


def test_dc_refused() -> None:
    with pytest.raises(InvalidInputError):
        check_voltage_drop(10, 10, 48, SystemType.DC, "copper", 10, 1.0, PUBLIC, "lighting")
