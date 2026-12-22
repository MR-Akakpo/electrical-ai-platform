from collections.abc import Callable

import pytest

from elec_engine.core.errors import DisputedNormativeDataError, InvalidInputError
from elec_engine.standards.nf_c_15_100.dwelling import check_dwelling_circuit


def test_sockets_and_hob() -> None:
    ok = check_dwelling_circuit("sockets 16 A on 2.5 mm²", 2.5, 20, points=10)
    assert ok.compliant
    assert ok.max_points is not None and ok.max_points.value == 12
    bad = check_dwelling_circuit("sockets 16 A on 1.5 mm²", 1.5, 20, points=9)
    assert not bad.compliant
    assert bad.failures == ("breaker 20 A > 16 A", "9 points > 8")
    hob = check_dwelling_circuit("cooking hob or cooker, single-phase", 6, 32)
    assert hob.compliant and hob.max_points is None
    assert not check_dwelling_circuit("cooking hob or cooker, single-phase", 4, 32).compliant


def test_circuits_confirmed_by_several_manufacturers() -> None:
    assert check_dwelling_circuit("ventilation (VMC)", 1.5, 2).compliant
    assert not check_dwelling_circuit("ventilation (VMC)", 1.5, 10).compliant
    assert check_dwelling_circuit("non-instantaneous water heater", 2.5, 20).compliant
    assert check_dwelling_circuit("cooking hob or cooker, three-phase", 2.5, 20).compliant
    assert check_dwelling_circuit("electric vehicle charging point 32 A", 10, 40).compliant
    assert check_dwelling_circuit("lighting", 1.5, 16, points=8).compliant
    assert not check_dwelling_circuit("lighting", 1.5, 16, points=9).compliant


def test_unconfirmed_cells_are_refused(unconfirm: Callable[[str, str], None]) -> None:
    unconfirm("nf_c_15_100.dwelling_max_breaker", "ventilation (VMC)")
    with pytest.raises(DisputedNormativeDataError):
        check_dwelling_circuit("ventilation (VMC)", 1.5, 2)


def test_points_required_where_limited() -> None:
    with pytest.raises(InvalidInputError, match="number of points"):
        check_dwelling_circuit("kitchen worktop sockets", 2.5, 20)


def test_nf_voltage_drop_matches_iec_limits() -> None:
    from elec_engine.calculations.design_current import SystemType
    from elec_engine.data.tables import load_table
    from elec_engine.standards.nf_c_15_100.voltage_drop import (
        IEC_KEYS,
        IEC_USE,
        LIMITS_PERCENT,
        check_voltage_drop,
    )

    iec = load_table("iec_60364_5_52.voltage_drop_limits")
    for (supply, use), value in LIMITS_PERCENT.items():
        assert iec.lookup(installation_type=IEC_KEYS[supply], use=IEC_USE[use]) == value
    # 16 A over 40 m of 2.5 mm² copper, single-phase 230 V, cos φ 1:
    # 2 · 0.0225 · 40 / 2.5 · 16 = 11.52 V = 5.0 %: above 3 % for lighting.
    result = check_voltage_drop(
        16, 40, 230, SystemType.SINGLE_PHASE, "copper", 2.5, 1.0, use="lighting"
    )
    assert result.drop.percent.value > 3
    assert not result.compliant
    assert result.limit.value == 3


def test_unconfirmed_points_limit_does_not_block_section_and_breaker(
    unconfirm: Callable[[str, str], None],
) -> None:
    unconfirm("nf_c_15_100.dwelling_max_points", "lighting")
    result = check_dwelling_circuit("lighting", 1.5, 20)
    assert not result.compliant  # 20 A > 16 A
    assert result.max_points is None
    assert result.unchecked and "points" in result.unchecked[0]
    assert check_dwelling_circuit("lighting", 1.5, 16).compliant
