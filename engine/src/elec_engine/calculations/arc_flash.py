"""Arc-flash incident energy by the Lee method (theoretical maximum power).

    E = 5.12 · 10⁵ · V · Ibf · t / D²   [cal/cm²],  V in kV, Ibf in kA (bolted,
    three-phase, symmetrical), t in s, D in mm  (= 2.142 · 10⁶ … in J/cm²)

Sources: ABB, "Arc flash hazard analysis and mitigation" (Lee equation, Eq. 9,
cal/cm²); DEV Community, "Applying the Lee method" (same constant, but labelled
J/cm²). The two disagree on the unit by a factor 4.184; the cal/cm² reading,
which gives the larger (safer) energy, is kept.

Scope, from OSHA 29 CFR 1926 Subpart V, Appendix E, Table 3: the Lee method
is acceptable for arcs in open air up to 15 kV (conservative from 601 V), and
NOT for three-phase arcs in an enclosure, nor above 15 kV. Enclosed arcs
need IEEE 1584-2018, whose coefficients have not been cross-checked from two
free sources: such cases are refused here rather than estimated.
"""

from __future__ import annotations

import math

from elec_engine.core.citation import Source, Traced
from elec_engine.core.errors import InvalidInputError

LEE_CONSTANT_CAL = 5.12e5
CAL_TO_J = 4.184

SOURCES = (
    Source("ABB, Arc flash hazard analysis and mitigation", "white paper", "Eq. 9 and 11"),
    Source(
        "OSHA, 29 CFR 1926 Subpart V, Appendix E",
        "online",
        "Table 3, methods and their range of use",
    ),
)


def _check(voltage_v: float, bolted_fault_ka: float, arcing_time_s: float, enclosed: bool) -> None:
    if voltage_v <= 0 or bolted_fault_ka <= 0 or arcing_time_s <= 0:
        raise InvalidInputError("Voltage, fault current and arcing time must be positive")
    if enclosed:
        raise InvalidInputError(
            "Arcs in an enclosure need IEEE 1584-2018, not covered: the Lee method is not "
            "acceptable there (OSHA 1926 Subpart V, App. E, Table 3)"
        )
    if voltage_v > 15_000:
        raise InvalidInputError("Above 15 kV the Lee method is unrealistically conservative")


def lee_incident_energy(
    voltage_v: float,
    bolted_fault_ka: float,
    arcing_time_s: float,
    working_distance_mm: float,
    enclosed: bool,
) -> Traced[float]:
    """Incident energy (cal/cm²) at the working distance, arc in open air."""
    _check(voltage_v, bolted_fault_ka, arcing_time_s, enclosed)
    if working_distance_mm <= 0:
        raise InvalidInputError("Working distance must be positive")
    energy = (
        LEE_CONSTANT_CAL
        * voltage_v
        / 1000
        * bolted_fault_ka
        * arcing_time_s
        / working_distance_mm**2
    )
    return Traced(
        value=energy,
        unit="cal/cm²",
        formula="E = 5.12e5 · V · Ibf · t / D²",
        sources=SOURCES,
        inputs=(
            ("V", f"{voltage_v / 1000:g} kV"),
            ("Ibf", f"{bolted_fault_ka} kA"),
            ("t", f"{arcing_time_s} s"),
            ("D", f"{working_distance_mm} mm"),
            ("E", f"{energy * CAL_TO_J:.2f} J/cm²"),
        ),
    )


def lee_flash_boundary(
    voltage_v: float,
    bolted_fault_ka: float,
    arcing_time_s: float,
    boundary_energy_cal_cm2: float,
    enclosed: bool,
) -> Traced[float]:
    """Distance (mm) at which the energy falls to ``boundary_energy_cal_cm2``."""
    _check(voltage_v, bolted_fault_ka, arcing_time_s, enclosed)
    if boundary_energy_cal_cm2 <= 0:
        raise InvalidInputError("The boundary energy must be positive")
    distance = math.sqrt(
        LEE_CONSTANT_CAL
        * voltage_v
        / 1000
        * bolted_fault_ka
        * arcing_time_s
        / boundary_energy_cal_cm2
    )
    return Traced(
        value=distance,
        unit="mm",
        formula="DB = √(5.12e5 · V · Ibf · t / EB)",
        sources=SOURCES,
        inputs=(("EB", f"{boundary_energy_cal_cm2} cal/cm²"),),
    )
