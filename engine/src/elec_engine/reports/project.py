"""Whole-project design: from the loads the engineer lists, a sized and checked
single-line diagram.

The engineer gives the boards (each fed by a cable from its parent board or
from the transformer) and the loads (power, power factor, phases, board,
length, laying). The engine proposes, for every cable:

1. the design current IB (loads: P · ku; boards: ks · sum of what they feed);
2. the protective device: a circuit-breaker of the next preferred rating
   In ≥ IB (IEC 60898-1, up to 125 A), or above 125 A an adjustable
   circuit-breaker (IEC 60947-2) set at Ir ≥ IB;
3. the section by current-carrying capacity (Iz ≥ In or Ir), with every
   correction factor (IEC 60364-5-52);
4. the voltage drop from the origin (Annex G); when a load exceeds the limit,
   the cable of its path that saves the most drop per added copper is raised
   one section (a shared feeder or the final circuit), and so on until the
   load complies or no tabulated section remains;
5. protection at the far end of every cable, raising the section when needed:
   against short circuits (the minimum fault current trips the instantaneous
   release, L ≤ Lmax, any earthing system) and, in TN, against indirect
   contact (conventional method); in TT, RA ≤ UL / IΔn;
6. the PE section (simplified method) and, at every board, I"k3 max (breaking
   capacity needed by the devices of that board) and I"k3 min (IEC 60909-0),
   with conductor resistances from IEC 60228;
7. for motors given their Id / In and cos φ at start, the voltage drop from
   the origin while starting, against the limit the engineer sets for the
   driven machine (no normative value is cross-checked, so none is assumed),
   raising sections as for the running drop;
8. at the origin: P, Q and S (ku and ks applied, P and Q added
   separately), the transformer loading and the smallest R10 rating that
   carries S, and, for a target power factor, the compensation bank and its
   resonance order with the supply;
9. the selectivity of every device against the feeder device of its board,
   from settings alone (reported, not a compliance criterion: a tested limit
   from the manufacturers' tables can only extend it).
10. under NF C 15-100, the Table 52W drop limits and, for dwelling circuits
    (part 7-771), the minimum section as a floor of the sizing, and the
    maximum breaker rating and number of points as checks.

Every change the engine makes to its first proposal is recorded as a
correction, and every check it cannot make is listed as unchecked: nothing is
guessed. The engineer can then impose a rating or a section, and the whole
diagram is recalculated.

Arithmetic sums of currents and apparent powers are used upstream (phase
angles ignored), which overstates feeder currents slightly: the safer side.
"""

from __future__ import annotations

import cmath
import math
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from enum import StrEnum

from elec_engine.calculations.arc_flash_ieee1584 import (
    ArcFlashStudy,
    Electrodes,
    Enclosure,
    ieee1584_arc_flash,
)
from elec_engine.calculations.compensation import required_reactive_power, resonance_order
from elec_engine.calculations.design_current import SystemType, design_current
from elec_engine.calculations.fault_protection import (
    CURVE_MULTIPLE,
    Curve,
    short_circuit_max_length,
    tn_max_length,
    trip_current_iec_60947,
    tt_max_earth_resistance,
)
from elec_engine.calculations.power_balance import standard_transformer_rating
from elec_engine.calculations.selectivity import Breaker, BreakerStandard, check_selectivity
from elec_engine.calculations.short_circuit import cable_impedance_hot
from elec_engine.core.citation import Source, Traced
from elec_engine.core.errors import (
    ElecEngineError,
    InvalidInputError,
    MissingNormativeDataError,
)
from elec_engine.data.tables import load_table
from elec_engine.reports.circuit_note import Check
from elec_engine.reports.network import OPERATING_TEMPERATURE_C
from elec_engine.reports.network import Source as Supply
from elec_engine.standards.iec.cable_sizing import (
    EFG_SECTIONS,
    FREE_AIR_METHODS,
    SECTIONS,
    Installation,
    SectionChoice,
    select_section,
)
from elec_engine.standards.iec.protective_conductor import simplified_pe_section
from elec_engine.standards.iec.short_circuit import (
    C_TABLE,
    LV_RANGE,
    Cable,
    lv_three_phase_max,
    lv_three_phase_min,
)
from elec_engine.standards.iec.voltage_drop import DEFAULT_REACTANCE_MOHM_PER_M, check_voltage_drop
from elec_engine.standards.nf_c_15_100 import voltage_drop as nf_voltage_drop

# Preferred rated currents of IEC 60898-1 circuit-breakers. 6 to 63 A: the
# Wikipedia list (citing IEC 60898-1) and the Siemens 5SL range agree; 80 to
# 125 A: the same list, with the Siemens 5SP range "80 to 125 A" and 5SP3
# "16 A to 100 A". The engineer can impose any other rating.
PREFERRED_RATINGS_A: tuple[float, ...] = (
    6,
    10,
    13,
    16,
    20,
    25,
    32,
    40,
    50,
    63,
    80,
    100,
    125,
)
RATING_SOURCES = (
    Source(
        "Wikipedia, Circuit breaker",
        "online, accessed 2026-12-20",
        "Common trip characteristics: preferred rated currents (citing IEC 60898-1)",
    ),
    Source(
        "Siemens, Miniature circuit breakers overview, Quick select",
        "2017-03-24",
        "5SL and 5SY ranges (6 to 63 A); MCB primer (2016): 5SP 80 to 125 A",
    ),
)
MCB_LIMIT_A = 125.0
DEFAULT_MAGNETIC_MULTIPLE = 10.0  # adjustable breakers: Im = 10 · Ir unless imposed
RESISTANCE_TABLE = "iec_60228.conductor_resistance"
MAX_STEPS = 200
TN_METHOD_MAX_SECTION = 240.0
# Asynchronous motors feeding a fault (IEC 60909-0): RM/XM of low-voltage
# motors with their connection cables. Phase to Phase (Vision) and the IEC
# 60909 walkthrough of Industrial Monitor Direct give the same value.
MOTOR_R_OVER_X = 0.42

# RCD as fault protection in TN: at 5 IΔn, general RCDs break within 0.04 s
# and selective (S) ones within 0.15 s (IEC 61008 / 61009, ABB RCD technical
# guide and Siemens RCD technical manual agree); type A RCDs reach those
# times at 1.4 times the current, hence 7 IΔn for both AC and A types.
RCD_TRIP_MULTIPLE = 7.0
RCD_LARGEST_IDN_A = 0.3  # the variant is offered up to IΔn = 300 mA

# Automatic sizing: at most 240 mm² per cable (the protection length checks
# are not given above), then cables in parallel, up to eight.
MAX_AUTO_SECTION = TN_METHOD_MAX_SECTION
MAX_PARALLEL = 8


class Earthing(StrEnum):
    TN = "TN"
    TT = "TT"
    IT = "IT"


@dataclass(frozen=True, slots=True)
class Laying:
    """How one cable is installed (IEC 60364-5-52 reference method and factors)."""

    method: str
    conductor_material: str = "copper"
    insulation: str = "PVC"
    ambient_temperature_c: float = 30
    ground_temperature_c: float = 20
    soil_thermal_resistivity_k_m_per_w: float = 2.5
    circuits_in_group: int = 1
    grouping_arrangement: str | None = None
    single_core_arrangement: str | None = None
    third_harmonic_percent: float | None = None  # three-phase cables with a neutral

    def installation(self, loaded_conductors: int) -> Installation:
        return Installation(
            method=self.method,
            conductor_material=self.conductor_material,
            insulation=self.insulation,
            loaded_conductors=loaded_conductors,
            ambient_temperature_c=self.ambient_temperature_c,
            ground_temperature_c=self.ground_temperature_c,
            soil_thermal_resistivity_k_m_per_w=self.soil_thermal_resistivity_k_m_per_w,
            circuits_in_group=self.circuits_in_group,
            grouping_arrangement=self.grouping_arrangement,
            single_core_arrangement=self.single_core_arrangement,
            third_harmonic_percent=self.third_harmonic_percent,
        )


# IEC 60898-1, 9.10.2: a B-curve MCB trips in less than 0.1 s from 5 In, a
# C-curve one from 10 In (the upper limit of its instantaneous range). Two free
# sources agree: a type test report to clause 9.10.2, and Eaton's catalogue.
# For D curves (20 In) only one free source was found: no time is derived.
INSTANTANEOUS_BOUND_MS = 100.0
INSTANTANEOUS_BOUND_CURVES = ("B", "C")
INSTANTANEOUS_BOUND_SOURCES = (
    Source(
        "IEC 60898-1 type test report (clause 9.10.2), as published by an accredited lab",
        "2025",
        "9.10.2.2 and 9.10.2.3: 5 In (B) and 10 In (C), tripping less than 0.1 s",
    ),
    Source(
        "Eaton, residential wiring accessories and distribution catalogue",
        "12",
        "MCB tripping characteristics: 5 In and 10 In, t < 0.1 s",
    ),
)


@dataclass(frozen=True, slots=True)
class ArcFlashInput:
    """The engineer's data for the arc flash study of a board (IEEE 1584-2018
    model). An arc duration left empty is derived only where a reliable bound
    exists (see ``INSTANTANEOUS_BOUND_MS``); otherwise the engineer reads it on
    the curve of the board's incoming device."""

    electrodes: Electrodes
    gap_mm: float
    working_distance_mm: float
    arc_duration_ms: float | None = None  # at Iarc
    reduced_arc_duration_ms: float | None = None  # at Iarc,min
    enclosure: Enclosure | None = None  # needed for VCB, VCBB and HCB


@dataclass(frozen=True, slots=True)
class Board:
    name: str
    parent: str | None  # None: fed from the transformer
    length_m: float  # feeder cable from the parent
    laying: Laying
    diversity_factor: float = 1.0  # ks
    rated_current_a: float | None = None  # imposed In or Ir
    magnetic_setting_a: float | None = None  # imposed Im (adjustable breakers)
    curve: Curve = Curve.C
    section_mm2: float | None = None  # imposed section
    parallel_cables: int | None = None  # imposed number of cables in parallel
    arc_flash: ArcFlashInput | None = None


