"""Three-phase induction motors: full-load current and voltage dip at starting.

Full-load current from the nameplate:

    In = Pn / (√3 · U · η · cos φ)

Voltage dip during a direct-on-line start: the starting current Id (a ratio
given by the manufacturer, Id/In) at the starting power factor flows through
the supply impedance and the motor cable. With Z = R + jX per phase, the
approximate drop is

    ΔU / U = √3 · Id · (R · cos φd + X · sin φd) / U

the same projection as for a steady voltage drop (IEC 60364-5-52, Annex G),
applied to the starting current. Every motor value comes from the motor's
data sheet: nothing is assumed here. The other loads' current is left out;
add it with ``base_current_a`` (at ``base_power_factor``) to check the dip
seen at the busbar during the start.
"""

from __future__ import annotations

import math

from elec_engine.core.citation import Traced
from elec_engine.core.errors import InvalidInputError


def full_load_current(
    rated_power_kw: float, voltage_v: float, efficiency: float, power_factor: float
) -> Traced[float]:
    if rated_power_kw <= 0 or voltage_v <= 0:
        raise InvalidInputError("Power and voltage must be positive")
    if not 0 < efficiency <= 1 or not 0 < power_factor <= 1:
        raise InvalidInputError("Efficiency and power factor must be in (0, 1]")
    current = rated_power_kw * 1000 / (math.sqrt(3) * voltage_v * efficiency * power_factor)
    return Traced(
        value=current,
        unit="A",
        formula="In = Pn / (√3 · U · η · cos φ)",
        inputs=(
            ("Pn", f"{rated_power_kw} kW"),
            ("U", f"{voltage_v} V"),
            ("η", f"{efficiency}"),
            ("cos φ", f"{power_factor}"),
        ),
    )


def starting_voltage_dip(
    rated_current_a: float,
    starting_current_ratio: float,
    starting_power_factor: float,
    voltage_v: float,
    resistance_ohm: float,
    reactance_ohm: float,
    base_current_a: float = 0.0,
    base_power_factor: float = 1.0,
) -> Traced[float]:
    """Voltage dip (%) during a direct-on-line start.

    ``resistance_ohm`` and ``reactance_ohm``: per-phase impedance between the
    source and the point checked (supply, transformer, cables).
    """
    if rated_current_a <= 0 or voltage_v <= 0:
        raise InvalidInputError("Current and voltage must be positive")
    if starting_current_ratio < 1:
        raise InvalidInputError("Id/In is at least 1")
    for pf in (starting_power_factor, base_power_factor):
        if not 0 < pf <= 1:
            raise InvalidInputError("Power factors must be in (0, 1]")
    if resistance_ohm < 0 or reactance_ohm < 0 or base_current_a < 0:
        raise InvalidInputError("Impedances and base current must not be negative")

    def drop(current: float, pf: float) -> float:
        sin = math.sqrt(1 - pf * pf)
        return math.sqrt(3) * current * (resistance_ohm * pf + reactance_ohm * sin)

    starting = rated_current_a * starting_current_ratio
    volts = drop(starting, starting_power_factor) + drop(base_current_a, base_power_factor)
    return Traced(
        value=100 * volts / voltage_v,
        unit="%",
        formula="ΔU/U = √3 · Σ I · (R cos φ + X sin φ) / U",
        inputs=(
            ("Id", f"{starting:g} A"),
            ("cos φd", f"{starting_power_factor}"),
            ("R", f"{resistance_ohm} Ω"),
            ("X", f"{reactance_ohm} Ω"),
            ("other loads", f"{base_current_a} A at cos φ {base_power_factor}"),
        ),
    )
