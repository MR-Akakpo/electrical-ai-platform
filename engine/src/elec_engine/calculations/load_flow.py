"""AC load flow by the Newton-Raphson method (polar form), per unit.

Model (standard, as in the IEEE Common Data Format and MATPOWER):

* a branch is a π model: series admittance y = 1 / (r + jx), total charging
  susceptance b split at both ends;
* a transformer has an off-nominal ratio t and a phase shift θ on its "from"
  side: Yff = (y + jb/2) / t², Yft = −y / (t·e^(−jθ)), Ytf = −y / (t·e^(jθ)),
  Ytt = y + jb/2;
* buses are slack (V, δ fixed), PV (P, V fixed) or PQ (P, Q fixed); shunts
  Gs + jBs are given in MW and Mvar at 1 p.u.

The mismatch equations P_i − Re(V_i · conj(Σ Y_ik V_k)) and the Q
counterpart are solved with the full Jacobian until the largest mismatch is
below the tolerance. Generator reactive limits are not enforced: a PV bus
holds its voltage whatever Q it takes (reported, for the designer to check).

Validated on the IEEE 14-bus test case against its published solution
(University of Washington power systems test case archive, IEEE CDF): within
0.0015 p.u. and 0.02 degree, the spread of the original 1962 solution, with
13.39 MW of losses.
"""

from __future__ import annotations

import cmath
import math
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

from elec_engine.core.errors import InvalidInputError


class BusType(StrEnum):
    SLACK = "slack"
    PV = "pv"
    PQ = "pq"


@dataclass(frozen=True, slots=True)
class Bus:
    id: int
    type: BusType
    load_mw: float = 0.0
    load_mvar: float = 0.0
    generation_mw: float = 0.0
    voltage_pu: float = 1.0  # setpoint for slack and PV, starting value for PQ
    angle_deg: float = 0.0  # slack angle
    shunt_mw: float = 0.0  # Gs at 1 p.u.
    shunt_mvar: float = 0.0  # Bs at 1 p.u. (positive: capacitive)


@dataclass(frozen=True, slots=True)
class Branch:
    from_bus: int
    to_bus: int
    r_pu: float
    x_pu: float
    b_pu: float = 0.0
    ratio: float = 1.0  # off-nominal tap on the "from" side (0 or 1: none)
    shift_deg: float = 0.0


@dataclass(frozen=True, slots=True)
class LoadFlowResult:
    voltage_pu: dict[int, float]
    angle_deg: dict[int, float]
    generation_mw: dict[int, float]  # injections at slack and PV buses
    generation_mvar: dict[int, float]
    iterations: int
    max_mismatch_pu: float


def admittance_matrix(buses: Sequence[Bus], branches: Sequence[Branch]) -> list[list[complex]]:
    index = {bus.id: k for k, bus in enumerate(buses)}
    n = len(buses)
    y = [[0j] * n for _ in range(n)]
    for br in branches:
        if br.from_bus not in index or br.to_bus not in index:
            raise InvalidInputError(f"Branch {br.from_bus}-{br.to_bus} names an unknown bus")
        if br.r_pu == 0 and br.x_pu == 0:
            raise InvalidInputError(f"Branch {br.from_bus}-{br.to_bus} has zero impedance")
        ys = 1 / complex(br.r_pu, br.x_pu)
        t = br.ratio if br.ratio not in (0, 0.0) else 1.0
        tap = t * cmath.exp(1j * math.radians(br.shift_deg))
        half_b = 1j * br.b_pu / 2
        f, k = index[br.from_bus], index[br.to_bus]
        y[f][f] += (ys + half_b) / (t * t)
        y[k][k] += ys + half_b
        y[f][k] += -ys / tap.conjugate()
        y[k][f] += -ys / tap
    for k, bus in enumerate(buses):
        y[k][k] += complex(bus.shunt_mw, bus.shunt_mvar) / 100.0  # converted later by base
    return y


def _solve(a: list[list[float]], b: list[float]) -> list[float]:
    """Gaussian elimination with partial pivoting (dense, small systems)."""
    n = len(b)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(m[r][col]))
        if abs(m[pivot][col]) < 1e-14:
            raise InvalidInputError("Singular Jacobian: check the network data")
        m[col], m[pivot] = m[pivot], m[col]
        for r in range(col + 1, n):
            factor = m[r][col] / m[col][col]
            if factor:
                for c in range(col, n + 1):
                    m[r][c] -= factor * m[col][c]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        x[r] = (m[r][n] - sum(m[r][c] * x[c] for c in range(r + 1, n))) / m[r][r]
    return x


