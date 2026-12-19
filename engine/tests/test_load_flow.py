"""IEEE 14-bus test case (University of Washington archive, IEEE CDF, 1962).

Data and published solution as distributed in the IEEE Common Data Format
(also MATPOWER case14). The solution columns are rounded to 0.001 p.u. and
0.01 degree, and come from the original 1962 study: re-solving the same data
moves bus 4 by 0.0013 p.u. and some angles by up to 0.017 degree, a known
property of this case. The tolerances below allow for that and no more.
"""

import pytest

from elec_engine.calculations.load_flow import Branch, Bus, BusType, load_flow
from elec_engine.core.errors import InvalidInputError

S, PV, PQ = BusType.SLACK, BusType.PV, BusType.PQ
# id, type, Pd, Qd, Bs, V (published), angle (published), Pg
DATA = [
    (1, S, 0, 0, 0, 1.06, 0.0, 232.4),
    (2, PV, 21.7, 12.7, 0, 1.045, -4.98, 40),
    (3, PV, 94.2, 19, 0, 1.01, -12.72, 0),
    (4, PQ, 47.8, -3.9, 0, 1.019, -10.33, 0),
    (5, PQ, 7.6, 1.6, 0, 1.02, -8.78, 0),
    (6, PV, 11.2, 7.5, 0, 1.07, -14.22, 0),
    (7, PQ, 0, 0, 0, 1.062, -13.37, 0),
    (8, PV, 0, 0, 0, 1.09, -13.36, 0),
    (9, PQ, 29.5, 16.6, 19, 1.056, -14.94, 0),
    (10, PQ, 9, 5.8, 0, 1.051, -15.10, 0),
    (11, PQ, 3.5, 1.8, 0, 1.057, -14.79, 0),
    (12, PQ, 6.1, 1.6, 0, 1.055, -15.07, 0),
    (13, PQ, 13.5, 5.8, 0, 1.05, -15.16, 0),
    (14, PQ, 14.9, 5, 0, 1.036, -16.04, 0),
]
BRANCHES = [
    Branch(1, 2, 0.01938, 0.05917, 0.0528),
    Branch(1, 5, 0.05403, 0.22304, 0.0492),
    Branch(2, 3, 0.04699, 0.19797, 0.0438),
    Branch(2, 4, 0.05811, 0.17632, 0.034),
    Branch(2, 5, 0.05695, 0.17388, 0.0346),
    Branch(3, 4, 0.06701, 0.17103, 0.0128),
    Branch(4, 5, 0.01335, 0.04211),
    Branch(4, 7, 0, 0.20912, ratio=0.978),
    Branch(4, 9, 0, 0.55618, ratio=0.969),
    Branch(5, 6, 0, 0.25202, ratio=0.932),
    Branch(6, 11, 0.09498, 0.1989),
    Branch(6, 12, 0.12291, 0.25581),
    Branch(6, 13, 0.06615, 0.13027),
    Branch(7, 8, 0, 0.17615),
    Branch(7, 9, 0, 0.11001),
    Branch(9, 10, 0.03181, 0.0845),
    Branch(9, 14, 0.12711, 0.27038),
    Branch(10, 11, 0.08205, 0.19207),
    Branch(12, 13, 0.22092, 0.19988),
    Branch(13, 14, 0.17093, 0.34802),
]


def buses() -> list[Bus]:
    out = []
    for bid, kind, pd, qd, bs, vm, _, pg in DATA:
        start = vm if kind is not PQ else 1.0
        out.append(Bus(bid, kind, pd, qd, pg, start, 0.0, shunt_mvar=bs))
    return out


def test_ieee_14_bus_matches_the_published_solution() -> None:
    result = load_flow(buses(), BRANCHES)
    assert result.iterations <= 6
    for bid, _, _, _, _, vm, va, _ in DATA:
        assert result.voltage_pu[bid] == pytest.approx(vm, abs=0.0015)
        assert result.angle_deg[bid] == pytest.approx(va, abs=0.02)
    assert result.generation_mw[1] == pytest.approx(232.4, abs=0.1)
    # Losses are positive and small: generation exceeds the load by 13.4 MW
    load = sum(d[2] for d in DATA)
    losses = sum(result.generation_mw.values()) - load
    assert 13.0 < losses < 14.0


def test_bad_networks() -> None:
    with pytest.raises(InvalidInputError):
        load_flow([Bus(1, PQ), Bus(2, PQ)], [Branch(1, 2, 0.01, 0.1)])
    with pytest.raises(InvalidInputError):
        load_flow([Bus(1, S), Bus(2, PQ)], [Branch(1, 3, 0.01, 0.1)])
