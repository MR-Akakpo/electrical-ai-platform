"""Dwelling circuits, NF C 15-100 part 7-771: section, breaker and number of
points checked against the cross-checked tables.

Only circuit-breakers are covered: the Legrand source states that fuses are no
longer allowed in new dwelling installations. A cell that the two sources do
not both confirm (single source) is refused, as everywhere in the engine.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from elec_engine.core.citation import Traced
from elec_engine.core.errors import InvalidInputError
from elec_engine.data.tables import load_table


@dataclass(frozen=True, slots=True)
class DwellingCheck:
    min_section: Traced[float]
    max_breaker: Traced[float]
    max_points: Traced[float] | None  # None when the circuit has no such limit
    compliant: bool
    failures: tuple[str, ...]
    unchecked: tuple[str, ...] = ()  # limits not confirmed by two sources, not checked


def _traced(table_id: str, circuit_type: str, data_dir: Path | None) -> Traced[float]:
    table = load_table(table_id, data_dir)
    return Traced(
        value=table.lookup(circuit_type=circuit_type),
        unit=table.content.unit,
        formula=table_id.split(".", 1)[1],
        sources=(table.content.source,),
        inputs=(("circuit", circuit_type),),
    )


def check_dwelling_circuit(
    circuit_type: str,
    section_mm2: float,
    breaker_a: float,
    points: int | None = None,
    data_dir: Path | None = None,
) -> DwellingCheck:
    if section_mm2 <= 0 or breaker_a <= 0:
        raise InvalidInputError("Section and breaker rating must be positive")
    if points is not None and points < 1:
        raise InvalidInputError("A circuit has at least one point")
    section = _traced("nf_c_15_100.dwelling_min_section", circuit_type, data_dir)
    breaker = _traced("nf_c_15_100.dwelling_max_breaker", circuit_type, data_dir)
    points_table = load_table("nf_c_15_100.dwelling_max_points", data_dir)
    flag = points_table.flag(circuit_type=circuit_type)
    limit: Traced[float] | None = None
    unchecked: list[str] = []
    if flag is not None and flag.reason != "not_tabulated" and points is None:
        # The limit is not confirmed: without a number of points there is nothing to
        # check, so section and breaker are still checked and the gap is reported.
        unchecked.append(f"number of points ({flag.reason}: not confirmed by two sources)")
    elif flag is None or flag.reason != "not_tabulated":
        limit = _traced("nf_c_15_100.dwelling_max_points", circuit_type, data_dir)
    failures: list[str] = []
    if section_mm2 < section.value:
        failures.append(f"section {section_mm2:g} mm² < {section.value:g} mm²")
    if breaker_a > breaker.value:
        failures.append(f"breaker {breaker_a:g} A > {breaker.value:g} A")
    if limit is not None and points is not None and points > limit.value:
        failures.append(f"{points} points > {limit.value:g}")
    if limit is not None and points is None:
        raise InvalidInputError(f"Give the number of points: this circuit allows {limit.value:g}")
    return DwellingCheck(section, breaker, limit, not failures, tuple(failures), tuple(unchecked))
