"""Protection against indirect contact in TN systems: maximum protected length
by the conventional method.

    Lmax = 0.8 · U0 · Sph / (ρ · (1 + m) · Ia),   m = Sph / SPE

The method assumes the voltage at the origin of the circuit stays at 80 % of
U0 or more during the fault, and neglects reactance up to 120 mm²; above, the
resistance is increased by 15 % (150 mm²), 20 % (185 mm²) and 25 % (240 mm²).
Source: Schneider Electric, Electrical Installation Guide, "TN system -
Earth-fault current calculation" (conventional method, Figures F23 to F28),
which also takes ρ = 0.023 Ω·mm²/m for copper (UTE C 15-105, ρ1). Second
source: Hager, technical guide, chapter K (tables I3, I5 to I7), with the same
formula, ρ = 0.023 (copper) and 0.037 (aluminium), and the same lengths.

Ia is the current that trips the device instantaneously:

* circuit-breakers to IEC 60898-1: the upper limit of the instantaneous band,
  B 5·In, C 10·In, D 20·In. Both sources tabulate B and C this way. For curve
  D, Hager's tables follow 20·In (although its text says 14·In) while the
  Schneider tables imply about 14·In; 20·In, the band's upper limit and the
  safer value, is kept;
* industrial circuit-breakers to IEC 60947-2: the magnetic setting plus its
  20 % tolerance, Ia = 1.2 · Im (same guide).

Fuses need their time-current curves, not covered here.
"""

from __future__ import annotations

import math
from enum import StrEnum

from elec_engine.core.citation import Source, Traced
from elec_engine.core.errors import InvalidInputError

RHO_COPPER = 0.023  # Ω·mm²/m, ρ1 of the conventional method (guide above)
# Aluminium: 0.037, stated by Hager; Schneider's factor 0.63 (Fig. F24)
# implies ρ ≈ 0.0365. 0.037 is also the safer (shorter) value.
RHO_ALUMINIUM = 0.037
RHO = {"copper": RHO_COPPER, "aluminium": RHO_ALUMINIUM}
LARGE_SECTION_FACTOR = {150: 1.15, 185: 1.20, 240: 1.25}
TN_SOURCES = (
    Source(
        "Schneider Electric, Electrical Installation Guide",
        "wiki edition",
        "TN system - Earth-fault current calculation, conventional method (Fig. F23 to F28)",
    ),
    Source("Hager, technical guide", "online", "chapter K, tables I3 and I5 to I7"),
)


class Curve(StrEnum):
    B = "B"
    C = "C"
    D = "D"


CURVE_MULTIPLE = {Curve.B: 5, Curve.C: 10, Curve.D: 20}


def trip_current_iec_60898(curve: Curve, rated_current_a: float) -> float:
    if rated_current_a <= 0:
        raise InvalidInputError("Rated current must be positive")
    return CURVE_MULTIPLE[curve] * rated_current_a


def trip_current_iec_60947(magnetic_setting_a: float) -> float:
    if magnetic_setting_a <= 0:
        raise InvalidInputError("Magnetic setting must be positive")
    return 1.2 * magnetic_setting_a


def tn_max_length(
    phase_section_mm2: float,
    pe_section_mm2: float,
    trip_current_a: float,
    conductor_material: str = "copper",
    u0_v: float = 230.0,
    parallel_phase_conductors: int = 1,
) -> Traced[float]:
    """Maximum length (m) of a TN circuit protected by instantaneous tripping.

    ``phase_section_mm2`` is one conductor's section; with parallel phase
    conductors the phase section is n · Sph. ``pe_section_mm2`` is the total
    protective conductor section.
    """
    if parallel_phase_conductors < 1:
        raise InvalidInputError("At least one phase conductor")
    if min(phase_section_mm2, pe_section_mm2, trip_current_a, u0_v) <= 0:
        raise InvalidInputError("Sections, trip current and U0 must be positive")
    if conductor_material not in RHO:
        raise InvalidInputError(f"Unknown conductor material {conductor_material!r}")
    if phase_section_mm2 > 240:
        raise InvalidInputError("The conventional method is not given above 240 mm²")
    rho = RHO[conductor_material]
    total_phase = phase_section_mm2 * parallel_phase_conductors
    m = total_phase / pe_section_mm2
    factor = 1.0
    for section, increase in LARGE_SECTION_FACTOR.items():
        if phase_section_mm2 >= section:
            factor = increase
    length = 0.8 * u0_v * total_phase / (rho * factor * (1 + m) * trip_current_a)
    return Traced(
        value=length,
        unit="m",
        formula="Lmax = 0.8 · U0 · Sph / (ρ · k_R · (1 + m) · Ia)",
        sources=TN_SOURCES,
        inputs=(
            ("U0", f"{u0_v} V"),
            ("Sph", f"{parallel_phase_conductors} × {phase_section_mm2} mm²"),
            ("SPE", f"{pe_section_mm2} mm²"),
            ("m", f"{m:g}"),
            ("ρ", f"{rho} Ω·mm²/m"),
            ("k_R", f"{factor:g}"),
            ("Ia", f"{trip_current_a} A"),
        ),
    )