@dataclass(frozen=True, slots=True)
class Load:
    name: str
    board: str
    power_w: float
    power_factor: float
    phases: int  # 1 or 3
    length_m: float
    laying: Laying
    use: str = "other uses"  # or "lighting" (Table G.52.1)
    utilisation_factor: float = 1.0  # ku
    curve: Curve = Curve.C
    rated_current_a: float | None = None
    section_mm2: float | None = None
    parallel_cables: int | None = None
    phase: str | None = None  # single-phase loads: "L1", "L2" or "L3"; None: balanced
    # Motors: the engineer's data (manufacturer's Id/In and cos φ at start,
    # and the acceptable drop for the driven machine). No default is assumed.
    starting_current_ratio: float | None = None  # Id / In
    starting_power_factor: float | None = None
    starting_drop_limit_percent: float | None = None
    # NF C 15-100 dwellings (part 7-771): the circuit type, as the tables name
    # it, and its number of points or socket-outlets.
    dwelling_circuit: str | None = None
    points: int | None = None


@dataclass(frozen=True, slots=True)
class Generator:
    """Backup generator set: the manufacturer's data, none assumed.

    It supplies ``board`` (and everything downstream) when the normal supply
    is lost. ``sustained_sc_current_a`` is the steady short-circuit current at
    its terminals, which depends on its excitation system (data sheet).
    """

    board: str
    rated_power_va: float
    sustained_sc_current_a: float
    subtransient_reactance_percent: float | None = None  # x"d, for Ik" (data sheet)


STANDARDS = ("iec", "nf_c_15_100")
MAX_TRANSFORMERS = 4
NF_SUPPLY: dict[str, nf_voltage_drop.Supply] = {v: k for k, v in nf_voltage_drop.IEC_KEYS.items()}
DWELLING_LIMITS = {
    "min_section": "minimum section",
    "max_breaker": "maximum breaker rating",
    "max_points": "maximum number of points",
}
DWELLING_TABLES = {
    "min_section": "nf_c_15_100.dwelling_min_section",
    "max_breaker": "nf_c_15_100.dwelling_max_breaker",
    "max_points": "nf_c_15_100.dwelling_max_points",
}


@dataclass(frozen=True, slots=True)
class DwellingRule:
    """Limits of a dwelling circuit (NF C 15-100 part 7-771). A limit is None
    when the circuit has none (not tabulated) or when the two sources do not
    confirm it; the latter is listed in ``gaps``."""

    circuit: str
    min_section: Traced[float] | None
    max_breaker: Traced[float] | None
    max_points: Traced[float] | None
    gaps: tuple[str, ...]


def dwelling_rule(circuit: str) -> DwellingRule:
    limits: dict[str, Traced[float] | None] = {}
    gaps: list[str] = []
    for key, table_id in DWELLING_TABLES.items():
        table = load_table(table_id)
        if circuit not in table.content.axes[0].keys:
            raise InvalidInputError(f"Unknown dwelling circuit {circuit!r}")
        flag = table.flag(circuit_type=circuit)
        try:
            value = table.lookup(circuit_type=circuit)
        except MissingNormativeDataError:
            limits[key] = None
            if flag is None or flag.reason != "not_tabulated":
                gaps.append(f"{DWELLING_LIMITS[key]} not confirmed by two sources")
            continue
        limits[key] = Traced(
            value=value,
            unit=table.content.unit,
            formula=table_id.split(".", 1)[1],
            sources=(table.content.source,),
            inputs=(("circuit", circuit),),
        )
    return DwellingRule(
        circuit, limits["min_section"], limits["max_breaker"], limits["max_points"], tuple(gaps)
    )


@dataclass(frozen=True, slots=True)
class CatalogueDevice:
    """One reference of the engineer's own catalogue (copied from the
    manufacturer's data). The platform ships no reference: it only picks, for
    each device it sized, a listed one that fits.

    ``breaking_capacity_ka`` is the rated breaking capacity at the voltage of
    use (Icn or Icu). Adjustable breakers give the Ir setting range.
    """

    manufacturer: str
    reference: str
    kind: str  # "mcb" or "adjustable", as Device.kind
    rating_a: float  # In
    breaking_capacity_ka: float
    curve: str | None = None  # mcb: B, C or D
    poles: int | None = None  # 1 (+N), 2, 3 or 4; None: any
    ir_min_a: float | None = None  # adjustable: Ir range (default: In only)
    ir_max_a: float | None = None


@dataclass(frozen=True, slots=True)
class Ups:
    """Uninterruptible power supply: the manufacturer's data, none assumed.

    It supplies ``board`` (and everything downstream). On battery, mains
    absent, its inverter limits a short circuit to ``sc_current_a`` (per
    phase, the same for every fault type) for ``sc_duration_ms``.
    """

    board: str
    rated_power_va: float
    sc_current_a: float
    sc_duration_ms: float | None = None


@dataclass(frozen=True, slots=True)
class Project:
    supply: Supply
    boards: tuple[Board, ...]
    loads: tuple[Load, ...]
    installation_type: str = "B: supplied from a private LV supply"
    earthing: Earthing = Earthing.TN
    u0_v: float = 230.0
    rcd_residual_current_a: float | None = None  # TT
    earth_resistance_ohm: float | None = None  # TT, RA
    target_power_factor: float | None = None  # for the compensation bank
    generator: Generator | None = None  # backup supply
    ups: Ups | None = None  # inverter-fed board
    catalogue: tuple[CatalogueDevice, ...] = ()  # the engineer's references
    standard: str = "iec"  # "iec" (IEC 60364) or "nf_c_15_100"
    # Identical transformers in parallel at the origin (each as ``supply``),
    # and the fewest left in service in the worst operating mode (None: all).
    transformers: int = 1
    transformers_min_in_service: int | None = None


@dataclass(frozen=True, slots=True)
class Device:
    kind: str  # "mcb" (IEC 60898-1) or "adjustable" (IEC 60947-2)
    rating_a: float  # In, or Ir
    trip_current_a: float  # Ia, instantaneous tripping
    curve: str | None = None
    magnetic_setting_a: float | None = None
    breaking_capacity_needed_a: float | None = None  # I"k3 max where it is installed


@dataclass(frozen=True, slots=True)
class SelectivityResult:
    """Selectivity of a device against the feeder device of its board, from
    settings alone (Cahier Technique 201, ABB QT1, Legrand)."""

    upstream: str
    method: str  # "current", "time", "overload only", "none"
    limit_a: float
    total: bool  # the maximum fault current at the board is below the limit


@dataclass(frozen=True, slots=True)
class Correction:
    key: str  # section_raised_voltage_drop, section_raised_fault_protection, ...
    params: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True, slots=True)
class Element:
    name: str
    kind: str  # "board" or "load"
    parent: str | None
    ib_a: float | None = None
    device: Device | None = None
    section_mm2: float | None = None  # per cable
    parallel: int = 1  # cables in parallel
    pe_mm2: float | None = None  # per cable
    iz_a: float | None = None
    length_m: float = 0.0
    drop_percent: float | None = None
    drop_from_origin_percent: float | None = None
    drop_limit_percent: float | None = None
    max_length_m: float | None = None
    starting_drop_percent: float | None = None
    short_circuit_max_length_m: float | None = None
    selectivity: SelectivityResult | None = None
    ik3_max_a: float | None = None
    ik3_min_a: float | None = None
    ik3_motors_a: float | None = None  # boards: share of I"k3 max fed by the motors
    phase: str | None = None  # single-phase loads
    phase_assigned: bool = False  # True when the platform chose the phase
    phase_currents_a: tuple[float, float, float] | None = None  # boards
    neutral_current_a: float | None = None  # boards, from the phase imbalance
    # Boards: balance after diversity (P and Q added separately)
    active_kw: float | None = None
    reactive_kvar: float | None = None
    apparent_kva: float | None = None
    # Boards: arc flash at the board (IEEE 1584-2018 model), or why it was refused
    arc_flash: ArcFlashStudy | None = None
    arc_flash_refused: str | None = None
    arc_flash_ik_case: str | None = None  # "max" or "min": which Ik gave the larger energy
    arc_flash_durations_ms: tuple[float, float | None] | None = None  # at Iarc, Iarc,min
    arc_flash_durations_derived: bool = False  # True when a bound of IEC 60898-1 was used
    # Backup supply: minimum three-phase fault current at the circuit's end
    # (or the board) when the generator supplies it.
    backup_ik3_min_a: float | None = None
    # UPS on battery: minimum fault current at the circuit's end (the fault
    # type of the circuit: phase-to-neutral for single-phase loads).
    ups_ik_min_a: float | None = None
    # Reference picked from the engineer's catalogue, if one was given
    reference: CatalogueDevice | None = None
    checks: tuple[Check, ...] = ()
    corrections: tuple[Correction, ...] = ()
    unchecked: tuple[str, ...] = ()
    refused: str | None = None
    compliant: bool = field(init=False)

    def __post_init__(self) -> None:
        ok = self.refused is None and all(c.compliant for c in self.checks)
        object.__setattr__(self, "compliant", ok)


@dataclass(frozen=True, slots=True)
class Summary:
    """Power at the origin (ku and ks applied, P and Q added separately) and
    what follows for the transformer and power factor correction."""

    active_kw: float
    reactive_kvar: float
    apparent_kva: float
    power_factor: float
    transformer_loading_percent: float
    transformer_rating_needed_kva: float | None  # per unit: smallest R10 ≥ S / in service
    compensation_kvar: float | None  # to reach the target power factor
    resonance_order: float | None  # bank against the supply, h0 = √(Ssc / Qc)
    transformers: int = 1  # identical units in parallel
    transformers_in_service: int = 1  # fewest in service: loading and Ik min


