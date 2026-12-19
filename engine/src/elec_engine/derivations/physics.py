"""First-principles formulas used to compute normative tables.

Each function cites where the relation is published. Constants are passed in,
never hard-coded here, so that each one can carry its own sources.
"""

from __future__ import annotations

import math
from decimal import ROUND_HALF_UP, Decimal

from elec_engine.core.errors import InvalidInputError


def temperature_correction(
    max_conductor_temperature_c: float,
    ambient_temperature_c: float,
    reference_ambient_c: float,
) -> float:
    """Ratio of current-carrying capacities at two ambient temperatures.

    From the steady-state heat balance I² · R · T_th = θc − θa (Neher & McGrath,
    AIEE Trans. vol. 76, 1957, pp. 752-772), with the conductor at its maximum
    temperature θc in both cases (so R is unchanged) and the same thermal
    resistance T_th: I(θa) / I(θref) = √((θc − θa) / (θc − θref)).
    """
    if ambient_temperature_c >= max_conductor_temperature_c:
        raise InvalidInputError("Ambient temperature must be below the conductor maximum")
    if reference_ambient_c >= max_conductor_temperature_c:
        raise InvalidInputError("Reference ambient must be below the conductor maximum")
    return math.sqrt(
        (max_conductor_temperature_c - ambient_temperature_c)
        / (max_conductor_temperature_c - reference_ambient_c)
    )


def adiabatic_k(
    volumetric_heat_capacity_j_per_k_mm3: float,
    reciprocal_temperature_coefficient_c: float,
    resistivity_20c_ohm_mm: float,
    initial_temperature_c: float,
    final_temperature_c: float,
) -> float:
    """Factor k of the adiabatic short-circuit relation I²·t = k²·S².

    k = √( Qc·(β + 20) / ρ20 · ln((β + θf) / (β + θi)) ), from integrating the
    heat balance of a conductor heated by a short circuit without heat loss.
    Published as the IEC 60949 / IEC 60364-5-54 formula on free pages such as
    myElectrical "Calculating Cable Fault Ratings".
    """
    if final_temperature_c <= initial_temperature_c:
        raise InvalidInputError("Final temperature must exceed initial temperature")
    beta = reciprocal_temperature_coefficient_c
    return math.sqrt(
        volumetric_heat_capacity_j_per_k_mm3
        * (beta + 20)
        / resistivity_20c_ohm_mm
        * math.log((beta + final_temperature_c) / (beta + initial_temperature_c))
    )


def round_half_up(value: float, decimals: int) -> float:
    """Round as published tables do (0.935 → 0.94), not banker's rounding."""
    quantum = Decimal(1).scaleb(-decimals)
    return float(Decimal(repr(value)).quantize(quantum, rounding=ROUND_HALF_UP))
