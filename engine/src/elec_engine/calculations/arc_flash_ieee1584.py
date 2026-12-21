"""Arc flash in an enclosure or in open air by the IEEE 1584-2018 model.

Three-phase AC systems from 208 V to 15 kV. The model gives the arcing current
from the bolted fault current (Eq. 1, interpolated in voltage, Eq. 16-25), its
reduced value (Eq. 2), the incident energy at the working distance (Eq. 3-5)
and the arc flash boundary at 1.2 cal/cm² = 5.0 J/cm² (Eq. 6-10), corrected
by the enclosure size (Eq. 11-15).

Coefficients: see ``ieee1584_coefficients``. They come from free open-source
libraries cross-checked against each other and against the 144 000 reference
results of the IEEE calculation spreadsheet, not from the standard itself;
every result says so. The implementation reproduces those reference results
to 1e-5 (see the tests) and the worked example of Annex D.1.

The two arc durations are the engineer's data, read on the protective
device's curve at the arcing current and at the reduced arcing current: none
is assumed. Without the second, the reduced-current case (which can give the
larger energy when the device is slower) is reported as not checked.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import StrEnum

from elec_engine.calculations import ieee1584_coefficients as coef
from elec_engine.core.citation import Source, Traced
from elec_engine.core.errors import DisputedNormativeDataError, InvalidInputError

J_PER_CAL = 4.184
BOUNDARY_J_CM2 = 5.0  # 1.2 cal/cm², the onset of a second-degree burn
MAX_OPENING_MM = 1244.6
REFERENCE_VOLTAGES = (600, 2700, 14300)

SOURCES = (
    Source(
        "IEEE 1584-2018 model, coefficients from jgrimard/arc-flash-calculator (MIT)",
        "v1.0.2",
        "Tables 1, 3, 4, 5, 7",
        note="free open-source transcription, not the standard itself",
    ),
    Source(
        "IEEE 1584-2018 model, coefficients from sramharack/OpenArcs (MIT)",
        "arc_flash_studio",
        "Tables 1 to 5, 7",
        note="free open-source transcription, not the standard itself",
    ),
    Source(
        "IEEE 1584-2018 calculation spreadsheet, 144 000 reference results",
        "shipped with jgrimard/arc-flash-calculator",
        "cross-check of every coefficient used",
    ),
)
PROVENANCE = (
    "Coefficients from free open-source libraries (jgrimard/arc-flash-calculator, "
    "sramharack/OpenArcs), cross-checked, not taken from the IEEE 1584-2018 standard itself"
)


class Electrodes(StrEnum):
    """Electrode configuration of the arc (IEEE 1584-2018, 4.5)."""

    VCB = "VCB"  # vertical conductors in a box
    VCBB = "VCBB"  # vertical conductors terminated in a barrier, in a box
    HCB = "HCB"  # horizontal conductors in a box
    VOA = "VOA"  # vertical conductors in open air
    HOA = "HOA"  # horizontal conductors in open air


ENCLOSED = (Electrodes.VCB, Electrodes.VCBB, Electrodes.HCB)
# Table 6, constants A and B of Eq. 11 and 12.
ENCLOSURE_CONSTANTS = {Electrodes.VCB: (4, 20), Electrodes.VCBB: (10, 24), Electrodes.HCB: (10, 22)}


@dataclass(frozen=True, slots=True)
class Enclosure:
    """Inside dimensions of the enclosure (mm)."""

    width_mm: float
    height_mm: float
    depth_mm: float


@dataclass(frozen=True, slots=True)
class ArcFlashStudy:
    arcing_current: Traced[float]  # kA
    reduced_arcing_current: Traced[float]  # kA
    energy_at_arcing_current: Traced[float]  # cal/cm²
    energy_at_reduced_current: Traced[float] | None  # cal/cm²
    incident_energy: Traced[float]  # cal/cm², the larger of the two
    flash_boundary: Traced[float]  # mm, the larger of the two
    governing_case: str  # "arcing" or "reduced"
    enclosure_factor: float
    shallow_enclosure: bool
    unchecked: tuple[str, ...]
    provenance: str = PROVENANCE


def _check(
    voltage_kv: float,
    ibf: float,
    gap: float,
    distance: float,
    durations: tuple[float, ...],
    electrodes: Electrodes,
    enclosure: Enclosure | None,
) -> None:
    if not 0.208 <= voltage_kv <= 15:
        raise InvalidInputError("IEEE 1584-2018 covers 208 V to 15 kV, three-phase")
    low = voltage_kv <= 0.6
    i_min, i_max = (0.5, 106) if low else (0.2, 65)
    if not i_min <= ibf <= i_max:
        raise InvalidInputError(
            f"Bolted fault current outside the model's range at this voltage: {i_min} to {i_max} kA"
        )
    g_min, g_max = (6.35, 76.2) if low else (19.05, 254)
    if not g_min <= gap <= g_max:
        raise InvalidInputError(
            f"Gap between conductors outside the model's range at this voltage: "
            f"{g_min} to {g_max} mm"
        )
    if distance < 305:
        raise InvalidInputError("The model needs a working distance of at least 305 mm")
    if any(t <= 0 for t in durations):
        raise InvalidInputError("Arc durations must be positive")
    if electrodes is Electrodes.HOA:
        raise DisputedNormativeDataError(
            "HOA refused: the free sources disagree on its arcing current variation "
            "coefficient (Table 2, k6), so the reduced arcing current is not reliable"
        )
    if electrodes in ENCLOSED:
        if enclosure is None:
            raise InvalidInputError("An arc in an enclosure needs the enclosure's dimensions")
        if min(enclosure.width_mm, enclosure.height_mm, enclosure.depth_mm) <= 0:
            raise InvalidInputError("Enclosure dimensions must be positive")


def _poly(k: tuple[float, ...], x: float) -> float:
    """k[0]·x^(n-1) + … + k[n-1]."""
    total = 0.0
    for value in k:
        total = total * x + value
    return total


def _arcing_current_at(ref: int, electrodes: Electrodes, ibf: float, gap: float) -> float:
    k = coef.ARCING_CURRENT[electrodes.value][ref]
    lg = math.log10
    return 10 ** (k[0] + k[1] * lg(ibf) + k[2] * lg(gap)) * _poly(k[3:10], ibf)


def _interpolate(voc: float, x600: float, x2700: float, x14300: float) -> float:
    """Eq. 16 to 21: linear in voltage between the reference values."""
    x1 = (x2700 - x600) / 2.1 * (voc - 2.7) + x2700
    x2 = (x14300 - x2700) / 11.6 * (voc - 14.3) + x14300
    if voc > 2.7:
        return x2
    return x1 * (2.7 - voc) / 2.1 + x2 * (voc - 0.6) / 2.1


def _enclosure_factor(
    voc: float, electrodes: Electrodes, enclosure: Enclosure | None
) -> tuple[float, bool]:
    """Eq. 11 to 15: correction factor and whether the enclosure is shallow."""
    if electrodes not in ENCLOSED or enclosure is None:
        return 1.0, False
    w, h, d = enclosure.width_mm, enclosure.height_mm, enclosure.depth_mm
    shallow = voc < 0.6 and w < 508 and h < 508 and d <= 203.2
    a, b = ENCLOSURE_CONSTANTS[electrodes]

    def equivalent(x: float, is_height: bool) -> float:  # inches
        if x < 508:
            return x / 25.4 if shallow else 20.0
        if x <= 660.4:
            return x / 25.4
        x = min(x, MAX_OPENING_MM)
        if is_height and electrodes is Electrodes.VCB:
            return x / 25.4
        return (660.4 + (x - 660.4) * (voc + a) / b) / 25.4

    ees = (equivalent(w, False) + equivalent(h, True)) / 2
    table = coef.ENCLOSURE_SHALLOW if shallow else coef.ENCLOSURE_TYPICAL
    value = _poly(table[electrodes.value], ees)
    return (1 / value if shallow else value), shallow


def _exponent(
    ref: int,
    electrodes: Electrodes,
    ibf: float,
    gap: float,
    i_ref: float,
    i_final: float,
    cf: float,
) -> tuple[float, float]:
    """Common part of Eq. 3-10, and k12 (the distance exponent)."""
    k = coef.INCIDENT_ENERGY[ref][electrodes.value]
    lg = math.log10
    den = _poly(k[3:10], ibf) * ibf
    value = (
        k[0]
        + k[1] * lg(gap)
        + k[2] * i_ref / den
        + k[10] * lg(ibf)
        + k[12] * lg(i_final)
        + lg(1 / cf)
    )
    return value, k[11]


def _energy_and_boundary(
    voc: float,
    electrodes: Electrodes,
    ibf: float,
    gap: float,
    distance: float,
    duration_ms: float,
    cf: float,
    factor: float,
) -> tuple[float, float, float]:
    """Arcing current (kA), energy (J/cm²), boundary (mm); ``factor`` = 1 - 0.5·VarCf
    for the reduced-current case, 1 otherwise."""
    lg = math.log10
    i_ref = {v: _arcing_current_at(v, electrodes, ibf, gap) for v in REFERENCE_VOLTAGES}

    def energy(s: float, k12: float) -> float:
        return 12.552 / 50 * duration_ms * 10 ** (s + k12 * lg(distance))

    def boundary(s: float, k12: float) -> float:
        return float(10 ** ((s - lg(20 / duration_ms)) / -k12))

    if voc <= 0.6:  # Eq. 25, then Eq. 3 and 6 with Iarc_600 and the final Iarc
        i600 = i_ref[600]
        arcing = 1 / math.sqrt(
            (0.6 / voc) ** 2 * (1 / i600**2 - (0.6**2 - voc**2) / (0.6**2 * ibf**2))
        )
        arcing *= factor
        s, k12 = _exponent(600, electrodes, ibf, gap, i600, arcing, cf)
        return arcing, energy(s, k12), boundary(s, k12)
    reduced = {v: i * factor for v, i in i_ref.items()}
    energies, boundaries = [], []
    for v in REFERENCE_VOLTAGES:
        s, k12 = _exponent(v, electrodes, ibf, gap, reduced[v], reduced[v], cf)
        energies.append(energy(s, k12))
        boundaries.append(boundary(s, k12))
    arcing = _interpolate(voc, *(reduced[v] for v in REFERENCE_VOLTAGES))
    return arcing, _interpolate(voc, *energies), _interpolate(voc, *boundaries)


def ieee1584_arc_flash(
    voltage_v: float,
    bolted_fault_ka: float,
    gap_mm: float,
    working_distance_mm: float,
    electrodes: Electrodes,
    arc_duration_ms: float,
    reduced_arc_duration_ms: float | None = None,
    enclosure: Enclosure | None = None,
) -> ArcFlashStudy:
    """Arcing currents, incident energy (cal/cm²) and arc flash boundary (mm).

    ``arc_duration_ms`` is the protective device's clearing time at the arcing
    current, ``reduced_arc_duration_ms`` the time at the reduced arcing current.
    """
    voc = voltage_v / 1000
    durations = (arc_duration_ms,) + (
        () if reduced_arc_duration_ms is None else (reduced_arc_duration_ms,)
    )
    _check(voc, bolted_fault_ka, gap_mm, working_distance_mm, durations, electrodes, enclosure)
    variation = coef.VARIATION[electrodes.value]
    if variation is None:  # pragma: no cover - HOA is refused by _check
        raise DisputedNormativeDataError(f"{electrodes} variation coefficients are disputed")
    var_cf = _poly(variation, voc)
    reduction = 1 - 0.5 * var_cf
    cf, shallow = _enclosure_factor(voc, electrodes, enclosure)
    args = (voc, electrodes, bolted_fault_ka, gap_mm, working_distance_mm)
    iarc, e_max, afb_max = _energy_and_boundary(*args, arc_duration_ms, cf, 1.0)
    iarc_min, e_min, afb_min = _energy_and_boundary(
        *args, reduced_arc_duration_ms or arc_duration_ms, cf, reduction
    )
    inputs = (
        ("Voc", f"{voc:g} kV"),
        ("Ibf", f"{bolted_fault_ka:g} kA"),
        ("G", f"{gap_mm:g} mm"),
        ("D", f"{working_distance_mm:g} mm"),
        ("electrodes", electrodes.value),
        ("CF", f"{cf:.4f}" + (" (shallow enclosure)" if shallow else "")),
    )

    def traced(
        value: float, unit: str, formula: str, extra: tuple[tuple[str, str], ...]
    ) -> Traced[float]:
        return Traced(value, unit, formula, SOURCES, inputs + extra + (("note", PROVENANCE),))

    at_arcing = traced(
        e_max / J_PER_CAL,
        "cal/cm²",
        "IEEE 1584-2018 Eq. 3-5 at Iarc, interpolated in voltage",
        (("T", f"{arc_duration_ms:g} ms"), ("E", f"{e_max:.3f} J/cm²")),
    )
    at_reduced = None
    unchecked: list[str] = []
    if reduced_arc_duration_ms is None:
        unchecked.append(
            "reduced arcing current case: give the device's clearing time at "
            f"Iarc,min = {iarc_min:.3f} kA (it can give the larger energy)"
        )
    else:
        at_reduced = traced(
            e_min / J_PER_CAL,
            "cal/cm²",
            "IEEE 1584-2018 Eq. 3-5 at Iarc,min = Iarc·(1 - 0.5·VarCf)",
            (("T", f"{reduced_arc_duration_ms:g} ms"), ("E", f"{e_min:.3f} J/cm²")),
        )
    reduced_governs = at_reduced is not None and e_min > e_max
    energy = at_reduced if reduced_governs and at_reduced is not None else at_arcing
    reduced_boundary = at_reduced is not None and afb_min > afb_max
    afb = afb_min if reduced_boundary else afb_max
    if max(arc_duration_ms, reduced_arc_duration_ms or 0) > 2000:
        unchecked.append(
            "arc duration above 2 s: check whether the worker can move away sooner "
            "(IEEE 1584-2018, 6.9.1)"
        )
    unchecked.append(
        "electrode configuration, gap and enclosure dimensions are the engineer's "
        "choice for the equipment studied"
    )
    return ArcFlashStudy(
        arcing_current=traced(
            iarc, "kA", "IEEE 1584-2018 Eq. 1, interpolated in voltage (Eq. 16-25)", ()
        ),
        reduced_arcing_current=traced(
            iarc_min,
            "kA",
            "Iarc,min = Iarc·(1 - 0.5·VarCf), Eq. 2",
            (("VarCf", f"{var_cf:.5f}"),),
        ),
        energy_at_arcing_current=at_arcing,
        energy_at_reduced_current=at_reduced,
        incident_energy=energy,
        flash_boundary=traced(
            afb,
            "mm",
            "IEEE 1584-2018 Eq. 6-10, boundary at 1.2 cal/cm² (5.0 J/cm²)",
            (("case", "reduced current" if reduced_boundary else "arcing current"),),
        ),
        governing_case="reduced" if reduced_governs else "arcing",
        enclosure_factor=cf,
        shallow_enclosure=shallow,
        unchecked=tuple(unchecked),
    )