@dataclass(frozen=True, slots=True)
class ProjectResult:
    elements: tuple[Element, ...]
    sources: tuple[Source, ...]
    summary: Summary | None = None
    compliant: bool = field(init=False)

    def __post_init__(self) -> None:
        ok = all(e.compliant for e in self.elements)
        if self.summary is not None:
            ok = ok and self.summary.transformer_loading_percent <= 100 + 1e-9
        object.__setattr__(self, "compliant", ok)

    def element(self, name: str) -> Element:
        return next(e for e in self.elements if e.name == name)


# --------------------------------------------------------------------- internals


@dataclass(slots=True)
class _Cable:
    """Mutable state of one cable during the design loop."""

    name: str
    kind: str
    parent: str | None
    length_m: float
    laying: Laying
    loaded: int
    system: SystemType
    voltage_v: float
    power_factor: float
    use: str
    ib: float = 0.0
    p_w: float = 0.0
    q_var: float = 0.0
    device: Device | None = None
    imposed_section: float | None = None
    imposed_parallel: int | None = None
    section: float = 0.0
    parallel: int = 1
    # Arrangement sized on Iz, before any raise for protection, and the
    # shorter of its two protected lengths: kept to offer a protective
    # device setting instead of copper.
    phase: str | None = None
    phase_assigned: bool = False
    # Current magnitude in L1, L2, L3, and the neutral current phasor (from
    # the single-phase loads; balanced three-phase loads add none).
    phase_currents: tuple[float, float, float] = (0.0, 0.0, 0.0)
    neutral: complex = 0j
    first_size: tuple[int, float] | None = None
    first_reach_m: float | None = None
    iz: float = 0.0
    drop: float = 0.0
    limit: float | None = None
    lmax: float | None = None
    sc_lmax: float | None = None
    corrections: list[Correction] = field(default_factory=list)
    unchecked: list[str] = field(default_factory=list)
    refused: str | None = None
    traces: list[Traced[float]] = field(default_factory=list)


def _sections(laying: Laying) -> tuple[float, ...]:
    return EFG_SECTIONS if laying.method in FREE_AIR_METHODS else SECTIONS


PHASES = ("L1", "L2", "L3")


def _phasor(cable: _Cable) -> complex:
    """Current of a single-phase load as a phasor: its phase voltage at 0°,
    −120° or +120°, lagging by φ."""
    assert cable.phase is not None
    angle = -2 * math.pi / 3 * PHASES.index(cable.phase) - math.acos(cable.power_factor)
    return cmath.rect(cable.ib, angle)


def _fmt(value: float) -> str:
    return f"{value:g}"


def _label(parallel: int, section: float) -> str:
    return f"{parallel} × {_fmt(section)}" if parallel > 1 else _fmt(section)


def _device(
    ib: float,
    imposed: float | None,
    curve: Curve,
    magnetic: float | None,
) -> Device:
    if imposed is not None:
        if imposed <= 0:
            raise InvalidInputError("An imposed rating must be positive")
        rating = imposed
    elif ib <= MCB_LIMIT_A:
        rating = next(r for r in PREFERRED_RATINGS_A if r >= ib)
    else:
        rating = float(math.ceil(ib))
    if rating <= MCB_LIMIT_A and magnetic is None:
        return Device("mcb", rating, CURVE_MULTIPLE[curve] * rating, curve=curve.value)
    im = magnetic if magnetic is not None else DEFAULT_MAGNETIC_MULTIPLE * rating
    return Device("adjustable", rating, trip_current_iec_60947(im), magnetic_setting_a=im)


