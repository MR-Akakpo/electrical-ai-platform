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


def test_single_source_cells_are_refused() -> None:
    with pytest.raises(DisputedNormativeDataError):
        check_dwelling_circuit("ventilation (VMC)", 1.5, 2)
    with pytest.raises(DisputedNormativeDataError):
        check_dwelling_circuit("lighting", 1.5, 16, points=6)  # 8 points: Legrand only


def test_points_required_where_limited() -> None:
    with pytest.raises(InvalidInputError, match="number of points"):
        check_dwelling_circuit("kitchen worktop sockets", 2.5, 20)
