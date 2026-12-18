"""Unit systems and exact conversions between metric and imperial units.

Only definitional conversion factors live here. Normative values never do.
"""

from __future__ import annotations

import math
from enum import StrEnum

FOOT_M = 0.3048
"""1 ft = 0.3048 m exactly (international yard and pound agreement, 1959)."""

CIRCULAR_MIL_MM2 = math.pi / 4 * 0.0254**2
"""1 circular mil = area of a circle of 1 mil (0.0254 mm) diameter, in mm²."""


class UnitSystem(StrEnum):
    METRIC = "metric"
    IMPERIAL = "imperial"


def feet_to_metres(feet: float) -> float:
    return feet * FOOT_M


def metres_to_feet(metres: float) -> float:
    return metres / FOOT_M


def kcmil_to_mm2(kcmil: float) -> float:
    return kcmil * 1000 * CIRCULAR_MIL_MM2


def mm2_to_kcmil(mm2: float) -> float:
    return mm2 / (1000 * CIRCULAR_MIL_MM2)


def awg_diameter_mm(gauge: int) -> float:
    """Diameter of a solid conductor of the given AWG number (ASTM B258 definition).

    Gauges 0, 00, 000 and 0000 are passed as 0, -1, -2 and -3.
    """
    if not -3 <= gauge <= 40:
        raise ValueError("AWG gauge must be between -3 (4/0) and 40")
    return float(0.127 * 92 ** ((36 - gauge) / 39))


def awg_area_mm2(gauge: int) -> float:
    diameter = awg_diameter_mm(gauge)
    return math.pi / 4 * diameter**2
