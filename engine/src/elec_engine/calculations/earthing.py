"""Earth electrode resistance in uniform soil.

Single vertical rod (H. B. Dwight, AIEE Transactions, December 1936):

    R = ρ / (2π L) · (ln(4 L / a) − 1),   L rod length, a rod radius (m), ρ in Ω·m

Free sources giving the same formula: FHWA, Traffic Detector Handbook, 3rd
edition (FHWA-HRT-06-139), Appendix N §3.1; EEPower, "How to improve
resistance to ground" (attributing it to Dwight, 1936).

The soil resistivity is the designer's measured value (Wenner method): the
engine assumes no typical value. Several rods, horizontal conductors and
meshes are not covered yet (their formulas have only one free source here).
"""

from __future__ import annotations

import math

from elec_engine.core.citation import Source, Traced
from elec_engine.core.errors import InvalidInputError

SOURCES = (
    Source(
        "FHWA, Traffic Detector Handbook, 3rd edition",
        "FHWA-HRT-06-139, 2006",
        "Appendix N, §3.1 (single ground rod)",
    ),
    Source(
        "EEPower, How to improve resistance to ground",
        "online",
        "single-rod formula, H. B. Dwight, AIEE Transactions, 1936",
    ),
)


def rod_resistance(
    soil_resistivity_ohm_m: float, rod_length_m: float, rod_diameter_m: float
) -> Traced[float]:
    if min(soil_resistivity_ohm_m, rod_length_m, rod_diameter_m) <= 0:
        raise InvalidInputError("Resistivity, length and diameter must be positive")
    radius = rod_diameter_m / 2
    if rod_length_m < 20 * radius:
        raise InvalidInputError("The formula holds for slender rods (length ≫ radius)")
    value = (
        soil_resistivity_ohm_m
        / (2 * math.pi * rod_length_m)
        * (math.log(4 * rod_length_m / radius) - 1)
    )
    return Traced(
        value=value,
        unit="Ω",
        formula="R = ρ / (2π L) · (ln(4L/a) − 1)",
        sources=SOURCES,
        inputs=(
            ("ρ", f"{soil_resistivity_ohm_m} Ω·m"),
            ("L", f"{rod_length_m} m"),
            ("a", f"{radius} m"),
        ),
    )