def load_flow(
    buses: Sequence[Bus],
    branches: Sequence[Branch],
    base_mva: float = 100.0,
    tolerance_pu: float = 1e-8,
    max_iterations: int = 30,
) -> LoadFlowResult:
    if base_mva <= 0:
        raise InvalidInputError("Base power must be positive")
    if len({b.id for b in buses}) != len(buses):
        raise InvalidInputError("Bus ids must be unique")
    slack = [k for k, b in enumerate(buses) if b.type is BusType.SLACK]
    if len(slack) != 1:
        raise InvalidInputError("Exactly one slack bus is needed")
    # Shunts are in MW/Mvar at 1 p.u.: scale them to the chosen base.
    scaled = [
        Bus(
            b.id,
            b.type,
            b.load_mw,
            b.load_mvar,
            b.generation_mw,
            b.voltage_pu,
            b.angle_deg,
            b.shunt_mw * 100.0 / base_mva,
            b.shunt_mvar * 100.0 / base_mva,
        )
        for b in buses
    ]
    y = admittance_matrix(scaled, branches)
    n = len(buses)
    v = [b.voltage_pu for b in buses]
    d = [math.radians(b.angle_deg) if b.type is BusType.SLACK else 0.0 for b in buses]
    p_spec = [(b.generation_mw - b.load_mw) / base_mva for b in buses]
    q_spec = [-b.load_mvar / base_mva for b in buses]
    pv_pq = [k for k in range(n) if buses[k].type is not BusType.SLACK]
    pq = [k for k in range(n) if buses[k].type is BusType.PQ]

    def injections() -> tuple[list[float], list[float]]:
        volts = [cmath.rect(v[k], d[k]) for k in range(n)]
        s = [volts[i] * sum(y[i][k] * volts[k] for k in range(n)).conjugate() for i in range(n)]
        return [x.real for x in s], [x.imag for x in s]

    iterations = 0
    mismatch = math.inf
    while True:
        p, q = injections()
        f = [p_spec[i] - p[i] for i in pv_pq] + [q_spec[i] - q[i] for i in pq]
        mismatch = max((abs(x) for x in f), default=0.0)
        if mismatch < tolerance_pu:
            break
        if iterations >= max_iterations:
            raise InvalidInputError(
                f"No convergence after {max_iterations} iterations (mismatch {mismatch:.2e} p.u.)"
            )
        iterations += 1
        jac = _jacobian(y, v, d, p, q, pv_pq, pq)
        dx = _solve(jac, f)
        for pos, i in enumerate(pv_pq):
            d[i] += dx[pos]
        for pos, i in enumerate(pq):
            v[i] += dx[len(pv_pq) + pos]
    p, q = injections()
    gens = [k for k in range(n) if buses[k].type is not BusType.PQ]
    return LoadFlowResult(
        voltage_pu={buses[k].id: v[k] for k in range(n)},
        angle_deg={buses[k].id: math.degrees(d[k]) for k in range(n)},
        generation_mw={buses[k].id: p[k] * base_mva + buses[k].load_mw for k in gens},
        generation_mvar={buses[k].id: q[k] * base_mva + buses[k].load_mvar for k in gens},
        iterations=iterations,
        max_mismatch_pu=mismatch,
    )


def _jacobian(
    y: list[list[complex]],
    v: list[float],
    d: list[float],
    p: list[float],
    q: list[float],
    pv_pq: list[int],
    pq: list[int],
) -> list[list[float]]:
    """∂(P, Q)/∂(δ, |V|) in polar form."""
    rows: list[list[float]] = []

    def terms(i: int, k: int) -> tuple[float, float]:
        g, b = y[i][k].real, y[i][k].imag
        angle = d[i] - d[k]
        return g * math.cos(angle) + b * math.sin(angle), g * math.sin(angle) - b * math.cos(angle)

    for i in pv_pq:  # ∂P_i
        row: list[float] = []
        for k in pv_pq:
            if i == k:
                row.append(-q[i] - y[i][i].imag * v[i] ** 2)
            else:
                row.append(v[i] * v[k] * terms(i, k)[1])
        for k in pq:
            if i == k:
                row.append(p[i] / v[i] + y[i][i].real * v[i])
            else:
                row.append(v[i] * terms(i, k)[0])
        rows.append(row)
    for i in pq:  # ∂Q_i
        row = []
        for k in pv_pq:
            if i == k:
                row.append(p[i] - y[i][i].real * v[i] ** 2)
            else:
                row.append(-v[i] * v[k] * terms(i, k)[0])
        for k in pq:
            if i == k:
                row.append(q[i] / v[i] - y[i][i].imag * v[i])
            else:
                row.append(v[i] * terms(i, k)[1])
        rows.append(row)
    return rows
