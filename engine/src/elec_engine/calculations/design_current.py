"""Design current of a circuit from its active power.

These are circuit-theory relations, not normative values, so they carry no
standard reference. Normative coefficients (diversity, utilisation, ...) are
applied by the standard modules on top of this result.
"""

from __future__ import annotations

import math
from enum import StrEnum

from elec_engine.core.citation import Traced
from elec_engine.core.errors import InvalidInputError


class SystemType(StrEnum):
    THREE_PHASE = "three_phase"
    SINGLE_PHASE = "single_phase"
    DC = "dc"


def design_current(
    active_power_w: float,
    voltage_v: float,
    system: SystemType,
    power_factor: float | None = None,
) -> Traced[float]:
    """Return the current drawn by a load of ``active_power_w``.

    ``voltage_v`` is line-to-line for three-phase, line-to-neutral (or line-to-line
    for a two-wire supply) for single-phase, and the supply voltage for DC.
    """
    if active_power_w <= 0:
        raise InvalidInputError("Active power must be positive")
    if voltage_v <= 0:
        raise InvalidInputError("Voltage must be positive")

    inputs: tuple[tuple[str, str], ...]
    if system is SystemType.DC:
        if power_factor is not None:
            raise InvalidInputError("A power factor does not apply to a DC circuit")
        current = active_power_w / voltage_v
        formula = "I = P / U"
        inputs = (("P", f"{active_power_w} W"), ("U", f"{voltage_v} V"))
    else:
        if power_factor is None or not 0 < power_factor <= 1:
            raise InvalidInputError("An AC circuit needs a power factor in ]0, 1]")
        if system is SystemType.THREE_PHASE:
            current = active_power_w / (math.sqrt(3) * voltage_v * power_factor)
            formula = "I = P / (√3 · U · cos φ)"
        else:
            current = active_power_w / (voltage_v * power_factor)
            formula = "I = P / (U · cos φ)"
        inputs = (
            ("P", f"{active_power_w} W"),
            ("U", f"{voltage_v} V"),
            ("cos φ", f"{power_factor}"),
        )

    return Traced(value=current, unit="A", formula=formula, inputs=inputs)