class _Design:
    def __init__(self, project: Project) -> None:
        self.project = project
        self.boards = {b.name: b for b in project.boards}
        self.loads = {ld.name: ld for ld in project.loads}
        self.cables: dict[str, _Cable] = {}
        self.children: dict[str | None, list[str]] = {}
        self.resistance = load_table(RESISTANCE_TABLE)
        self.sources: list[Source] = list(RATING_SOURCES)
        self.dwelling: dict[str, DwellingRule] = {}
        self.in_service = project.transformers_min_in_service or project.transformers
        self.motor_ik: dict[str, float] = {}  # board: share of I"k3 max fed by the motors

    # -- structure

    def build(self) -> None:
        p = self.project
        if len(self.boards) != len(p.boards):
            raise InvalidInputError("Two boards have the same name")
        names = set(self.boards)
        for load in p.loads:
            if load.name in names:
                raise InvalidInputError(f"Name {load.name!r} is used twice")
            names.add(load.name)
        if not p.boards:
            raise InvalidInputError("The project needs at least one board")
        if not 1 <= p.transformers <= MAX_TRANSFORMERS:
            raise InvalidInputError(f"Transformers in parallel: 1 to {MAX_TRANSFORMERS}")
        if not 1 <= self.in_service <= p.transformers:
            raise InvalidInputError("Transformers left in service: 1 to the number installed")
        for entry in p.catalogue:
            if entry.kind not in ("mcb", "adjustable"):
                raise InvalidInputError(f"Catalogue {entry.reference!r}: kind mcb or adjustable")
            if min(entry.rating_a, entry.breaking_capacity_ka) <= 0:
                raise InvalidInputError(
                    f"Catalogue {entry.reference!r}: rating and breaking capacity positive"
                )
            if entry.kind == "mcb" and entry.curve not in ("B", "C", "D"):
                raise InvalidInputError(f"Catalogue {entry.reference!r}: curve B, C or D")
            if entry.poles is not None and entry.poles not in (1, 2, 3, 4):
                raise InvalidInputError(f"Catalogue {entry.reference!r}: 1 to 4 poles")
        if p.standard not in STANDARDS:
            raise InvalidInputError(f"Standard: one of {', '.join(STANDARDS)}")
        if p.target_power_factor is not None and not 0 < p.target_power_factor <= 1:
            raise InvalidInputError("The target power factor is in ]0, 1]")
        for board in p.boards:
            if board.parent is not None and board.parent not in self.boards:
                raise InvalidInputError(f"Board {board.name!r}: unknown parent {board.parent!r}")
            if board.length_m < 0 or not 0 < board.diversity_factor <= 1:
                raise InvalidInputError(f"Board {board.name!r}: length ≥ 0, 0 < ks ≤ 1")
            self._path_to_root(board.name)
            self.children.setdefault(board.parent, []).append(board.name)
        for load in p.loads:
            if load.board not in self.boards:
                raise InvalidInputError(f"Load {load.name!r}: unknown board {load.board!r}")
            if load.phases not in (1, 3):
                raise InvalidInputError(f"Load {load.name!r}: 1 or 3 phases")
            if load.length_m <= 0 or not 0 < load.utilisation_factor <= 1:
                raise InvalidInputError(f"Load {load.name!r}: length > 0, 0 < ku ≤ 1")
            if load.starting_current_ratio is not None and load.starting_current_ratio < 1:
                raise InvalidInputError(f"Load {load.name!r}: Id / In is at least 1")
            if load.points is not None and load.points < 1:
                raise InvalidInputError(f"Load {load.name!r}: a circuit has at least one point")
            if load.dwelling_circuit is not None:
                if p.standard != "nf_c_15_100":
                    raise InvalidInputError(
                        f"Load {load.name!r}: dwelling circuits are NF C 15-100 part 7-771, "
                        "choose that standard for the project"
                    )
                if load.phases != 1 and "three-phase" not in load.dwelling_circuit:
                    raise InvalidInputError(
                        f"Load {load.name!r}: {load.dwelling_circuit!r} is a single-phase circuit"
                    )
                self.dwelling[load.name] = dwelling_rule(load.dwelling_circuit)
            if load.starting_power_factor is not None and not 0 < load.starting_power_factor <= 1:
                raise InvalidInputError(f"Load {load.name!r}: cos φ at start in ]0, 1]")
            self.children.setdefault(load.board, []).append(load.name)

    def _path_to_root(self, board: str) -> list[str]:
        path: list[str] = []
        current: str | None = board
        while current is not None:
            if current in path:
                raise InvalidInputError(f"Loop through board {current!r}")
            path.append(current)
            current = self.boards[current].parent
        return path

    def path(self, name: str) -> list[_Cable]:
        """Cables from the transformer to ``name``, origin first."""
        cable = self.cables[name]
        chain = [cable]
        parent = cable.parent
        while parent is not None:
            chain.append(self.cables[parent])
            parent = self.cables[parent].parent
        return list(reversed(chain))

    # -- currents and devices

    def currents(self) -> None:
        p = self.project
        un = p.supply.nominal_voltage_v
        for load in p.loads:
            single = load.phases == 1
            system = SystemType.SINGLE_PHASE if single else SystemType.THREE_PHASE
            voltage = p.u0_v if single else un
            cable = _Cable(
                load.name,
                "load",
                load.board,
                load.length_m,
                load.laying,
                2 if single else 3,
                system,
                voltage,
                load.power_factor,
                load.use,
                imposed_section=load.section_mm2,
                imposed_parallel=load.parallel_cables,
            )
            cable.ib = design_current(
                load.power_w * load.utilisation_factor, voltage, system, load.power_factor
            ).value
            cable.p_w = load.power_w * load.utilisation_factor
            cable.q_var = cable.p_w * math.tan(math.acos(load.power_factor))
            if load.phase is not None:
                if load.phase not in PHASES:
                    raise InvalidInputError(f"Phase of {load.name!r}: L1, L2 or L3")
                if not single:
                    raise InvalidInputError(f"{load.name!r} is three-phase: no phase to give")
                cable.phase = load.phase
            if not single:
                cable.phase_currents = (cable.ib, cable.ib, cable.ib)
            self.cables[load.name] = cable
        for name in self._boards_bottom_up():
            board = self.boards[name]
            active = reactive = 0.0
            phases = [0.0, 0.0, 0.0]
            neutral = 0j
            free: list[_Cable] = []
            for child in self.children.get(name, []):
                c = self.cables[child]
                active += c.p_w
                reactive += c.q_var
                if c.kind == "load" and c.system is SystemType.SINGLE_PHASE:
                    if c.phase is None:
                        free.append(c)
                        continue
                    phases[PHASES.index(c.phase)] += c.ib
                    neutral += _phasor(c)
                else:
                    phases = [a + b for a, b in zip(phases, c.phase_currents, strict=True)]
                    neutral += c.neutral
            # Balancing: largest single-phase load first, on the phase that
            # carries the least current so far at this board.
            for c in sorted(free, key=lambda c: -c.ib):
                k = min(range(3), key=lambda i: phases[i])
                c.phase = PHASES[k]
                c.phase_assigned = True
                phases[k] += c.ib
                neutral += _phasor(c)
            if max(phases) == 0:
                raise InvalidInputError(f"Board {name!r} feeds nothing")
            ks = board.diversity_factor
            cable = _Cable(
                name,
                "board",
                board.parent,
                board.length_m,
                board.laying,
                3,
                SystemType.THREE_PHASE,
                un,
                active / math.hypot(active, reactive),
                "other uses",
                # The neutral carries the imbalance; with loads of different
                # cos φ it can exceed every phase (two phases 60° apart:
                # √3 I), so the feeder is sized on the larger of the two.
                ib=ks * max(*phases, abs(neutral)),
                imposed_section=board.section_mm2,
                imposed_parallel=board.parallel_cables,
            )
            cable.p_w = ks * active
            cable.q_var = ks * reactive
            cable.phase_currents = (ks * phases[0], ks * phases[1], ks * phases[2])
            cable.neutral = ks * neutral
            self.cables[name] = cable

    def _boards_bottom_up(self) -> list[str]:
        order: list[str] = []

        def visit(name: str) -> None:
            for child in self.children.get(name, []):
                if child in self.boards:
                    visit(child)
            order.append(name)

        for root in self.children.get(None, []):
            visit(root)
        return order

    def devices(self) -> None:
        for load in self.project.loads:
            c = self.cables[load.name]
            c.device = _device(c.ib, load.rated_current_a, load.curve, None)
        for board in self.project.boards:
            c = self.cables[board.name]
            c.device = _device(c.ib, board.rated_current_a, board.curve, board.magnetic_setting_a)

    # -- sections, drops and fault protection

    def installation(self, cable: _Cable, parallel: int) -> Installation:
        """Laying of one of ``parallel`` cables: the others count as circuits
        of the same group (IEC 60364-5-52, 523.7), whose arrangement must be
        given: no arrangement is assumed."""
        laying = cable.laying
        if parallel > 1:
            if laying.grouping_arrangement is None:
                raise InvalidInputError(
                    f"{parallel} cables in parallel for {cable.name!r} form a group: "
                    "give the grouping arrangement"
                )
            laying = replace(laying, circuits_in_group=laying.circuits_in_group + parallel - 1)
        return laying.installation(cable.loaded)

    def size(self, cable: _Cable, minimum: float, parallel: int | None = None) -> None:
        """Smallest section ≥ ``minimum`` with Iz ≥ In.

        With ``parallel`` (or an imposed number) the number of cables is
        fixed; otherwise the fewest cables in parallel are taken, each at
        most 240 mm² (the largest section the protection length checks are
        given for). A single larger cable is kept only when no parallel
        arrangement fits, and its protection is then reported unchecked.
        """
        assert cable.device is not None
        fixed = parallel or cable.imposed_parallel
        if fixed is not None and not 1 <= fixed <= MAX_PARALLEL:
            raise InvalidInputError(f"Cables in parallel: 1 to {MAX_PARALLEL}")
        counts = [fixed] if fixed else list(range(1, MAX_PARALLEL + 1))
        free = cable.imposed_section is not None or minimum > MAX_AUTO_SECTION
        oversize: tuple[int, SectionChoice] | None = None
        error: ElecEngineError | None = None
        for n in counts:
            try:
                choice = select_section(
                    cable.device.rating_a / n,
                    self.installation(cable, n),
                    minimum_section_mm2=minimum,
                )
            except ElecEngineError as exc:
                error = exc
                if n > 1 and cable.laying.grouping_arrangement is None:
                    break  # parallel cables need the group arrangement: none assumed
                continue
            if choice.cross_section_mm2 > MAX_AUTO_SECTION and not free:
                oversize = oversize or (n, choice)
                continue
            self._apply(cable, n, choice)
            return
        if oversize is not None:
            self._apply(cable, *oversize)
            return
        assert error is not None
        raise error

    def _apply(self, cable: _Cable, parallel: int, choice: SectionChoice) -> None:
        cable.parallel = parallel
        cable.section = choice.cross_section_mm2
        cable.iz = parallel * choice.capacity.value
        cable.traces = [choice.capacity, *choice.factors]
        self.evaluate(cable)

    def evaluate(self, cable: _Cable) -> None:
        p = self.project
        if cable.length_m == 0:
            cable.drop = 0.0
        elif p.standard == "nf_c_15_100":
            supply = NF_SUPPLY.get(p.installation_type)
            if supply is None:
                raise InvalidInputError(f"Unknown installation type {p.installation_type!r}")
            vd = nf_voltage_drop.check_voltage_drop(
                cable.ib / cable.parallel,
                cable.length_m,
                cable.voltage_v,
                cable.system,
                cable.laying.conductor_material,
                cable.section,
                cable.power_factor,
                supply,
                "lighting" if cable.use == "lighting" else "other",
            )
            cable.drop = vd.drop.percent.value + self.neutral_drop(cable)
            cable.limit = vd.limit.value
            self.sources.extend(vd.drop.volts.sources + vd.limit.sources)
        else:
            vd = check_voltage_drop(
                cable.ib / cable.parallel,
                cable.length_m,
                cable.voltage_v,
                cable.system,
                cable.laying.conductor_material,
                cable.section,
                cable.power_factor,
                p.installation_type,
                cable.use,
            )
            cable.drop = vd.drop.percent.value + self.neutral_drop(cable)
            cable.limit = vd.limit.value
            self.sources.extend(vd.drop.volts.sources)
        if cable.kind == "load" and cable.limit is None:
            raise InvalidInputError(f"Load {cable.name!r} has no length")
        cable.lmax = None
        cable.sc_lmax = None
        if cable.length_m == 0:
            return
        assert cable.device is not None
        if cable.section > TN_METHOD_MAX_SECTION:
            note = "conventional method not given above 240 mm²"
            if note not in cable.unchecked:
                cable.unchecked.append(note)
            return
        # n identical cables in parallel: phase and neutral both n times
        # larger, so the far-end short-circuit length is n times longer.
        sc = short_circuit_max_length(
            cable.section, cable.device.trip_current_a, cable.laying.conductor_material, p.u0_v
        )
        cable.sc_lmax = cable.parallel * sc.value
        self.sources.extend(sc.sources)
        if p.earthing is Earthing.TN:
            pe = simplified_pe_section(cable.section)  # one PE in each cable
            lmax = tn_max_length(
                cable.section,
                cable.parallel * pe.value,
                cable.device.trip_current_a,
                cable.laying.conductor_material,
                p.u0_v,
                parallel_phase_conductors=cable.parallel,
            )
            cable.lmax = lmax.value
            self.sources.extend(pe.sources + lmax.sources)

    def neutral_drop(self, cable: _Cable) -> float:
        """Extra drop (% of U0) of the worst phase from the neutral current
        of an unbalanced feeder: |Z| · IN · L / U0, |Z| bounding R cos φ +
        X sin φ for any φ. Taken from the single-phase drop (2 conductors)
        halved, at cos φ = 1 (R) and at cos φ = 0.6 (to recover X)."""
        current = abs(cable.neutral) / cable.parallel
        if cable.kind != "board" or current < 1e-9:
            return 0.0
        p = self.project

        def half(pf: float) -> float:
            vd = check_voltage_drop(
                current,
                cable.length_m,
                p.u0_v,
                SystemType.SINGLE_PHASE,
                cable.laying.conductor_material,
                cable.section,
                pf,
                p.installation_type,
                cable.use,
            )
            return vd.drop.percent.value / 2

        r = half(1.0)
        x = (half(0.6) - 0.6 * r) / 0.8
        return math.hypot(r, x)

    def protection_shortfall(self, cable: _Cable) -> str | None:
        """Reason to raise the section for protection, if the length exceeds a limit."""
        if cable.sc_lmax is not None and cable.length_m > cable.sc_lmax:
            return "section_raised_short_circuit"
        if cable.lmax is not None and cable.length_m > cable.lmax:
            return "section_raised_fault_protection"
        return None

    def next_size(self, cable: _Cable) -> tuple[int, float] | None:
        """Next larger arrangement: the next section of the same number of
        cables (up to 240 mm²), then one more cable in parallel with the
        smallest section that adds copper."""
        sections = _sections(cable.laying)
        n, current = cable.parallel, cable.section
        cap = math.inf if current > MAX_AUTO_SECTION else MAX_AUTO_SECTION
        larger = [s for s in sections if current < s <= cap]
        if larger:
            return n, larger[0]
        if (
            cable.imposed_parallel is not None
            or n >= MAX_PARALLEL
            or cable.laying.grouping_arrangement is None
            or current > MAX_AUTO_SECTION
        ):
            return None
        more = [s for s in sections if (n + 1) * s > n * current]
        return (n + 1, more[0]) if more else None

    def raise_section(self, cable: _Cable, reason: str) -> bool:
        target = self.next_size(cable)
        if target is None:
            return False
        before = _label(cable.parallel, cable.section)
        self.size(cable, target[1], target[0])
        previous = next((c for c in cable.corrections if c.key == reason), None)
        if previous is not None:  # one correction per reason: first to last section
            before = dict(previous.params)["from"]
            cable.corrections.remove(previous)
        cable.corrections.append(
            Correction(reason, (("from", before), ("to", _label(cable.parallel, cable.section))))
        )
        return True

    def total_drop(self, name: str) -> float:
        return math.fsum(c.drop for c in self.path(name))

    def starting_drop(self, load: Load) -> float | None:
        """Drop from the origin while the motor starts.

        The motor cable carries Id at the starting power factor; every
        upstream cable carries its normal current plus Id (the motor's
        running current is not deducted: the safer side). The drops add by
        superposition, the formula being linear in each current.
        """
        if load.starting_current_ratio is None or load.starting_power_factor is None:
            return None
        p = self.project
        motor = self.cables[load.name]
        rated = design_current(load.power_w, motor.voltage_v, motor.system, load.power_factor).value
        starting = load.starting_current_ratio * rated
        total = 0.0
        for cable in self.path(load.name):
            if cable.length_m == 0:
                continue
            pieces = [(starting, load.starting_power_factor)]
            if cable is not motor:
                pieces.append((cable.ib, cable.power_factor))
            for current, pf in pieces:
                vd = check_voltage_drop(
                    current / cable.parallel,
                    cable.length_m,
                    cable.voltage_v if cable is not motor else motor.voltage_v,
                    cable.system,
                    cable.laying.conductor_material,
                    cable.section,
                    pf,
                    p.installation_type,
                    cable.use,
                )
                total += vd.drop.percent.value
        return total

    def design(self) -> None:
        # First proposal: sections by current-carrying capacity (or imposed).
        for name in self._order_top_down():
            cable = self.cables[name]
            try:
                if cable.imposed_section is None:
                    self.size(cable, self._floor(cable))
                else:
                    n = cable.imposed_parallel or 1
                    self.size(cable, 0.0, n)
                    if cable.imposed_section < cable.section:
                        cable.refused = (
                            f"imposed section {_label(n, cable.imposed_section)} mm² is below "
                            f"the {_label(n, cable.section)} mm² needed for Iz ≥ "
                            f"{_fmt(cable.device.rating_a if cable.device else 0)} A"
                        )
                    else:
                        self.size(cable, cable.imposed_section, n)
            except ElecEngineError as error:
                cable.refused = str(error)
        # Protection (short circuit at the far end, then persons in TN) on each
        # cable, then voltage drop along each path.
        for cable in self.cables.values():
            if cable.refused is None and cable.imposed_section is None:
                reaches = [x for x in (cable.sc_lmax, cable.lmax) if x is not None]
                if reaches and self.protection_shortfall(cable) is not None:
                    cable.first_size = (cable.parallel, cable.section)
                    cable.first_reach_m = min(reaches)
            while cable.refused is None and cable.imposed_section is None:
                reason = self.protection_shortfall(cable)
                if reason is None or not self._try_raise(cable, reason):
                    break
        for _ in range(MAX_STEPS):
            moved = False
            for load in self.project.loads:
                path = self.path(load.name)
                if any(c.refused for c in path):
                    continue
                limit = self.cables[load.name].limit
                assert limit is not None
                if self.total_drop(load.name) > limit + 1e-9:
                    reason = "section_raised_voltage_drop"
                elif self._starting_exceeded(load):
                    reason = "section_raised_starting_drop"
                else:
                    continue
                candidates = sorted(
                    (c for c in path if c.imposed_section is None and c.length_m > 0),
                    key=self._drop_gain_per_copper,
                    reverse=True,
                )
                for candidate in candidates:
                    if self._try_raise(candidate, reason):
                        moved = True
                        break
            if not moved:
                break

    def _floor(self, cable: _Cable) -> float:
        """Smallest section a rule imposes: NF C 15-100 7-771 for dwellings."""
        rule = self.dwelling.get(cable.name)
        if rule is None or rule.min_section is None:
            return 0.0
        return rule.min_section.value

    def _dwelling_checks(
        self, cable: _Cable, device: Device, checks: list[Check], unchecked: list[str]
    ) -> None:
        rule = self.dwelling.get(cable.name)
        if rule is None:
            return
        load = self.loads[cable.name]
        for gap in rule.gaps:
            unchecked.append(f"dwelling circuit: {gap}")
        if rule.min_section is not None:
            checks.append(
                Check(
                    "dwelling_section",
                    f"S = {_fmt(cable.section)} mm²",
                    f"≥ {_fmt(rule.min_section.value)} mm²",
                    cable.section >= rule.min_section.value - 1e-9,
                    (rule.min_section,),
                )
            )
        if rule.max_breaker is not None:
            checks.append(
                Check(
                    "dwelling_breaker",
                    f"In = {_fmt(device.rating_a)} A",
                    f"≤ {_fmt(rule.max_breaker.value)} A",
                    device.rating_a <= rule.max_breaker.value + 1e-9,
                    (rule.max_breaker,),
                )
            )
        if rule.max_points is not None:
            if load.points is None:
                unchecked.append("dwelling circuit: number of points to give")
            else:
                checks.append(
                    Check(
                        "dwelling_points",
                        f"{load.points} points",
                        f"≤ {_fmt(rule.max_points.value)}",
                        load.points <= rule.max_points.value,
                        (rule.max_points,),
                    )
                )

    def _device_alternative(self, cable: _Cable, device: Device) -> Correction | None:
        """Setting that would have kept the section sized on Iz.

        Both protected lengths are inversely proportional to the tripping
        current Ia, so the section raised for protection could stay at its
        Iz size with Ia ≤ Ia · Lmax(S0) / L: a lower instantaneous setting
        (adjustable breaker; on a board, still above every device it
        feeds) or a lower curve (MCB, final circuits only, never a motor
        with its starting current given). Offered only when the voltage
        drops below the cable still hold with S0, with no starting drop
        limit below it and no imposed setting. The engineer then checks
        the setting range, selectivity and inrush.
        """
        if cable.first_size is None or cable.first_reach_m is None or cable.length_m == 0:
            return None
        n, section = cable.first_size
        if (n, section) == (cable.parallel, cable.section):
            return None
        if not self._drops_hold_with(cable, n, section):
            return None
        ia_max = device.trip_current_a * cable.first_reach_m / cable.length_m
        label = _label(n, section)
        if device.kind == "adjustable":
            board = self.boards.get(cable.name)
            if board is not None and board.magnetic_setting_a is not None:
                return None
            im_max = math.floor(ia_max / trip_current_iec_60947(1.0))
            if im_max <= device.rating_a:
                return None
            # A board feeder must keep tripping above every device it feeds,
            # or no selectivity is left at all.
            if trip_current_iec_60947(im_max) <= self._largest_child_trip(cable):
                return None
            return Correction(
                "alternative_magnetic_setting", (("section", label), ("im", str(im_max)))
            )
        assert device.curve is not None
        if cable.kind == "board":
            return None  # a lower curve on a board feeder costs selectivity
        load = self.loads.get(cable.name)
        if load is not None and load.starting_current_ratio is not None:
            return None  # a lower curve against a motor inrush: not offered
        current = CURVE_MULTIPLE[Curve(device.curve)]
        lower = [c for c in Curve if CURVE_MULTIPLE[c] < current]
        fitting = [c for c in lower if CURVE_MULTIPLE[c] * device.rating_a <= ia_max]
        if not fitting:
            return None
        best = max(fitting, key=lambda c: CURVE_MULTIPLE[c])
        return Correction("alternative_curve", (("section", label), ("curve", best.value)))

    def _rcd_alternative(self, cable: _Cable) -> Correction | None:
        """In TN, a residual current device as the fault protection of a final
        circuit (IEC 60364-4-41, 411.4.5: Ia is then the residual current that
        trips within the required time), instead of copper added for the
        conventional length. The section offered is the smallest one, between
        the first size and the chosen one, at which the minimum short-circuit
        current still trips the breaker (the RCD does not protect against
        short circuits) and the drops below still hold. The fault current
        there, Ia · LTN / L, must reach RCD_TRIP_MULTIPLE · IΔn, at which
        general and selective RCDs, AC and A, trip within 0.15 s, below the
        0.2 s and 0.4 s of Table 41.1. The engineer checks that the circuit is
        TN-S downstream (no RCD on a PEN conductor)."""
        p = self.project
        if p.earthing is not Earthing.TN or cable.kind != "load" or cable.length_m == 0:
            return None
        if cable.first_size is None or cable.device is None or cable.lmax is None:
            return None
        n, first = cable.first_size
        if n != cable.parallel or first >= cable.section:
            return None
        if cable.section > TN_METHOD_MAX_SECTION:
            return None
        trip = cable.device.trip_current_a
        material = cable.laying.conductor_material
        for section in (x for x in _sections(cable.laying) if first <= x < cable.section):
            sc = n * short_circuit_max_length(section, trip, material, p.u0_v).value
            if sc < cable.length_m or not self._drops_hold_with(cable, n, section):
                continue
            pe = simplified_pe_section(section).value
            tn = tn_max_length(
                section, n * pe, trip, material, p.u0_v, parallel_phase_conductors=n
            ).value
            if tn >= cable.length_m:
                return None  # the section was not raised for the TN length
            fault = trip * tn / cable.length_m
            if fault < RCD_TRIP_MULTIPLE * RCD_LARGEST_IDN_A:
                return None
            return Correction(
                "alternative_rcd",
                (
                    ("section", _label(n, section)),
                    ("fault", f"{fault:.0f}"),
                    ("idn", f"{RCD_LARGEST_IDN_A * 1000:.0f}"),
                ),
            )
        return None

    def _largest_child_trip(self, cable: _Cable) -> float:
        trips = [
            child.device.trip_current_a
            for name in self.children.get(cable.name, [])
            if (child := self.cables[name]).device is not None
        ]
        return max(trips, default=0.0)

    def _drops_hold_with(self, cable: _Cable, parallel: int, section: float) -> bool:
        """Whether every load fed through ``cable`` keeps its drop limit (and
        has no starting limit to hold) with the arrangement given."""
        p = self.project
        vd = check_voltage_drop(
            cable.ib / parallel,
            cable.length_m,
            cable.voltage_v,
            cable.system,
            cable.laying.conductor_material,
            section,
            cable.power_factor,
            p.installation_type,
            cable.use,
        )
        extra = vd.drop.percent.value - cable.drop
        for load in p.loads:
            if all(c is not cable for c in self.path(load.name)):
                continue
            if load.starting_drop_limit_percent is not None:
                return False
            limit = self.cables[load.name].limit
            if limit is None or self.total_drop(load.name) + extra > limit + 1e-9:
                return False
        return True

    def _starting_exceeded(self, load: Load) -> bool:
        if load.starting_drop_limit_percent is None:
            return False
        try:
            starting = self.starting_drop(load)
        except ElecEngineError:
            return False
        return starting is not None and starting > load.starting_drop_limit_percent + 1e-9

    def _drop_gain_per_copper(self, cable: _Cable) -> float:
        """Order in which cables are raised for the voltage drop: the largest
        drop saved per added volume of copper first, so a feeder shared by
        several loads is raised before a long final circuit when that costs
        less. The drop is taken as resistive (∝ 1/S) for this ordering only;
        the result is always recalculated exactly."""
        target = self.next_size(cable)
        if target is None:
            return -1.0
        before = cable.parallel * cable.section
        after = target[0] * target[1]
        saved = cable.drop * (1 - before / after)
        added = (after - before) * cable.length_m * cable.loaded
        return saved / added

    def _try_raise(self, cable: _Cable, reason: str) -> bool:
        try:
            return self.raise_section(cable, reason)
        except ElecEngineError:
            return False

    def _order_top_down(self) -> list[str]:
        order: list[str] = []

        def visit(name: str) -> None:
            order.append(name)
            for child in self.children.get(name, []):
                visit(child)

        for root in self.children.get(None, []):
            visit(root)
        return order

    # -- short circuit

    def cable_model(self, cable: _Cable) -> Cable:
        r20 = self.resistance.lookup(
            conductor_material=cable.laying.conductor_material, cross_section=cable.section
        )
        return Cable(r20, DEFAULT_REACTANCE_MOHM_PER_M, cable.length_m, cable.parallel)

    def short_circuits(self) -> dict[str | None, tuple[float, float]]:
        """I"k3 max with every transformer in parallel, I"k3 min with the fewest
        left in service. n identical units in parallel are one unit of n·Sr and
        n·PkrT: same uk and uR, so ZT/n and RT/n (exact for identical units)."""
        s = self.project.supply
        n = self.project.transformers
        m = self.in_service
        args = (
            s.feeder_voltage_v,
            s.feeder_sc_max_a,
            n * s.transformer_power_va,
            s.transformer_lv_voltage_v,
            s.transformer_ukr_percent,
            n * s.transformer_losses_w,
            s.nominal_voltage_v,
        )
        results: dict[str | None, tuple[float, float]] = {}
        origin, factors = lv_three_phase_max(*args, lv_tolerance_percent=s.lv_tolerance_percent)
        self.sources.extend(src for factor in factors for src in factor.sources)
        self.sources.append(self.resistance.content.source)
        results[None] = (origin.ik3.value, math.nan)
        for name in self.boards:
            path = self.path(name)
            if any(c.refused for c in path):
                continue
            cables = tuple(self.cable_model(c) for c in path)
            maximum, _ = lv_three_phase_max(
                *args, cables=cables, lv_tolerance_percent=s.lv_tolerance_percent
            )
            hottest = max(OPERATING_TEMPERATURE_C[c.laying.insulation] for c in path)
            minimum, _ = lv_three_phase_min(
                s.feeder_voltage_v,
                s.feeder_sc_min_a,
                m * s.transformer_power_va,
                s.transformer_lv_voltage_v,
                s.transformer_ukr_percent,
                m * s.transformer_losses_w,
                s.nominal_voltage_v,
                cables=cables,
                end_temperature_c=hottest,
                lv_tolerance_percent=s.lv_tolerance_percent,
            )
            results[name] = (maximum.ik3.value, minimum.ik3.value)
        self._motor_contribution(results, origin.impedance_ohm, factors[1].value)
        return results

    def _motors(self) -> list[Load]:
        """Motors that feed the fault: three-phase loads given Id / In (the
        engineer's data, the locked-rotor ratio ILR / IrM of IEC 60909)."""
        return [
            ld
            for ld in self.project.loads
            if ld.phases == 3
            and ld.starting_current_ratio is not None
            and not self.cables[ld.name].refused
        ]

    def _motor_contribution(
        self, results: dict[str | None, tuple[float, float]], z_source: complex, c_max: float
    ) -> None:
        """Adds the asynchronous motors to I"k3 max at every board (IEC 60909-0:
        ZM = UrM / (√3 · ILR), RM/XM = 0.42 for low-voltage motors, so
        XM = 0.922 · ZM). Each motor is a source behind its own impedance and
        its cable; the network is radial, so the impedance seen from a board
        is the parallel of what lies upstream and what lies downstream of it.
        Every motor given Id / In is counted (the safer side); I"k3 min is
        left without motors, as the standard requires."""
        motors = self._motors()
        if not motors:
            return
        un = self.project.supply.nominal_voltage_v
        x_over_z = 1 / math.sqrt(1 + MOTOR_R_OVER_X**2)

        def z_cable(cable: _Cable) -> complex:
            model = self.cable_model(cable)
            return (
                complex(model.resistance_ohm_per_km, model.reactance_ohm_per_km)
                * cable.length_m
                / 1000
                / cable.parallel
            )

        # Admittance of the motors fed from each board, through their cables.
        shunt: dict[str, complex] = {}
        for load in motors:
            cable = self.cables[load.name]
            rated = design_current(
                load.power_w, cable.voltage_v, cable.system, load.power_factor
            ).value
            assert load.starting_current_ratio is not None
            zm = un / (math.sqrt(3) * load.starting_current_ratio * rated)
            z = complex(MOTOR_R_OVER_X * x_over_z * zm, x_over_z * zm) + z_cable(cable)
            shunt[load.board] = shunt.get(load.board, 0j) + 1 / z
        boards = [b for b in self.boards if b in results]
        kids: dict[str | None, list[str]] = {}
        for b in boards:
            kids.setdefault(self.cables[b].parent, []).append(b)
        down: dict[str, complex] = {}  # admittance below a board (its motors)
        branch: dict[str, complex] = {}  # what a board's cable brings to its parent

        def visit(board: str) -> None:
            y = shunt.get(board, 0j)
            for kid in kids.get(board, []):
                visit(kid)
                y += branch[kid]
            down[board] = y
            branch[board] = 0j if y == 0 else 1 / (z_cable(self.cables[board]) + 1 / y)

        for root in kids.get(None, []):
            visit(root)
        up: dict[str, complex] = {}  # impedance above a board

        def descend(board: str, y_above_parent: complex) -> None:
            up[board] = z_cable(self.cables[board]) + 1 / y_above_parent
            for kid in kids.get(board, []):
                descend(kid, 1 / up[board] + down[board] - branch[kid])

        roots = kids.get(None, [])
        y_origin = 1 / z_source + sum((branch[r] for r in roots), 0j)
        for root in roots:
            descend(root, y_origin - branch[root])
        for board in boards:
            z = 1 / (1 / up[board] + down[board])
            ik = c_max * un / (math.sqrt(3) * abs(z))
            without = results[board][0]
            if ik > without:
                self.motor_ik[board] = ik - without
                results[board] = (ik, results[board][1])

    # -- result

    def result(self) -> ProjectResult:
        try:
            sc = self.short_circuits()
        except ElecEngineError as error:
            sc = {}
            sc_error: str | None = str(error)
        else:
            sc_error = None
        elements: list[Element] = []
        for name in self._order_top_down():
            elements.append(self._element(self.cables[name], sc, sc_error))
        sources = list(self.sources)
        for cable in self.cables.values():
            for trace in cable.traces:
                sources.extend(trace.sources)
        for rule in self.dwelling.values():
            for limit in (rule.min_section, rule.max_breaker, rule.max_points):
                if limit is not None:
                    sources.extend(limit.sources)
        for element in elements:
            if element.arc_flash is not None:
                sources.extend(element.arc_flash.incident_energy.sources)
        summary = self._summary(sc)
        unique = tuple(dict.fromkeys(sources))
        return ProjectResult(tuple(elements), unique, summary)

    def _summary(self, sc: dict[str | None, tuple[float, float]]) -> Summary:
        p = self.project
        roots = [self.cables[n] for n in self.children.get(None, [])]
        active = math.fsum(c.p_w for c in roots) / 1000
        reactive = math.fsum(c.q_var for c in roots) / 1000
        apparent = math.hypot(active, reactive)
        # The fewest transformers left in service carry the whole load.
        rated = self.in_service * p.supply.transformer_power_va / 1000
        try:
            needed: float | None = standard_transformer_rating(apparent / self.in_service)
        except ElecEngineError:
            needed = None
        bank = resonance = None
        pf = active / apparent
        if p.target_power_factor is not None and p.target_power_factor > pf:
            bank = required_reactive_power(active, pf, p.target_power_factor).value
            if None in sc:
                ssc = math.sqrt(3) * p.supply.nominal_voltage_v * sc[None][0] / 1000
                resonance = resonance_order(ssc, bank).value
        return Summary(
            active_kw=active,
            reactive_kvar=reactive,
            apparent_kva=apparent,
            power_factor=pf,
            transformer_loading_percent=100 * apparent / rated,
            transformer_rating_needed_kva=needed,
            compensation_kvar=bank,
            resonance_order=resonance,
            transformers=p.transformers,
            transformers_in_service=self.in_service,
        )

    def _breaker(self, device: Device) -> Breaker:
        if device.kind == "mcb":
            return Breaker(device.rating_a, BreakerStandard.IEC_60898_1, curve=device.curve)
        return Breaker(device.rating_a, instantaneous_a=device.magnetic_setting_a)

    def _selectivity(
        self,
        cable: _Cable,
        device: Device,
        sc: dict[str | None, tuple[float, float]],
    ) -> SelectivityResult | None:
        if cable.parent is None or cable.parent not in sc:
            return None
        upstream = self.cables[cable.parent].device
        if upstream is None:
            return None
        try:
            result = check_selectivity(
                self._breaker(upstream), self._breaker(device), sc[cable.parent][0]
            )
        except ElecEngineError:
            return None
        self.sources.extend(result.limit.sources)
        return SelectivityResult(cable.parent, result.method, result.limit.value, result.total)

    def _backup(
        self, cable: _Cable, device: Device, checks: list[Check], unchecked: list[str]
    ) -> float | None:
        """Checks on the backup generator: its loading, and that each device
        downstream still trips instantaneously on the generator's sustained
        fault current. Returns the minimum I"k3 at the circuit's end.

        Source impedance Zs = Un / (√3·Ik sustained); |Zs| and the hot cable
        impedance are added arithmetically, which can only lower the current
        (a safe bound whatever the generator's R/X). Ik2 = √3/2·Ik3 is taken
        for the trip check: on a synchronous generator the sustained two-phase
        current is not lower than this.
        """
        g = self.project.generator
        if g is None:
            return None
        if g.board not in self.boards:
            raise InvalidInputError(f"The generator supplies an unknown board {g.board!r}")
        names = [c.name for c in self.path(cable.name)]
        if g.board not in names:
            return None
        if min(g.rated_power_va, g.sustained_sc_current_a) <= 0:
            raise InvalidInputError("Generator power and sustained fault current must be positive")
        un = self.project.supply.nominal_voltage_v
        if cable.name == g.board:
            rated = g.rated_power_va / (math.sqrt(3) * un)
            checks.append(
                Check(
                    "generator_loading",
                    f"IB = {cable.ib:.1f} A",
                    f"≤ In generator = {rated:.1f} A",
                    cable.ib <= rated + 1e-9,
                )
            )
            if g.subtransient_reactance_percent is not None:
                ik_sub = rated * 100 / g.subtransient_reactance_percent
                unchecked.append(
                    f'backup supply: generator I"k ≈ In/x"d = {ik_sub / 1000:.2f} kA; check the '
                    "breaking capacities if it exceeds the normal supply's fault level"
                )
        downstream = self.path(cable.name)[names.index(g.board) + 1 :]
        table = load_table(C_TABLE)
        c_min = table.lookup(
            nominal_voltage_range=LV_RANGE[self.project.supply.lv_tolerance_percent], case="cmin"
        )
        zs = un / (math.sqrt(3) * g.sustained_sc_current_a)
        zc = self._hot_impedance(downstream)
        ik3 = c_min * un / (math.sqrt(3) * (zs + abs(zc)))
        if cable.name == g.board:
            return ik3
        if cable.kind == "load" and cable.system is not SystemType.THREE_PHASE:
            unchecked.append(
                "backup supply: a phase-to-neutral fault on the generator needs its "
                "zero-sequence and negative-sequence reactances (data sheet)"
            )
            return ik3
        ik2 = math.sqrt(3) / 2 * ik3
        checks.append(
            Check(
                "backup_fault_trip",
                f"Ik2 min = {ik2:.0f} A",
                f"≥ Ia = {device.trip_current_a:.0f} A",
                ik2 >= device.trip_current_a - 1e-9,
            )
        )
        return ik3

    def _reference(
        self, cable: _Cable, device: Device, checks: list[Check], unchecked: list[str]
    ) -> CatalogueDevice | None:
        """The catalogue reference that fits the device: same kind, curve and
        rating (or Ir within its setting range), enough poles, and a breaking
        capacity at least I"k3 max where it is installed; the smallest such
        capacity first (the leanest fit), then the catalogue's order."""
        catalogue = self.project.catalogue
        if not catalogue:
            return None
        needed = device.breaking_capacity_needed_a
        if needed is None:
            unchecked.append("catalogue: no reference picked without the fault level")
            return None
        single = cable.system is not SystemType.THREE_PHASE

        def fits(entry: CatalogueDevice) -> bool:
            if entry.kind != device.kind:
                return False
            if entry.poles is not None and (entry.poles >= 3) == single:
                return False
            if device.kind == "mcb":
                return entry.curve == device.curve and abs(entry.rating_a - device.rating_a) < 1e-6
            low = entry.ir_min_a if entry.ir_min_a is not None else entry.rating_a
            high = entry.ir_max_a if entry.ir_max_a is not None else entry.rating_a
            return low - 1e-6 <= device.rating_a <= min(high, entry.rating_a) + 1e-6

        candidates = [e for e in catalogue if fits(e)]
        enough = [e for e in candidates if e.breaking_capacity_ka * 1000 >= needed - 1e-6]
        if not enough:
            unchecked.append(
                "catalogue: no reference matches this device (rating, curve, poles, "
                "breaking capacity)"
            )
            return None
        chosen = min(enough, key=lambda e: e.breaking_capacity_ka)  # stable: catalogue order
        checks.append(
            Check(
                "breaking_capacity",
                f"{chosen.reference}: {_fmt(chosen.breaking_capacity_ka)} kA",
                f'≥ I"k3 max = {needed / 1000:.1f} kA',
                True,
            )
        )
        return chosen

    def _hot_impedance(self, cables: Sequence[_Cable]) -> complex:
        """Phase conductor impedance of ``cables`` in series, hot."""
        return sum(
            (
                cable_impedance_hot(
                    m.resistance_ohm_per_km,
                    m.reactance_ohm_per_km,
                    m.length_m,
                    OPERATING_TEMPERATURE_C[c.laying.insulation],
                    m.parallel,
                )
                for c in cables
                for m in (self.cable_model(c),)
            ),
            complex(0, 0),
        )

    def _ups(
        self, cable: _Cable, device: Device, checks: list[Check], unchecked: list[str]
    ) -> float | None:
        """Checks on the UPS on battery: its loading, and that each device
        downstream trips instantaneously on the inverter's limited fault
        current. Returns the minimum fault current at the circuit's end.

        The inverter is a source of impedance U / I limited: Zs = Un/(√3·Ilim)
        for three-phase faults, U0/Ilim for phase-to-neutral ones, so the
        current never exceeds the limit. Moduli are added (a safe bound), and
        the phase-to-neutral loop counts the neutral as long as the phase
        conductor and of the same section, as the engine sizes it.
        """
        u = self.project.ups
        if u is None:
            return None
        if u.board not in self.boards:
            raise InvalidInputError(f"The UPS supplies an unknown board {u.board!r}")
        if min(u.rated_power_va, u.sc_current_a) <= 0:
            raise InvalidInputError("UPS power and fault current must be positive")
        if u.sc_duration_ms is not None and u.sc_duration_ms <= 0:
            raise InvalidInputError("UPS fault current duration must be positive")
        path = self.path(cable.name)
        names = [c.name for c in path]
        if u.board not in names:
            return None
        p = self.project
        un = p.supply.nominal_voltage_v
        if cable.name == u.board:
            rated = u.rated_power_va / (math.sqrt(3) * un)
            checks.append(
                Check(
                    "ups_loading",
                    f"IB = {cable.ib:.1f} A",
                    f"≤ In UPS = {rated:.1f} A",
                    cable.ib <= rated + 1e-9,
                )
            )
            return u.sc_current_a
        c_min = load_table(C_TABLE).lookup(
            nominal_voltage_range=LV_RANGE[p.supply.lv_tolerance_percent], case="cmin"
        )
        zc = abs(self._hot_impedance(path[names.index(u.board) + 1 :]))
        if cable.kind == "load" and cable.system is not SystemType.THREE_PHASE:
            current = c_min * p.u0_v / (p.u0_v / u.sc_current_a + 2 * zc)
            fault = "I1 min"
        else:
            ik3 = c_min * un / (math.sqrt(3) * (un / (math.sqrt(3) * u.sc_current_a) + zc))
            current = math.sqrt(3) / 2 * ik3
            fault = "Ik2 min"
        trips = current >= device.trip_current_a - 1e-9
        checks.append(
            Check(
                "ups_fault_trip",
                f"{fault} = {current:.0f} A",
                f"≥ Ia = {device.trip_current_a:.0f} A",
                trips,
            )
        )
        bound = self._bound_ms(device, current) if trips else None
        if trips and u.sc_duration_ms is not None and bound is not None:
            checks.append(
                Check(
                    "ups_hold_time",
                    f"t = {_fmt(u.sc_duration_ms)} ms",
                    f"≥ {_fmt(bound)} ms",
                    u.sc_duration_ms >= bound - 1e-9,
                )
            )
        elif trips:
            unchecked.append(
                "UPS: the inverter must hold its fault current until the device trips "
                "(hold time on the data sheet, clearing time on the device curve)"
            )
        return current

    def _bound_ms(self, device: Device, current_a: float) -> float | None:
        """Upper bound of the clearing time at ``current_a``, when one is reliable."""
        if (
            device.kind == "mcb"
            and device.curve in INSTANTANEOUS_BOUND_CURVES
            and current_a >= device.trip_current_a
        ):
            return INSTANTANEOUS_BOUND_MS
        return None

    def _arc_flash(
        self,
        cable: _Cable,
        device: Device,
        ik: tuple[float, float] | None,
        unchecked: list[str],
    ) -> dict[str, object]:
        """Arc flash at a board, for its maximum and minimum Ik.

        Arc durations the engineer gives apply to the maximum Ik; an empty one,
        and both at the minimum Ik, are derived from the incoming device only
        where IEC 60898-1 bounds them. The larger energy is kept.
        """
        board = self.boards.get(cable.name) if cable.kind == "board" else None
        data = board.arc_flash if board is not None else None
        if data is None:
            return {}
        if ik is None:
            return {"arc_flash_refused": "no short-circuit current at this board"}
        voltage = self.project.supply.transformer_lv_voltage_v  # no-load: Voc

        def study(ibf_a: float, t: float, t_min: float | None) -> ArcFlashStudy:
            return ieee1584_arc_flash(
                voltage,
                ibf_a / 1000,
                data.gap_mm,
                data.working_distance_mm,
                data.electrodes,
                t,
                t_min,
                data.enclosure,
            )

        def durations(
            ibf_a: float, given: tuple[float | None, float | None]
        ) -> tuple[float | None, float | None, bool]:
            probe = study(ibf_a, 1.0, 1.0)
            arcing = probe.arcing_current.value * 1000
            reduced = probe.reduced_arcing_current.value * 1000
            t = given[0] if given[0] is not None else self._bound_ms(device, arcing)
            t_min = given[1] if given[1] is not None else self._bound_ms(device, reduced)
            derived = (given[0] is None and t is not None) or (
                given[1] is None and t_min is not None
            )
            return t, t_min, derived

        try:
            t, t_min, derived = durations(
                ik[0], (data.arc_duration_ms, data.reduced_arc_duration_ms)
            )
            if t is None:
                probe = study(ik[0], 1.0, None)
                return {
                    "arc_flash_refused": (
                        "give the clearing time of the incoming device at the arcing current "
                        f"Iarc = {probe.arcing_current.value:.2f} kA (read on its curve)"
                    )
                }
            best = study(ik[0], t, t_min)
        except ElecEngineError as error:
            return {"arc_flash_refused": str(error)}
        case, used = "max", (t, t_min)
        if not math.isnan(ik[1]):
            try:
                lt, lt_min, lderived = durations(ik[1], (None, None))
                if lt is None or lt_min is None:
                    unchecked.append(
                        f"arc flash at the minimum Ik ({ik[1] / 1000:.2f} kA): the arc is "
                        "weaker and the device may be slower; give its clearing times there"
                    )
                else:
                    low = study(ik[1], lt, lt_min)
                    if low.incident_energy.value > best.incident_energy.value:
                        best, case, used, derived = low, "min", (lt, lt_min), lderived
            except ElecEngineError as error:
                unchecked.append(f"arc flash at the minimum Ik: {error}")
        lowest = best.reduced_arcing_current.value * 1000
        if lowest < device.trip_current_a:
            unchecked.append(
                f"arc flash: the reduced arcing current ({lowest / 1000:.2f} kA) is below "
                f"the instantaneous trip of the incoming device ({device.trip_current_a:.0f} A): "
                "its clearing time is on the inverse-time part of the curve"
            )
        if derived:
            self.sources.extend(INSTANTANEOUS_BOUND_SOURCES)
        return {
            "arc_flash": best,
            "arc_flash_ik_case": case,
            "arc_flash_durations_ms": used,
            "arc_flash_durations_derived": derived,
        }

    def _element(
        self,
        cable: _Cable,
        sc: dict[str | None, tuple[float, float]],
        sc_error: str | None,
    ) -> Element:
        p = self.project
        base = {
            "name": cable.name,
            "kind": cable.kind,
            "parent": cable.parent,
            "ib_a": cable.ib,
            "length_m": cable.length_m,
        }
        upstream = [c for c in self.path(cable.name)[:-1] if c.refused]
        if cable.refused or upstream:
            reason = cable.refused or f"upstream cable {upstream[0].name!r} refused"
            return Element(**base, refused=reason)  # type: ignore[arg-type]
        assert cable.device is not None
        breaking = sc.get(cable.parent, (math.nan, math.nan))[0] if not sc_error else math.nan
        device = replace(
            cable.device,
            breaking_capacity_needed_a=None if math.isnan(breaking) else breaking,
        )
        checks = [
            Check(
                "ib_le_in",
                f"IB = {cable.ib:.1f} A",
                f"≤ In = {_fmt(device.rating_a)} A",
                cable.ib <= device.rating_a + 1e-9,
            ),
            *(
                [
                    Check(
                        "neutral_current",
                        f"IN = {abs(cable.neutral):.1f} A",
                        f"≤ Iz = {cable.iz:.1f} A",
                        abs(cable.neutral) <= cable.iz + 1e-9,
                    )
                ]
                if cable.kind == "board" and abs(cable.neutral) > 1e-9
                else []
            ),
            Check(
                "section",
                f"S = {_label(cable.parallel, cable.section)} mm², Iz = {cable.iz:.1f} A",
                f"Iz ≥ In = {_fmt(device.rating_a)} A",
                cable.iz >= device.rating_a - 1e-9,
                tuple(cable.traces[:1]),
            ),
        ]
        unchecked = list(cable.unchecked)
        if cable.parallel > 1:
            unchecked.append(
                "parallel cables: same length, section and routing (equal current sharing)"
            )
        total = self.total_drop(cable.name)
        limit = cable.limit
        if cable.kind == "load":
            assert limit is not None
            checks.append(
                Check(
                    "voltage_drop",
                    f"ΔU = {total:.2f} %",
                    f"≤ {_fmt(limit)} %",
                    total <= limit + 1e-9,
                )
            )
        corrections = list(cable.corrections)
        starting: float | None = None
        load = self.loads.get(cable.name)
        if load is not None and load.starting_current_ratio is not None:
            starting = self.starting_drop(load)
            if starting is None:
                unchecked.append("motor starting: cos φ at start needed")
            elif load.starting_drop_limit_percent is None:
                unchecked.append("motor starting: acceptable drop to set")
            else:
                ok = starting <= load.starting_drop_limit_percent + 1e-9
                checks.append(
                    Check(
                        "starting_drop",
                        f"ΔU start = {starting:.2f} %",
                        f"≤ {_fmt(load.starting_drop_limit_percent)} %",
                        ok,
                    )
                )
                if not ok:
                    corrections.append(Correction("starting_drop_unresolved"))
        if cable.sc_lmax is not None:
            ok = cable.length_m <= cable.sc_lmax
            checks.append(
                Check(
                    "sc_length",
                    f"L = {_fmt(cable.length_m)} m",
                    f"≤ Lmax = {cable.sc_lmax:.0f} m",
                    ok,
                )
            )
            if not ok:
                corrections.append(Correction("short_circuit_unresolved"))
        if p.earthing is Earthing.TN:
            if cable.lmax is not None:
                ok = cable.length_m <= cable.lmax
                checks.append(
                    Check(
                        "tn_length",
                        f"L = {_fmt(cable.length_m)} m",
                        f"≤ Lmax = {cable.lmax:.0f} m",
                        ok,
                    )
                )
                if not ok:
                    corrections.append(Correction("fault_protection_unresolved"))
        elif p.earthing is Earthing.TT:
            if p.rcd_residual_current_a is None or p.earth_resistance_ohm is None:
                unchecked.append("TT: RA and IΔn needed")
            else:
                ra_max = tt_max_earth_resistance(p.rcd_residual_current_a).value
                checks.append(
                    Check(
                        "tt_earth_resistance",
                        f"RA = {_fmt(p.earth_resistance_ohm)} Ω",
                        f"≤ {ra_max:.0f} Ω",
                        p.earth_resistance_ohm <= ra_max,
                    )
                )
        else:
            unchecked.append("IT: second-fault check needs the network data")
        if cable.kind == "load" and limit is not None and total > limit + 1e-9:
            corrections.append(Correction("voltage_drop_unresolved"))
        alternative = self._device_alternative(cable, device)
        if alternative is not None:
            corrections.append(alternative)
        rcd = self._rcd_alternative(cable)
        if rcd is not None:
            corrections.append(rcd)
        unchecked.append("thermal withstand: I²t of the device (manufacturer data)")
        self._dwelling_checks(cable, device, checks, unchecked)
        if cable.kind == "board" and cable.parent is None and p.transformers > 1:
            unchecked.append(
                "transformers in parallel: same ratio, vector group and short-circuit voltage "
                "(rating plates)"
            )
        backup_ik = self._backup(cable, device, checks, unchecked)
        ups_ik = self._ups(cable, device, checks, unchecked)
        reference = self._reference(cable, device, checks, unchecked)
        ik = sc.get(cable.name) if cable.kind == "board" else None
        selectivity = self._selectivity(cable, device, sc)
        if sc_error:
            unchecked.append(f"short-circuit currents: {sc_error}")
        arc = self._arc_flash(cable, device, ik, unchecked)
        return Element(
            **base,  # type: ignore[arg-type]
            device=device,
            section_mm2=cable.section,
            parallel=cable.parallel,
            pe_mm2=simplified_pe_section(cable.section).value,
            iz_a=cable.iz,
            drop_percent=cable.drop,
            drop_from_origin_percent=total,
            drop_limit_percent=limit if cable.kind == "load" else None,
            max_length_m=cable.lmax,
            starting_drop_percent=starting,
            short_circuit_max_length_m=cable.sc_lmax,
            selectivity=selectivity,
            phase=cable.phase,
            phase_assigned=cable.phase_assigned,
            phase_currents_a=cable.phase_currents if cable.kind == "board" else None,
            neutral_current_a=abs(cable.neutral) if cable.kind == "board" else None,
            active_kw=cable.p_w / 1000 if cable.kind == "board" else None,
            reactive_kvar=cable.q_var / 1000 if cable.kind == "board" else None,
            apparent_kva=math.hypot(cable.p_w, cable.q_var) / 1000
            if cable.kind == "board"
            else None,
            ik3_max_a=ik[0] if ik else None,
            ik3_motors_a=self.motor_ik.get(cable.name) if cable.kind == "board" else None,
            ik3_min_a=ik[1] if ik else None,
            **arc,  # type: ignore[arg-type]
            backup_ik3_min_a=backup_ik,
            ups_ik_min_a=ups_ik,
            reference=reference,
            checks=tuple(checks),
            corrections=tuple(corrections),
            unchecked=tuple(unchecked),
        )


def design_project(project: Project) -> ProjectResult:
    """Propose and check the whole single-line diagram."""
    design = _Design(project)
    design.build()
    design.currents()
    design.devices()
    design.design()
    return design.result()


def summary(elements: Sequence[Element]) -> dict[str, int]:
    return {
        "elements": len(elements),
        "compliant": sum(e.compliant for e in elements),
        "refused": sum(e.refused is not None for e in elements),
        "corrections": sum(
            not c.key.startswith("alternative_") for e in elements for c in e.corrections
        ),
    }
