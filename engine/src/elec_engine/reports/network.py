"""Radial low-voltage network: short-circuit currents and cumulative voltage
drop at every board, from one transformer.

Each link is a cable from its parent board (or the transformer) to a board.
For every board the engine computes, with the existing IEC checks:

* I"k3 max (IEC 60909-0, cables at 20 °C) through the whole path;
* I"k3 min (cmin, minimum feeder level, cables at the end-of-fault
  temperature given for the network);
* the voltage drop of each link with R at the conductor operating
  temperature, R = R20 · (1 + 0.004 · (θ − 20)), θ = 70 °C (PVC) or 90 °C
  (XLPE/EPR), the same temperature coefficient as the short-circuit module,
  and the drop from the origin (sum along the path).

Nothing new is computed: the network only chains the checks along each path.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from elec_engine.calculations.design_current import SystemType
from elec_engine.calculations.short_circuit import RESISTANCE_TEMPERATURE_COEFFICIENT
from elec_engine.calculations.voltage_drop import voltage_drop
from elec_engine.core.errors import InvalidInputError
from elec_engine.standards.iec.short_circuit import Cable, lv_three_phase_max, lv_three_phase_min

OPERATING_TEMPERATURE_C = {"PVC": 70.0, "XLPE": 90.0, "EPR": 90.0}


@dataclass(frozen=True, slots=True)
class Source:
    feeder_voltage_v: float
    feeder_sc_max_a: float
    feeder_sc_min_a: float
    transformer_power_va: float
    transformer_lv_voltage_v: float
    transformer_ukr_percent: float
    transformer_losses_w: float
    nominal_voltage_v: float = 400.0
    lv_tolerance_percent: int = 10


@dataclass(frozen=True, slots=True)
class Link:
    board: str
    parent: str | None  # None: fed from the transformer
    cable: Cable
    insulation: str  # PVC | XLPE | EPR
    current_a: float  # design current carried by the link
    power_factor: float


@dataclass(frozen=True, slots=True)
class BoardResult:
    board: str
    path: tuple[str, ...]
    ik3_max_a: float
    ip_a: float
    ik3_min_a: float
    link_drop_percent: float
    drop_from_origin_percent: float


def analyse(
    source: Source, links: tuple[Link, ...], end_of_fault_temperature_c: float
) -> dict[str, BoardResult]:
    by_board: dict[str, Link] = {}
    for link in links:
        if link.board in by_board:
            raise InvalidInputError(f"Board {link.board!r} is fed twice: the network is radial")
        if link.insulation not in OPERATING_TEMPERATURE_C:
            raise InvalidInputError(f"Unknown insulation {link.insulation!r}")
        by_board[link.board] = link

    def path_of(board: str) -> list[Link]:
        path: list[Link] = []
        seen: set[str] = set()
        current: str | None = board
        while current is not None:
            if current in seen:
                raise InvalidInputError(f"Loop through board {current!r}")
            seen.add(current)
            if current not in by_board:
                raise InvalidInputError(f"Board {current!r} has no feeding link")
            path.append(by_board[current])
            current = by_board[current].parent
        return list(reversed(path))

    drops: dict[str, float] = {}
    for link in links:
        theta = OPERATING_TEMPERATURE_C[link.insulation]
        r_hot = link.cable.resistance_ohm_per_km * (
            1 + RESISTANCE_TEMPERATURE_COEFFICIENT * (theta - 20)
        )
        drop = voltage_drop(
            link.current_a / link.cable.parallel,
            link.cable.length_m,
            source.nominal_voltage_v,
            SystemType.THREE_PHASE,
            resistance_ohm_per_km=r_hot,
            reactance_ohm_per_km=link.cable.reactance_ohm_per_km,
            power_factor=link.power_factor,
        )
        drops[link.board] = drop.percent.value

    results: dict[str, BoardResult] = {}
    for link in links:
        path = path_of(link.board)
        cables = tuple(item.cable for item in path)
        s = source
        maximum, _ = lv_three_phase_max(
            s.feeder_voltage_v,
            s.feeder_sc_max_a,
            s.transformer_power_va,
            s.transformer_lv_voltage_v,
            s.transformer_ukr_percent,
            s.transformer_losses_w,
            s.nominal_voltage_v,
            cables=cables,
            lv_tolerance_percent=s.lv_tolerance_percent,
        )
        minimum, _ = lv_three_phase_min(
            s.feeder_voltage_v,
            s.feeder_sc_min_a,
            s.transformer_power_va,
            s.transformer_lv_voltage_v,
            s.transformer_ukr_percent,
            s.transformer_losses_w,
            s.nominal_voltage_v,
            cables=cables,
            end_temperature_c=end_of_fault_temperature_c,
            lv_tolerance_percent=s.lv_tolerance_percent,
        )
        results[link.board] = BoardResult(
            board=link.board,
            path=tuple(item.board for item in path),
            ik3_max_a=maximum.ik3.value,
            ip_a=maximum.ip.value,
            ik3_min_a=minimum.ik3.value,
            link_drop_percent=drops[link.board],
            drop_from_origin_percent=math.fsum(drops[item.board] for item in path),
        )
    return results
