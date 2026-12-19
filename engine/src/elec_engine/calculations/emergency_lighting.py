"""Emergency (safety) lighting: requirement sets and point-by-point illuminance.

Requirement sets, each value confirmed by two free sources:

* EN 1838 (Europe; also ISO 30061 and BS 5266-1 practice). Tridonic, technical
  information "EN 1838 Emergency lighting" (01-2020); Thorn Lighting handbook,
  emergency lighting page; Eaton, "Regulations for emergency lighting"
  (EN 1838:2013, open areas and high-risk task areas).
  - escape route up to 2 m wide: at least 1 lx on the centre line, 0.5 lx over
    the central band (half the width), max/min ≤ 40;
  - open (anti-panic) area: at least 0.5 lx on the floor, a 0.5 m border
    excluded, max/min ≤ 40;
  - high-risk task area: at least 10 % of the task's maintained illuminance and
    not less than 15 lx, max/min ≤ 10;
  - response: 50 % in 5 s and 100 % in 60 s (high risk: 100 % in 0.5 s); Ra ≥ 40.
  The minimum duration (1 h in EN 1838, often 3 h by national rule) is stated by
  one source only here: the required duration is an input.

* NFPA 101 §7.9.2 (United States; IBC 1008.3 has the same values). Consulting-
  Specifying Engineer, "Emergency lighting: what's required and how it's
  designed" (NFPA 101-2015); Signify (Bodine), "Code requirements".
  - initial: average ≥ 1 fc (10.76 lx), minimum ≥ 0.1 fc, max/min ≤ 40;
  - end of the 1.5 h duration: average ≥ 0.6 fc, minimum ≥ 0.06 fc.
  A third page (University of Colorado, NFPA 101-2009) gives 0.6 fc for the
  end-of-duration minimum, which would equal the average: read as a slip, but
  noted in the documentation.

* France, ERP (arrêté du 19 novembre 2001 amending the EC articles of the
  règlement de sécurité; NF C 71-800/801). electrotoile.eu, "Réglementation
  BAES"; Anitec, "Éclairage de sécurité et BAES : ce qu'il faut connaître".
  - evacuation: luminaires of at least 45 lm, at most 15 m apart along the
    routes;
  - ambiance (anti-panic): at least 5 lm per m² of floor, at least two
    luminaires per room, spacing at most 4 × mounting height;
  - rated duration at least 1 h.

Point-by-point illuminance on the floor below a luminaire (inverse-square and
cosine laws, a point source): E = I(θ) · cos³θ / h², cos θ = h / √(h² + d²).
Sources: Cornell University, DEA 3500 lecture notes (cosine cubed law); Iwasaki
Electric, Lighting Course, point-by-point method.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from elec_engine.core.citation import Source, Traced
from elec_engine.core.errors import InvalidInputError

FC_TO_LUX = 10.763910417  # 1 lm/ft² = 1 / 0.3048² lm/m²

EN_1838_SOURCES = (
    Source("Tridonic, technical information", "01-2020", "EN 1838 Emergency lighting"),
    Source("Thorn Lighting, lighting handbook", "online", "Emergency lighting requirements"),
    Source("Eaton", "EN 1838:2013", "Regulations for emergency lighting"),
)
NFPA_101_SOURCES = (
    Source(
        "Consulting-Specifying Engineer",
        "NFPA 101-2015",
        "Emergency lighting: what's required and how it's designed",
        "§7.9.2",
    ),
    Source("Signify (Bodine)", "online", "Code requirements", "NFPA 101 §7.9.2.1"),
)
FR_ERP_SOURCES = (
    Source("electrotoile.eu", "online", "Réglementation BAES"),
    Source("Anitec", "2017", "Éclairage de sécurité et BAES : ce qu'il faut connaître"),
)
PHOTOMETRY_SOURCES = (
    Source(
        "Cornell University, DEA 3500 lecture notes",
        "online",
        "Ambient Environment: Lighting and Color",
        "cosine cubed law, E = I cos³θ / h²",
    ),
    Source(
        "Iwasaki Electric, Lighting Course",
        "online",
        "Point-by-point illuminance calculation",
        "horizontal illuminance I / h² · cos³θ",
    ),
)


@dataclass(frozen=True, slots=True)
class Luminaire:
    """A point source at (x, y) and mounting height h above the floor, with a
    rotationally symmetric intensity distribution given as (angle °, cd) pairs from
    nadir, ascending (linear interpolation between them)."""

    x_m: float
    y_m: float
    height_m: float
    intensity_cd: tuple[tuple[float, float], ...]


def _intensity(luminaire: Luminaire, angle_deg: float) -> float:
    table = luminaire.intensity_cd
    if not table or table[0][0] != 0:
        raise InvalidInputError("The intensity table starts at 0° (nadir)")
    if any(b[0] <= a[0] for a, b in zip(table, table[1:], strict=False)):
        raise InvalidInputError("Intensity angles must be strictly ascending")
    if angle_deg > table[-1][0]:
        raise InvalidInputError(
            f"Point at {angle_deg:.1f}° from nadir, beyond the intensity table ({table[-1][0]:g}°)"
        )
    for (a0, i0), (a1, i1) in zip(table, table[1:], strict=False):
        if a0 <= angle_deg <= a1:
            return i0 + (i1 - i0) * (angle_deg - a0) / (a1 - a0)
    return table[0][1]


def point_illuminance(luminaires: Sequence[Luminaire], x_m: float, y_m: float) -> Traced[float]:
    """Horizontal illuminance on the floor at (x, y), direct light only (no
    reflections, as EN 1838 and NFPA practice require for design)."""
    if not luminaires:
        raise InvalidInputError("At least one luminaire")
    total = 0.0
    for lum in luminaires:
        if lum.height_m <= 0:
            raise InvalidInputError("Mounting height must be positive")
        d = math.hypot(x_m - lum.x_m, y_m - lum.y_m)
        theta = math.atan2(d, lum.height_m)
        total += _intensity(lum, math.degrees(theta)) * math.cos(theta) ** 3 / lum.height_m**2
    return Traced(
        value=total,
        unit="lx",
        formula="E = Σ I(θ) · cos³θ / h²",
        sources=PHOTOMETRY_SOURCES,
        inputs=(("luminaires", str(len(luminaires))), ("point", f"({x_m:g}, {y_m:g}) m")),
    )


@dataclass(frozen=True, slots=True)
class LightingCheck:
    minimum_lx: float
    maximum_lx: float
    average_lx: float
    requirements: tuple[tuple[str, bool], ...]
    compliant: bool
    sources: tuple[Source, ...]


def _stats(values: Sequence[float]) -> tuple[float, float, float]:
    if not values:
        raise InvalidInputError("Give at least one illuminance value")
    if any(v < 0 for v in values):
        raise InvalidInputError("Illuminance cannot be negative")
    return min(values), max(values), sum(values) / len(values)


def _ratio_ok(minimum: float, maximum: float, limit: float) -> bool:
    return minimum > 0 and maximum / minimum <= limit


def _check(
    values: Sequence[float], reqs: list[tuple[str, bool]], sources: tuple[Source, ...]
) -> LightingCheck:
    lo, hi, avg = _stats(values)
    return LightingCheck(lo, hi, avg, tuple(reqs), all(ok for _, ok in reqs), sources)


def en1838_escape_route(
    centre_line_lx: Sequence[float], central_band_lx: Sequence[float] | None = None
) -> LightingCheck:
    lo, hi, _ = _stats(centre_line_lx)
    reqs = [
        ("centre line ≥ 1 lx", lo >= 1.0),
        ("max/min ≤ 40 on the centre line", _ratio_ok(lo, hi, 40)),
    ]
    if central_band_lx is not None:
        reqs.append(("central band ≥ 0.5 lx", _stats(central_band_lx)[0] >= 0.5))
    return _check(centre_line_lx, reqs, EN_1838_SOURCES)


def en1838_open_area(core_lx: Sequence[float]) -> LightingCheck:
    """``core_lx``: grid values on the floor, the 0.5 m border already excluded."""
    lo, hi, _ = _stats(core_lx)
    reqs = [("≥ 0.5 lx", lo >= 0.5), ("max/min ≤ 40", _ratio_ok(lo, hi, 40))]
    return _check(core_lx, reqs, EN_1838_SOURCES)


def en1838_high_risk(task_lx: Sequence[float], maintained_task_lx: float) -> LightingCheck:
    if maintained_task_lx <= 0:
        raise InvalidInputError("Maintained task illuminance must be positive")
    lo, hi, _ = _stats(task_lx)
    required = max(0.1 * maintained_task_lx, 15.0)
    reqs = [
        (f"≥ max(10 % of {maintained_task_lx:g} lx, 15 lx) = {required:g} lx", lo >= required),
        ("max/min ≤ 10", _ratio_ok(lo, hi, 10)),
    ]
    return _check(task_lx, reqs, EN_1838_SOURCES)


def nfpa101_egress(path_lx: Sequence[float], end_of_duration: bool = False) -> LightingCheck:
    """Floor-level values along the egress path, in lux."""
    lo, hi, avg = _stats(path_lx)
    avg_fc, min_fc = (0.6, 0.06) if end_of_duration else (1.0, 0.1)
    reqs = [
        (f"average ≥ {avg_fc:g} fc ({avg_fc * FC_TO_LUX:.2f} lx)", avg >= avg_fc * FC_TO_LUX),
        (f"minimum ≥ {min_fc:g} fc ({min_fc * FC_TO_LUX:.2f} lx)", lo >= min_fc * FC_TO_LUX),
    ]
    if not end_of_duration:
        reqs.append(("max/min ≤ 40", _ratio_ok(lo, hi, 40)))
    return _check(path_lx, reqs, NFPA_101_SOURCES)


@dataclass(frozen=True, slots=True)
class ErpAmbiance:
    required_flux_lm: Traced[float]
    luminaires: int
    compliant: bool
    failures: tuple[str, ...]


def fr_erp_ambiance(
    floor_area_m2: float,
    luminaire_flux_lm: float,
    luminaires: int,
    mounting_height_m: float,
    spacing_m: float,
) -> ErpAmbiance:
    """Ambiance (anti-panic) lighting of an ERP room: 5 lm/m², at least two
    luminaires, spacing at most 4 × mounting height."""
    if floor_area_m2 <= 0 or luminaire_flux_lm <= 0 or mounting_height_m <= 0 or spacing_m < 0:
        raise InvalidInputError("Area, flux and height must be positive")
    if luminaires < 1:
        raise InvalidInputError("At least one luminaire")
    required = 5.0 * floor_area_m2
    failures: list[str] = []
    if luminaires * luminaire_flux_lm < required:
        failures.append(f"{luminaires * luminaire_flux_lm:g} lm < {required:g} lm (5 lm/m²)")
    if luminaires < 2:
        failures.append("at least two luminaires per room")
    if spacing_m > 4 * mounting_height_m:
        failures.append(f"spacing {spacing_m:g} m > 4 × {mounting_height_m:g} m")
    traced = Traced(
        required,
        "lm",
        "Φ ≥ 5 lm/m² · A",
        FR_ERP_SOURCES,
        (("A", f"{floor_area_m2:g} m²"),),
    )
    return ErpAmbiance(traced, luminaires, not failures, tuple(failures))


def fr_erp_evacuation_count(route_length_m: float, extra_points: int = 0) -> int:
    """Minimum number of evacuation luminaires along a route of this length, at
    most 15 m apart (both ends lit), plus the luminaires that exits, obstacles and
    changes of direction need (``extra_points``, counted by the designer)."""
    if route_length_m < 0 or extra_points < 0:
        raise InvalidInputError("Length and extra points cannot be negative")
    return math.ceil(route_length_m / 15.0) + 1 + extra_points