def protected(length_m: float, max_length: Traced[float]) -> bool:
    if length_m < 0 or math.isnan(length_m):
        raise InvalidInputError("Length must be a positive number")
    return length_m <= max_length.value


def it_max_length(
    phase_section_mm2: float,
    pe_section_mm2: float,
    trip_current_a: float,
    distributed_neutral: bool,
    neutral_section_mm2: float | None = None,
    conductor_material: str = "copper",
    u0_v: float = 230.0,
) -> Traced[float]:
    """Maximum length (m) protected on a second fault in an IT system.

    Conventional method, the two faults assumed on two circuits of the same
    section and length, so each circuit takes half the loop:

    * neutral not distributed: Lmax = 0.8 · √3 · U0 · Sph / (2 · ρ · k_R · (1 + m) · Ia);
    * neutral distributed: Lmax = 0.8 · U0 · S1 / (2 · ρ · k_R · (1 + m) · Ia),
      S1 the neutral section; m = Sph / SPE in both cases. With a reduced
      neutral this is more conservative than the loop of the actual
      conductors, and it is the guide's own convention.

    Sources: Schneider Electric, Electrical Installation Guide, "IT system -
    Implementation of protections" (Fig. F39 formulas; Fig. F40 factors on the
    TN tables, 0.86 without and 0.50 with neutral for m = 1), and Schneider
    Electric, Cahier Technique 178, section 3.2 (same formulas: factor 2 for
    the two circuits, √3 · U0 without neutral). Both come from one publisher;
    the formulas also follow from the fault loop through two circuits.
    """
    if neutral_section_mm2 is not None and not distributed_neutral:
        raise InvalidInputError("A neutral section applies only when the neutral is distributed")
    section = (
        (neutral_section_mm2 or phase_section_mm2) if distributed_neutral else phase_section_mm2
    )
    if section > phase_section_mm2:
        raise InvalidInputError("The neutral cannot be larger than the phase here")
    tn = tn_max_length(phase_section_mm2, pe_section_mm2, trip_current_a, conductor_material, u0_v)
    k_r = float(dict(tn.inputs)["k_R"])
    rho = RHO[conductor_material]
    m = phase_section_mm2 / pe_section_mm2
    voltage = u0_v if distributed_neutral else math.sqrt(3) * u0_v
    length = 0.8 * voltage * section / (2 * rho * k_r * (1 + m) * trip_current_a)
    return Traced(
        value=length,
        unit="m",
        formula=(
            "Lmax = 0.8 · U0 · S1 / (2 · ρ · k_R · (1 + m) · Ia)"
            if distributed_neutral
            else "Lmax = 0.8 · √3 · U0 · Sph / (2 · ρ · k_R · (1 + m) · Ia)"
        ),
        inputs=(
            ("U0", f"{u0_v} V"),
            ("S", f"{section} mm²"),
            ("SPE", f"{pe_section_mm2} mm²"),
            ("m", f"{m:g}"),
            ("ρ", f"{rho} Ω·mm²/m"),
            ("k_R", f"{k_r:g}"),
            ("Ia", f"{trip_current_a} A"),
        ),
    )


