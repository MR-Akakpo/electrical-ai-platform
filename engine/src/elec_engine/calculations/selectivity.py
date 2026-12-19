"""Selectivity (discrimination) between two circuit-breakers in series, from
their settings alone: current-based and time-based selectivity.

Rules, each given by at least two free, independent sources:

* overload zone: Ir(upstream) / Ir(downstream) ≥ 1.6. Schneider Electric,
  Cahier Technique 201 (p. 4) and Legrand, technical guide "Coordination of
  protection devices" (p. 7);
* short-circuit zone, current-based: the downstream breaker's highest fault
  threshold, tolerance included, must stay below the upstream breaker's lowest
  one, and the selectivity limit is then that lowest upstream threshold
  (Cahier Technique 201, pp. 6 and 12; ABB, QT1 "Low voltage selectivity with
  ABB circuit-breakers", p. 8; Legrand, p. 7). Selectivity is total when the
  maximum fault current at the downstream breaker is below the limit;
* time-based: the upstream short-time delay exceeds the downstream one by at
  least 100 ms (Cahier Technique 201, pp. 13 and 19 to 21, bands 0.1, 0.2,
  0.3 s; ABB QT1 p. 28 for air circuit-breakers; ABB's 50 ms plus tolerances
  for moulded-case breakers, p. 17, is not used: 100 ms is the safer step).
  The limit is then the upstream instantaneous threshold, or its Icw when the
  instantaneous release is off (Schneider, Electrical Installation Guide,
  "Coordination between circuit-breakers"; ABB QT1 p. 28; Cahier Technique 201
  p. 10).

Tolerances: an instantaneous release trips within ±20 % of its setting
(IEC 60947-2, 7.2.1.2.4 a), as quoted in published test reports and in
reproductions of the standard). The same ±20 % is taken by default for a
short-time pick-up, whose tolerance the standard leaves to the manufacturer
(often ±10 %): pass the manufacturer's value to narrow it. Breakers to
IEC 60898-1 use their whole instantaneous band (B 3 to 5, C 5 to 10, D 10 to
20 × In), which already is their tolerance.

Not covered: energy-based selectivity above the upstream threshold, and
cascading. Both depend on let-through energy that only the manufacturers'
test tables give; such a table's value can be passed as ``tested_limit_a``.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from elec_engine.core.citation import Source, Traced
from elec_engine.core.errors import InvalidInputError

IR_RATIO_MIN = 1.6
TIME_STEP_MIN_S = 0.1
DEFAULT_TOLERANCE = 0.20
IEC_60898_BANDS = {"B": (3.0, 5.0), "C": (5.0, 10.0), "D": (10.0, 20.0)}

SOURCES = (
    Source(
        "Schneider Electric, Cahier Technique 201",
        "Discrimination with LV power circuit-breakers",
        "pp. 4, 6, 10, 12, 13, 19-21",
    ),
    Source(
        "Legrand, Coordination of protection devices",
        "technical guide EXB15015",
        "pp. 7 and 9",
    ),
    Source(
        "ABB, QT1 Low voltage selectivity with ABB circuit-breakers",
        "1SDC007100G0202",
        "pp. 7, 8, 17 and 28",
    ),
)


class BreakerStandard(StrEnum):
    IEC_60947_2 = "iec_60947_2"
    IEC_60898_1 = "iec_60898_1"


@dataclass(frozen=True, slots=True)
class Breaker:
    """Settings of one circuit-breaker.

    IEC 60898-1: ``ir_a`` is In and ``curve`` is B, C or D; nothing else.
    IEC 60947-2: ``ir_a`` is the overload setting; ``instantaneous_a`` the
    instantaneous threshold (None: off, then ``icw_a`` is required);
    ``short_time_a`` and ``short_time_delay_s`` a delayed threshold, if any.
    """

    ir_a: float
    standard: BreakerStandard = BreakerStandard.IEC_60947_2
    curve: str | None = None
    instantaneous_a: float | None = None
    short_time_a: float | None = None
    short_time_delay_s: float | None = None
    instantaneous_tolerance: float = DEFAULT_TOLERANCE
    short_time_tolerance: float = DEFAULT_TOLERANCE
    icw_a: float | None = None

    def __post_init__(self) -> None:
        if self.ir_a <= 0:
            raise InvalidInputError("Ir must be positive")
        for tol in (self.instantaneous_tolerance, self.short_time_tolerance):
            if not 0 <= tol < 1:
                raise InvalidInputError("A tolerance is a fraction between 0 and 1")
        if self.standard is BreakerStandard.IEC_60898_1:
            if self.curve not in IEC_60898_BANDS:
                raise InvalidInputError("An IEC 60898-1 breaker needs curve B, C or D")
            if any(
                v is not None
                for v in (
                    self.instantaneous_a,
                    self.short_time_a,
                    self.short_time_delay_s,
                    self.icw_a,
                )
            ):
                raise InvalidInputError("An IEC 60898-1 breaker has fixed thresholds only")
            return
        if self.curve is not None:
            raise InvalidInputError("Curves B, C, D belong to IEC 60898-1 breakers")
        if (self.short_time_a is None) != (self.short_time_delay_s is None):
            raise InvalidInputError("A short-time release needs both its threshold and delay")
        if self.short_time_delay_s is not None and self.short_time_delay_s <= 0:
            raise InvalidInputError("The short-time delay must be positive")
        if self.instantaneous_a is None and self.icw_a is None:
            raise InvalidInputError("With the instantaneous release off, give Icw")
        for value in (self.instantaneous_a, self.short_time_a, self.icw_a):
            if value is not None and value <= self.ir_a:
                raise InvalidInputError("Fault thresholds and Icw must exceed Ir")
        if (
            self.short_time_a is not None
            and self.instantaneous_a is not None
            and self.short_time_a >= self.instantaneous_a
        ):
            raise InvalidInputError("The short-time threshold must be below the instantaneous one")

    @property
    def delay_s(self) -> float:
        """Intentional delay of the first fault threshold (0: no delay)."""
        return self.short_time_delay_s or 0.0

    def fault_band(self) -> tuple[float, float]:
        """Lowest and highest current at which the first fault release may act."""
        if self.standard is BreakerStandard.IEC_60898_1:
            assert self.curve is not None
            low, high = IEC_60898_BANDS[self.curve]
            return low * self.ir_a, high * self.ir_a
        if self.short_time_a is not None:
            tol = self.short_time_tolerance
            return self.short_time_a * (1 - tol), self.short_time_a * (1 + tol)
        if self.instantaneous_a is not None:
            tol = self.instantaneous_tolerance
            return self.instantaneous_a * (1 - tol), self.instantaneous_a * (1 + tol)
        assert self.icw_a is not None
        return self.icw_a, self.icw_a  # no fault release below Icw

    def instantaneous_min(self) -> float | None:
        """Lowest current of the undelayed release, when the first one is delayed."""
        if self.instantaneous_a is None:
            return None
        return self.instantaneous_a * (1 - self.instantaneous_tolerance)


@dataclass(frozen=True, slots=True)
class Selectivity:
    method: str  # "time", "current" or "overload only"
    limit: Traced[float]  # selectivity is ensured below this fault current
    total: bool  # maximum fault current at the downstream breaker < limit
    overload_ratio: float
    notes: tuple[str, ...]


def check_selectivity(
    upstream: Breaker,
    downstream: Breaker,
    max_fault_current_a: float,
    tested_limit_a: float | None = None,
) -> Selectivity:
    """Selectivity of ``downstream`` against ``upstream`` for faults downstream.

    ``max_fault_current_a``: maximum prospective fault current at the
    downstream breaker. ``tested_limit_a``: a selectivity limit from the
    manufacturers' tested tables for this exact pair, used only if higher
    than the limit found from settings.
    """
    if max_fault_current_a <= 0:
        raise InvalidInputError("The fault current must be positive")
    if tested_limit_a is not None and tested_limit_a <= 0:
        raise InvalidInputError("A tested limit must be positive")
    notes: list[str] = []
    ratio = upstream.ir_a / downstream.ir_a
    down_low, down_high = downstream.fault_band()
    up_low, _ = upstream.fault_band()

    if ratio < IR_RATIO_MIN:
        method = "none"
        limit = 0.0
        notes.append(
            f"Ir ratio {ratio:.2f} < {IR_RATIO_MIN}: the overload curves may overlap, "
            "no selectivity is ensured"
        )
    else:
        step = upstream.delay_s - downstream.delay_s
        if upstream.delay_s > 0 and step >= TIME_STEP_MIN_S - 1e-9:
            if up_low <= down_high:
                # Between up_low and down_high the downstream breaker may still be in
                # its slow overload zone while the upstream one trips after its delay.
                method = "current"
                limit = up_low
                notes.append(
                    "Upstream short-time threshold not above the downstream fault band: "
                    "limited to the upstream short-time threshold"
                )
            else:
                method = "time"
                inst = upstream.instantaneous_min()
                if inst is None:
                    assert upstream.icw_a is not None
                    limit = upstream.icw_a
                    notes.append("Instantaneous release off: limited by the upstream Icw")
                else:
                    limit = inst
                    notes.append("Limited by the upstream instantaneous threshold")
        else:
            if upstream.delay_s > 0:
                notes.append(
                    f"Delay step {step * 1000:.0f} ms < {TIME_STEP_MIN_S * 1000:.0f} ms: "
                    "no time-based selectivity"
                )
            if down_high < up_low:
                method = "current"
                limit = up_low
            else:
                method = "overload only"
                limit = min(up_low, down_low)
                notes.append(
                    "The fault bands overlap: selectivity ensured only below both thresholds"
                )
    if tested_limit_a is not None and ratio >= IR_RATIO_MIN and tested_limit_a > limit:
        method = "manufacturer test"
        limit = tested_limit_a
        notes.append("Limit taken from the manufacturer's tested table")
    return Selectivity(
        method=method,
        limit=Traced(
            value=limit,
            unit="A",
            formula="Is: lowest upstream threshold beyond the downstream fault band",
            sources=SOURCES,
            inputs=(
                ("Ir up / Ir down", f"{ratio:.3f}"),
                ("downstream fault band", f"{down_low:g} to {down_high:g} A"),
                ("upstream first threshold (min)", f"{up_low:g} A"),
                ("Ik max downstream", f"{max_fault_current_a:g} A"),
            ),
        ),
        total=limit > max_fault_current_a,
        overload_ratio=ratio,
        notes=tuple(notes),
    )


GG_SELECTIVITY_RATIO = 1.6
GG_SOURCES = (
    Source(
        "Siemens, Fuse information (Tietoa sulakkeista)",
        "2012, English edition",
        "p. 4: selectivity ratio 1:1.6 given by the standard",
    ),
    Source(
        "Legrand, gG cartridge fuses, technical data sheet F00189EN",
        "edition 06",
        "p. 1: discrimination ratio 1.6",
    ),
)


def gg_fuses_selective(upstream_rating_a: float, downstream_rating_a: float) -> Traced[float]:
    """Selectivity of two gG fuses (IEC 60269), from 16 A: total when In up / In down ≥ 1.6.

    Returns the ratio; ``value >= GG_SELECTIVITY_RATIO`` means selective for
    every overcurrent up to the breaking capacity.
    """
    if min(upstream_rating_a, downstream_rating_a) < 16:
        raise InvalidInputError("The 1.6 ratio is stated for gG fuses from 16 A only")
    return Traced(
        value=upstream_rating_a / downstream_rating_a,
        unit="1",
        formula="In(upstream) / In(downstream) ≥ 1.6",
        sources=GG_SOURCES,
        inputs=(("In up", f"{upstream_rating_a} A"), ("In down", f"{downstream_rating_a} A")),
    )