# Short-circuit protection at the far end of a circuit (phase faults). ABB's
# handbook takes the conductor at 1.5 · ρ20 with ρ20 = 0.018 (copper); the
# Schneider guide takes ρ = 0.023 (1.25 · ρ20). The two agree on the method
# and differ on the temperature allowance: the safer, ABB's, is kept. For
# aluminium, ρ20 = 0.0288 (ρ1 / 1.25 of the cross-checked Annex G table) is
# the higher of the values found, so the safer.
SC_RHO20 = {"copper": 0.018, "aluminium": 0.0288}
SC_HEATING_FACTOR = 1.5
SC_SOURCES = (
    Source(
        "ABB, Electrical installation handbook, Electrical devices",
        "1SDC010001D0202, 6th edition",
        "chapter 2.4, Protection against short-circuit: Ikmin formulas (2.1) and (2.2), "
        "Ikmin > 1.2 · I3 (3), Table 3",
    ),
    Source(
        "Schneider Electric, Electrical Installation Guide",
        "wiki edition",
        "Calculation of minimum levels of short-circuit current (0.8 U = Isc · Zd, "
        "Im + 20 %, phase-to-neutral fault when the neutral is distributed)",
    ),
)


def short_circuit_max_length(
    phase_section_mm2: float,
    trip_current_a: float,
    conductor_material: str = "copper",
    u0_v: float = 230.0,
    neutral_section_mm2: float | None = None,
) -> Traced[float]:
    """Longest circuit whose minimum short-circuit current still trips the
    instantaneous release: Ikmin ≥ Ia, Ia with its tolerance included.

    The neutral is taken as distributed, which is the lower current (a
    phase-to-neutral fault at the end of the circuit, voltage U0):

        Lmax = 0.8 · U0 · Sph / (1.5 · ρ20 · k_R · (1 + m) · Ia),  m = Sph / SN

    with 80 % of the voltage left at the origin during the fault and the
    large-section factor k_R of the conventional method.
    """
    if min(phase_section_mm2, trip_current_a, u0_v) <= 0:
        raise InvalidInputError("Section, trip current and U0 must be positive")
    if conductor_material not in SC_RHO20:
        raise InvalidInputError(f"Unknown conductor material {conductor_material!r}")
    if phase_section_mm2 > 240:
        raise InvalidInputError("The conventional method is not given above 240 mm²")
    neutral = neutral_section_mm2 or phase_section_mm2
    if neutral <= 0 or neutral > phase_section_mm2:
        raise InvalidInputError("The neutral section must be positive and not above the phase")
    m = phase_section_mm2 / neutral
    k_r = 1.0
    for section, increase in LARGE_SECTION_FACTOR.items():
        if phase_section_mm2 >= section:
            k_r = increase
    rho = SC_HEATING_FACTOR * SC_RHO20[conductor_material]
    length = 0.8 * u0_v * phase_section_mm2 / (rho * k_r * (1 + m) * trip_current_a)
    return Traced(
        value=length,
        unit="m",
        formula="Lmax = 0.8 · U0 · Sph / (1.5 · ρ20 · k_R · (1 + m) · Ia)",
        sources=SC_SOURCES,
        inputs=(
            ("U0", f"{u0_v} V"),
            ("Sph", f"{phase_section_mm2} mm²"),
            ("m", f"{m:g}"),
            ("ρ20", f"{SC_RHO20[conductor_material]} Ω·mm²/m"),
            ("k_R", f"{k_r:g}"),
            ("Ia", f"{trip_current_a} A"),
        ),
    )


TT_TOUCH_VOLTAGE_V = 50.0


SPECIAL_LOCATION_TOUCH_VOLTAGE_V = 25.0


def tt_max_earth_resistance(
    rcd_rated_residual_current_a: float, special_location: bool = False
) -> Traced[float]:
    """Highest resistance of the exposed-parts earth electrode and protective
    conductor in a TT system protected by an RCD: RA ≤ UL / IΔn, UL = 50 V,
    or 25 V for temporary supplies and agricultural or horticultural premises.

    Sources: Schneider Electric, Electrical Installation Guide, "TT system -
    Principle" (IΔn ≤ 50 / RA, 25 V for those locations); ABB, RCD technical
    guide (2015), "Protection with RCDs, TT system" (same condition and
    exception).
    """
    if rcd_rated_residual_current_a <= 0:
        raise InvalidInputError("IΔn must be positive")
    limit = SPECIAL_LOCATION_TOUCH_VOLTAGE_V if special_location else TT_TOUCH_VOLTAGE_V
    return Traced(
        value=limit / rcd_rated_residual_current_a,
        unit="Ω",
        formula="RA ≤ UL / IΔn",
        inputs=(("IΔn", f"{rcd_rated_residual_current_a} A"), ("UL", f"{limit:g} V")),
    )
