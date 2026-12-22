"""Guided sizing of one circuit, for a user who knows a single figure of the load.

The user gives what is written on the appliance (its current, or its apparent,
active or useful power) and answers plain questions: supply, length, where the
cable runs. The module chains the checks of the engine:

1. design current IB from the figure known;
2. circuit-breaker of the next preferred rating In ≥ IB (up to 125 A), or an
   adjustable one set at Ir ≥ IB above;
3. smallest section with Iz ≥ In (IEC 60364-5-52), then raised until the
   voltage drop, the far-end short circuit and, unless the system is known to be
   TT, the protection of persons in TN all hold;
4. for a French dwelling, the minimum section and largest breaker of
   NF C 15-100 for the circuit.

5. the breaking capacity: the three-phase short-circuit current at the board
   (IEC 60909-0), from what the user knows: the current itself, the rating of
   the transformer, or only the incoming cable. Whatever is unknown is left out
   of the impedance, which can only raise the current: network upstream without
   limit, transformer without losses and with 4 % impedance (the lowest of the
   usual values), and no transformer at all when only the cable is known. With
   none of these the check is not made, and ``unchecked`` says so.

What the user does not know is never hidden. Either no value is needed (without
a power factor, the voltage drop uses its upper bound |Z| · I), or a value on
the safe side is used and listed in ``assumptions`` with its origin, or the
sizing stops and ``Needs`` says which figure to read on the nameplate.

Motors: rated current of three-phase motors at 400 V when only the useful power
is known, the larger of two free sources that agree (Schneider Electric EIG,
"Induction motors"; ABB MC4000 motor starter tables, 400 V). The Schneider row
for 15 kW (39 A, above its own 18.5 kW value) is a misprint and only the ABB
value, 30 A, is kept. Above 30 kW only one source was found: the nameplate
current is asked for. Same for single-phase motors.

A motor start would trip a C curve too often: motors get a D curve. Its upper
bound, 20 In, also covers a motor protection circuit-breaker (instantaneous
release at 13 times the top of its range at Siemens, up to 15 at ABB, 18 with a
20 % tolerance), so the lengths checked hold with either device.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from enum import StrEnum

from elec_engine.calculations.design_current import SystemType, design_current
from elec_engine.calculations.fault_protection import (
    CURVE_MULTIPLE,
    Curve,
    short_circuit_max_length,
    tn_max_length,
    trip_current_iec_60947,
)
from elec_engine.core.citation import Source, Traced
from elec_engine.core.errors import (
    DisputedNormativeDataError,
    InvalidInputError,
    MissingNormativeDataError,
)
from elec_engine.data.tables import load_table
from elec_engine.reports.project import (
    DEFAULT_MAGNETIC_MULTIPLE,
    MCB_LIMIT_A,
    PREFERRED_RATINGS_A,
    RATING_SOURCES,
)
from elec_engine.standards.iec.cable_sizing import (
    SECTIONS,
    Installation,
    select_section,
)
from elec_engine.standards.iec.protective_conductor import simplified_pe_section
from elec_engine.standards.iec.short_circuit import Cable, lv_three_phase_max
from elec_engine.standards.iec.voltage_drop import (
    DEFAULT_REACTANCE_MOHM_PER_M,
    VoltageDropCheck,
    check_voltage_drop,
)

MAX_SECTION = 240.0
PRUDENT_POWER_FACTOR = 0.8
TRANSFORMER_UKR_PERCENT = 4.0
UNLIMITED_POWER_VA = 1e12
UNLIMITED_FEEDER_A = 1e9
# Usual breaking capacities to IEC 60898-1, whose scope stops at 25 kA.
ICN_STEPS_KA = (4.5, 6, 10, 15, 20, 25)
MOTOR_MAGNETIC_MULTIPLE = 13.0  # adjustable breakers above 125 A, as motor breakers
BUNCHED = "1. bunched in air, on a surface, embedded or enclosed (methods A to F)"
DUCTS_TOUCHING = "multi-core cables, one per duct: ducts touching"
SUPPLY_ROW = {
    "public": "A: supplied directly from a public LV distribution system",
    "private": "B: supplied from a private LV supply",
}

POWER_FACTOR_SOURCE = Source(
    "Schneider Electric, Electrical Installation Guide",
    "wiki edition",
    "Practical values of power factor",
)
MOTOR_SOURCES = (
    Source(
        "Schneider Electric, Electrical Installation Guide",
        "wiki edition",
        "Induction motors: rated operational currents, 400 V",
    ),
    Source("ABB, MC4000 motor starter tables", "400 V, 100 kA", "rated output and current"),
)
MOTOR_BREAKER_SOURCES = (
    Source("ABB, Manual motor starters", "9AKK106354A1394", "MS116, MS132: Ii up to 15 · In"),
    Source("Siemens, 3RV2021-4BA10", "online", "N-release 260 A for a 13 to 20 A range"),
)
TRANSFORMER_SOURCE = Source(
    "Schneider Electric, Electrical Installation Guide",
    "wiki edition",
    "Fig. G33: Usc 4 % (oil-immersed, 50 to 750 kVA), 6 % for the others",
)
ICN_SOURCE = Source(
    "Schneider Electric blog, IEC 60898-1 and IEC 60947-2: tale of two standards",
    "2014-02-06",
    "Icn up to 25 kA, marked in amperes in a rectangle",
)
RCD_SOURCE = Source(
    "Schneider Electric, Electrical Installation Guide",
    "wiki edition",
    "Additional protection: High sensitivity RCDs (citing IEC 60364-4-41)",
)
RCD_DWELLING_SOURCE = Source(
    "123elec, Norme du disjoncteur différentiel (NF C 15-100)",
    "online, accessed 2026-12-22",
    "30 mA on every dwelling circuit; type A for cooking",
)

# kW: A at 400 V, three-phase; the larger of the two sources.
MOTOR_CURRENT_400V: dict[float, float] = {
    0.18: 0.64,
    0.25: 0.88,
    0.37: 1.22,
    0.55: 1.5,
    0.75: 2,
    1.1: 2.7,
    1.5: 3.6,
    2.2: 5,
    3: 6.6,
    4: 8.5,
    5.5: 11.5,
    7.5: 15.5,
    11: 22,
    15: 30,
    18.5: 37,
    22: 44,
    30: 60,
}


class Known(StrEnum):
    CURRENT = "current"  # A
    APPARENT = "apparent"  # VA
    ACTIVE = "active"  # W drawn from the supply
    USEFUL = "useful"  # W delivered (motor shaft)


class Receiver(StrEnum):
    HEATING = "heating"
    COOKING = "cooking"
    LIGHTING = "lighting"
    SOCKETS = "sockets"
    MOTOR = "motor"
    OTHER = "other"


class Origin(StrEnum):
    """What the user knows of the supply, for the short-circuit current."""

    UNKNOWN = "unknown"
    GRID = "grid"  # the incoming cable
    TRANSFORMER = "transformer"  # its rating, and the incoming cable if known
    KNOWN = "known"  # the short-circuit current at the board


class Place(StrEnum):
    """Where the cable runs, in plain words, and its reference method."""

    UNKNOWN = "unknown"
    INSULATED_WALL = "insulated_wall"
    CONDUIT = "conduit"
    SURFACE = "surface"
    TRAY = "tray"
    BURIED = "buried"


METHOD = {
    Place.UNKNOWN: "A2",
    Place.INSULATED_WALL: "A2",
    Place.CONDUIT: "B2",
    Place.SURFACE: "C",
    Place.TRAY: "E",
    Place.BURIED: "D1",
}
DWELLING_CIRCUIT = {
    Receiver.LIGHTING: "lighting",
    Receiver.SOCKETS: "sockets 16 A on 2.5 mm²",
    Receiver.HEATING: "electric heating up to 4500 W",
    Receiver.COOKING: "cooking hob or cooker, single-phase",
}
DWELLING_HEATING_LIMIT_W = 4500.0


@dataclass(frozen=True, slots=True)
class GuidedRequest:
    known: Known
    value: float
    phases: int
    voltage_v: float  # between lines in three-phase, phase to neutral in single-phase
    length_m: float
    receiver: Receiver = Receiver.OTHER
    power_factor: float | None = None
    efficiency: float | None = None
    place: Place = Place.UNKNOWN
    circuits_together: int = 1
    ambient_temperature_c: float = 30
    conductor_material: str = "copper"
    insulation: str = "PVC"
    supply: str = "public"
    earthing: str = "unknown"  # TT, TN or unknown
    upstream_drop_percent: float = 0.0
    dwelling: bool = False  # French dwelling, NF C 15-100
    origin: Origin = Origin.UNKNOWN
    short_circuit_ka: float | None = None  # at the board
    transformer_kva: float | None = None
    incoming_length_m: float | None = None
    incoming_section_mm2: float | None = None
    incoming_material: str = "copper"
    breaker_capacity_ka: float | None = None  # marked on a breaker already there


@dataclass(frozen=True, slots=True)
class Message:
    """A sentence for the user: its key, translated by the client, and its values."""

    key: str
    params: tuple[tuple[str, str], ...] = ()
    sources: tuple[Source, ...] = ()


@dataclass(frozen=True, slots=True)
class Option:
    """One section compared with the one chosen."""

    section_mm2: float
    capacity_a: float
    drop_percent: float  # from the origin
    losses_w: float  # heat in the cable at full load
    max_length_m: float
    compliant: bool
    failures: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class GuidedResult:
    current: Traced[float]
    device_kind: str  # "mcb" or "adjustable"
    rating_a: float
    curve: str | None
    magnetic_setting_a: float | None
    section_mm2: float
    pe_mm2: float
    method: str
    capacity: Traced[float]
    drop: Traced[float]  # of this cable
    drop_total_percent: float
    drop_limit: Traced[float]
    max_length_m: float
    short_circuit: Traced[float] | None  # kA at the board; None: not enough data
    breaking_capacity_ka: float | None  # to buy at least
    options: tuple[Option, ...]
    checks: tuple[tuple[str, float, float, bool], ...]  # key, value, limit, holds
    assumptions: tuple[Message, ...]
    reasons: tuple[Message, ...]
    advice: tuple[Message, ...]
    unchecked: tuple[str, ...]
    sources: tuple[Source, ...]
    compliant: bool = field(init=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "compliant", all(c[3] for c in self.checks))


@dataclass(frozen=True, slots=True)
class Needs:
    """The sizing stops: the figure to give, instead of a guess."""

    key: str
    params: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True, slots=True)
class _Evaluated:
    vd: VoltageDropCheck
    option: Option
    sources: tuple[Source, ...]


def _g(value: float) -> str:
    return f"{value:.4g}"


def _validate(r: GuidedRequest) -> None:
    numbers = (r.value, r.voltage_v, r.length_m)
    if not all(math.isfinite(x) and x > 0 for x in numbers):
        raise InvalidInputError("The figure of the load, the voltage and the length are positive")
    if r.phases not in (1, 3):
        raise InvalidInputError("1 or 3 phases")
    for x in (r.power_factor, r.efficiency):
        if x is not None and not 0 < x <= 1:
            raise InvalidInputError("Power factor and efficiency are in ]0, 1]")
    if r.supply not in SUPPLY_ROW or r.earthing not in ("TT", "TN", "unknown"):
        raise InvalidInputError("Unknown supply or earthing system")
    if not 0 <= r.upstream_drop_percent < 100:
        raise InvalidInputError("The upstream voltage drop is a percentage")
    for x in (
        r.short_circuit_ka,
        r.transformer_kva,
        r.incoming_length_m,
        r.incoming_section_mm2,
        r.breaker_capacity_ka,
    ):
        if x is not None and not (math.isfinite(x) and x > 0):
            raise InvalidInputError("The figures of the supply are positive")


def _current(r: GuidedRequest, assumptions: list[Message]) -> Traced[float] | Needs:
    k = math.sqrt(3) if r.phases == 3 else 1.0
    root = "√3 · " if r.phases == 3 else ""
    system = SystemType.THREE_PHASE if r.phases == 3 else SystemType.SINGLE_PHASE
    if r.known is Known.CURRENT:
        return Traced(r.value, "A", "I read on the appliance")
    if r.known is Known.APPARENT:
        return Traced(
            r.value / (k * r.voltage_v),
            "A",
            f"I = S / ({root}U)",
            inputs=(("S", f"{_g(r.value)} VA"), ("U", f"{_g(r.voltage_v)} V")),
        )
    pf = r.power_factor
    if r.known is Known.USEFUL and r.efficiency is None:
        if r.receiver is not Receiver.MOTOR:
            return Needs("efficiency")
        if r.phases == 1:
            return Needs("motor_single_phase")
        if not 380 <= r.voltage_v <= 415:
            return Needs("motor_voltage")
        kw = r.value / 1000
        size = next((s for s in MOTOR_CURRENT_400V if s >= kw * (1 - 1e-9)), None)
        if size is None:
            return Needs("motor_large", (("kw", _g(max(MOTOR_CURRENT_400V))),))
        amps = MOTOR_CURRENT_400V[size] * 400 / r.voltage_v
        assumptions.append(
            Message("motor_table", (("kw", _g(size)), ("a", _g(amps))), MOTOR_SOURCES)
        )
        return Traced(
            amps,
            "A",
            "typical rated current of a three-phase motor, · 400 / U",
            MOTOR_SOURCES,
            (("Pu", f"{_g(size)} kW"), ("U", f"{_g(r.voltage_v)} V")),
        )
    if pf is None:
        if r.receiver in (Receiver.HEATING, Receiver.COOKING):
            pf = 1.0
            assumptions.append(Message("pf_resistive", (("pf", "1"),), (POWER_FACTOR_SOURCE,)))
        else:
            pf = PRUDENT_POWER_FACTOR
            assumptions.append(Message("pf_prudent", (("pf", _g(pf)),), (POWER_FACTOR_SOURCE,)))
    if r.known is Known.ACTIVE:
        return design_current(r.value, r.voltage_v, system, pf)
    assert r.efficiency is not None
    return Traced(
        r.value / (k * r.voltage_v * pf * r.efficiency),
        "A",
        f"I = Pu / ({root}U · cos φ · η)",
        inputs=(
            ("Pu", f"{_g(r.value)} W"),
            ("U", f"{_g(r.voltage_v)} V"),
            ("cos φ", _g(pf)),
            ("η", _g(r.efficiency)),
        ),
    )


def _short_circuit(r: GuidedRequest, assumptions: list[Message]) -> Traced[float] | None:
    """Largest three-phase short-circuit current at the board (kA), or None.

    Also kept for a single-phase circuit: its phase-to-neutral fault is weaker
    along a cable, where the loop counts both conductors.
    """
    if r.origin is Origin.KNOWN and r.short_circuit_ka is not None:
        return Traced(r.short_circuit_ka, "kA", "Ik given for the board")
    cable = None
    if r.incoming_length_m is not None and r.incoming_section_mm2 is not None:
        table = load_table("iec_60228.conductor_resistance")
        r20 = table.lookup(
            conductor_material=r.incoming_material, cross_section=r.incoming_section_mm2
        )
        cable = Cable(r20, DEFAULT_REACTANCE_MOHM_PER_M, r.incoming_length_m)
    if r.origin is Origin.TRANSFORMER and r.transformer_kva is not None:
        power = r.transformer_kva * 1000
        assumptions.append(Message("sc_transformer", sources=(TRANSFORMER_SOURCE,)))
        if cable is None:
            assumptions.append(Message("sc_at_transformer"))
    elif r.origin is Origin.GRID and cable is not None:
        power = UNLIMITED_POWER_VA
        assumptions.append(Message("sc_cable_only"))
    else:
        return None
    un = r.voltage_v if r.phases == 3 else r.voltage_v * math.sqrt(3)
    result, factors = lv_three_phase_max(
        20_000,
        UNLIMITED_FEEDER_A,
        power,
        un,
        TRANSFORMER_UKR_PERCENT,
        0.0,
        un,
        cables=(cable,) if cable else (),
    )
    inputs = [("U", f"{_g(un)} V")]
    if r.origin is Origin.TRANSFORMER:
        inputs += [("S", f"{_g(power / 1000)} kVA"), ("ukr", f"{TRANSFORMER_UKR_PERCENT:g} %")]
    if cable is not None:
        inputs.append(
            ("cable", f"{r.incoming_length_m:g} m, {r.incoming_section_mm2:g} mm² per phase")
        )
    sources = result.ik3.sources + tuple(s for f in factors for s in f.sources)
    return Traced(
        result.ik3.value / 1000,
        "kA",
        result.ik3.formula,
        tuple(dict.fromkeys(sources)),
        tuple(inputs),
    )


def _breaking_capacity(ik_ka: float, mcb: bool) -> float:
    """Smallest usual rating that covers ``ik_ka``; beyond them, the next whole kA."""
    if mcb:
        step = next((s for s in ICN_STEPS_KA if s >= ik_ka - 1e-9), None)
        if step is not None:
            return step
    return float(math.ceil(ik_ka - 1e-9))


def _installation(r: GuidedRequest) -> Installation:
    buried = r.place is Place.BURIED
    group = None
    if r.circuits_together > 1:
        group = DUCTS_TOUCHING if buried else BUNCHED
    return Installation(
        method=METHOD[r.place],
        conductor_material=r.conductor_material,
        insulation=r.insulation,
        loaded_conductors=3 if r.phases == 3 else 2,
        ambient_temperature_c=r.ambient_temperature_c,
        circuits_in_group=r.circuits_together,
        grouping_arrangement=group,
    )


def _evaluate(
    r: GuidedRequest, ib: float, rating: float, trip: float, section: float
) -> _Evaluated:
    """Every check for one section; ``section`` may be below what Iz needs."""
    inst = _installation(r)
    # A tiny current returns the capacity of that very section, whatever In.
    choice = select_section(1e-3, inst, minimum_section_mm2=section)
    size = choice.cross_section_mm2
    iz = choice.capacity.value
    system = SystemType.THREE_PHASE if r.phases == 3 else SystemType.SINGLE_PHASE
    rho = load_table("iec_60364_5_52.voltage_drop_resistivity").lookup(
        conductor_material=r.conductor_material
    )
    resistance = rho * 1000 / size  # mΩ/m
    pf = r.power_factor
    if pf is None:
        if r.receiver in (Receiver.HEATING, Receiver.COOKING):
            pf = 1.0
        else:  # the power factor that gives the largest drop: R cos φ + X sin φ = |Z|
            pf = resistance / math.hypot(resistance, DEFAULT_REACTANCE_MOHM_PER_M)
    vd = check_voltage_drop(
        ib,
        r.length_m,
        r.voltage_v,
        system,
        r.conductor_material,
        size,
        pf,
        SUPPLY_ROW[r.supply],
        "lighting" if r.receiver is Receiver.LIGHTING else "other uses",
    )
    total = r.upstream_drop_percent + vd.drop.percent.value
    limit = vd.limit.value
    u0 = r.voltage_v / math.sqrt(3) if r.phases == 3 else r.voltage_v
    sc = short_circuit_max_length(size, trip, r.conductor_material, u0)
    sources = sc.sources
    room = max(limit - r.upstream_drop_percent, 0.0)
    lengths = [r.length_m * room / vd.drop.percent.value, sc.value]
    failures: list[str] = []
    if iz < rating - 1e-9:
        failures.append("capacity")
    if total > limit + 1e-9:
        failures.append("voltage_drop")
    if r.length_m > sc.value:
        failures.append("short_circuit")
    if r.earthing != "TT":
        pe = simplified_pe_section(size)
        tn = tn_max_length(size, pe.value, trip, r.conductor_material, u0)
        sources += tn.sources + pe.sources
        lengths.append(tn.value)
        if r.length_m > tn.value:
            failures.append("persons")
    losses = (3 if r.phases == 3 else 2) * resistance / 1000 * r.length_m * ib**2
    option = Option(size, iz, total, losses, min(lengths), not failures, tuple(failures))
    return _Evaluated(vd, option, sources)


def _size(
    r: GuidedRequest, ib: float, rating: float, trip: float, minimum: float
) -> tuple[_Evaluated, tuple[str, ...]] | None:
    """Smallest section that passes, and why the one just below does not.

    A section whose capacity the sources dispute is passed over for the next
    larger one: the cable can be larger than needed, never smaller.
    """
    unconfirmed: DisputedNormativeDataError | MissingNormativeDataError | None = None
    blocked: tuple[str, ...] = ()
    last = 0.0
    for section in SECTIONS:
        if section > MAX_SECTION:
            break
        try:
            found = _evaluate(r, ib, rating, trip, section)
        except (DisputedNormativeDataError, MissingNormativeDataError) as error:
            unconfirmed = error
            continue
        size = found.option.section_mm2
        if size <= last or size > MAX_SECTION:
            continue  # section not made in this material
        last = size
        failures = found.option.failures + (("dwelling",) if size < minimum else ())
        if not failures:
            return found, blocked
        blocked = failures
    if last == 0 and unconfirmed is not None:
        raise unconfirmed
    return None


def _neighbour(
    r: GuidedRequest, ib: float, rating: float, trip: float, section: float
) -> Option | None:
    try:
        return _evaluate(r, ib, rating, trip, section).option
    except (DisputedNormativeDataError, MissingNormativeDataError):
        return None


def size_circuit(request: GuidedRequest) -> GuidedResult | Needs:
    r = request
    _validate(r)
    assumptions: list[Message] = []
    current = _current(r, assumptions)
    if isinstance(current, Needs):
        return current
    ib = current.value

    motor = r.receiver is Receiver.MOTOR
    curve = Curve.D if motor else Curve.C
    mcb = ib <= MCB_LIMIT_A
    if mcb:
        rating = next(x for x in PREFERRED_RATINGS_A if x >= ib - 1e-9)
        trip = CURVE_MULTIPLE[curve] * rating
        setting = None
    else:
        rating = float(math.ceil(ib))
        setting = (MOTOR_MAGNETIC_MULTIPLE if motor else DEFAULT_MAGNETIC_MULTIPLE) * rating
        trip = trip_current_iec_60947(setting)

    minimum = 0.0
    unchecked = ["thermal_stress"]
    ik = _short_circuit(r, assumptions)
    breaking = None if ik is None else _breaking_capacity(ik.value, mcb)
    if ik is None:
        unchecked.insert(0, "breaking_capacity")
    dwelling_breaker: Traced[float] | None = None
    if r.dwelling:
        circuit = DWELLING_CIRCUIT.get(r.receiver)
        over = r.receiver is Receiver.HEATING and (
            ib * r.voltage_v * (math.sqrt(3) if r.phases == 3 else 1)
            > DWELLING_HEATING_LIMIT_W * (1 + 1e-9)
        )
        if circuit is None or r.phases == 3 or over:
            unchecked.append("dwelling")
        else:
            table = load_table("nf_c_15_100.dwelling_min_section")
            minimum = table.lookup(circuit_type=circuit)
            limits = load_table("nf_c_15_100.dwelling_max_breaker")
            dwelling_breaker = Traced(
                limits.lookup(circuit_type=circuit),
                "A",
                "NF C 15-100, largest breaker",
                (limits.content.source, table.content.source),
            )

    sized = _size(r, ib, rating, trip, minimum)
    if sized is None:
        return Needs("too_large", (("a", _g(ib)),))
    found, blocked = sized
    option = found.option
    section = option.section_mm2
    capacity = select_section(rating, _installation(r), minimum_section_mm2=section).capacity

    if r.place is Place.UNKNOWN:
        assumptions.append(Message("place_unknown"))
    if r.earthing == "unknown":
        assumptions.append(Message("earthing_unknown"))
    if r.power_factor is None and r.receiver not in (Receiver.HEATING, Receiver.COOKING):
        assumptions.append(Message("drop_worst_case"))
    if r.upstream_drop_percent == 0:
        assumptions.append(Message("from_main_board"))

    reasons = [Message(f"raised_{key}") for key in blocked]
    checks: list[tuple[str, float, float, bool]] = [
        ("breaker", ib, rating, ib <= rating + 1e-9),
        ("capacity", rating, option.capacity_a, option.capacity_a >= rating - 1e-9),
        (
            "voltage_drop",
            option.drop_percent,
            found.vd.limit.value,
            option.drop_percent <= found.vd.limit.value + 1e-9,
        ),
        ("length", r.length_m, option.max_length_m, r.length_m <= option.max_length_m + 1e-6),
    ]
    if dwelling_breaker is not None:
        limit = dwelling_breaker.value
        checks.append(("dwelling_breaker", rating, limit, rating <= limit))

    if ik is not None and r.breaker_capacity_ka is not None:
        marked = r.breaker_capacity_ka
        checks.append(("breaking_capacity", ik.value, marked, ik.value <= marked + 1e-9))

    # The section just below and the one above, for comparison.
    options = [option]
    below = [s for s in SECTIONS if s < section]
    if below:
        lower = _neighbour(r, ib, rating, trip, below[-1])
        if lower is not None and lower.section_mm2 < section:
            if below[-1] < minimum:
                lower = replace(lower, compliant=False, failures=(*lower.failures, "dwelling"))
            options.insert(0, lower)
    above = [s for s in SECTIONS if section < s <= MAX_SECTION]
    if above:
        larger = _neighbour(r, ib, rating, trip, above[0])
        if larger is not None:
            options.append(larger)

    advice = _advice(r, ib, rating, trip, option, options, blocked, minimum, mcb)
    sources = (
        *(RATING_SOURCES if mcb else ()),
        *current.sources,
        *((ICN_SOURCE, *ik.sources) if ik else ()),
        *capacity.sources,
        *found.vd.drop.volts.sources,
        *found.sources,
        *(dwelling_breaker.sources if dwelling_breaker else ()),
        *(s for m in (*assumptions, *advice) for s in m.sources),
    )
    return GuidedResult(
        current=current,
        device_kind="mcb" if mcb else "adjustable",
        rating_a=rating,
        curve=curve.value if mcb else None,
        magnetic_setting_a=setting,
        section_mm2=section,
        pe_mm2=simplified_pe_section(section).value,
        method=METHOD[r.place],
        capacity=capacity,
        drop=found.vd.drop.percent,
        drop_total_percent=option.drop_percent,
        drop_limit=found.vd.limit,
        max_length_m=option.max_length_m,
        short_circuit=ik,
        breaking_capacity_ka=breaking,
        options=tuple(options),
        checks=tuple(checks),
        assumptions=tuple(assumptions),
        reasons=tuple(reasons),
        advice=tuple(advice),
        unchecked=tuple(unchecked),
        sources=tuple(dict.fromkeys(sources)),
    )


def _advice(
    r: GuidedRequest,
    ib: float,
    rating: float,
    trip: float,
    option: Option,
    options: list[Option],
    blocked: tuple[str, ...],
    minimum: float,
    mcb: bool,
) -> list[Message]:
    advice: list[Message] = []
    if r.receiver is Receiver.SOCKETS and rating <= 32:
        advice.append(Message("rcd_sockets", sources=(RCD_SOURCE,)))
    elif r.dwelling:
        key = "rcd_dwelling_type_a" if r.receiver is Receiver.COOKING else "rcd_dwelling"
        advice.append(Message(key, sources=(RCD_DWELLING_SOURCE,)))
    elif r.earthing == "TT":
        advice.append(Message("rcd_tt"))
    else:
        advice.append(Message("rcd_ask"))
    if r.receiver is Receiver.MOTOR:
        advice.append(Message("motor_protection", (("a", _g(ib)),), MOTOR_BREAKER_SOURCES))
    if r.dwelling and r.receiver in (Receiver.SOCKETS, Receiver.LIGHTING) and rating > 20:
        advice.append(Message("split_circuit"))
    if mcb and {"short_circuit", "persons"} & set(blocked) and r.receiver is not Receiver.MOTOR:
        gentler = _size(r, ib, rating, CURVE_MULTIPLE[Curve.B] * rating, minimum)
        if gentler and gentler[0].option.section_mm2 < option.section_mm2:
            advice.append(Message("curve_b", (("s", _g(gentler[0].option.section_mm2)),)))
    if r.insulation == "PVC":
        other = _size(replace(r, insulation="XLPE"), ib, rating, trip, minimum)
        if other and other[0].option.section_mm2 < option.section_mm2:
            advice.append(Message("xlpe", (("s", _g(other[0].option.section_mm2)),)))
    if r.place is Place.UNKNOWN:
        other = _size(replace(r, place=Place.SURFACE), ib, rating, trip, minimum)
        if other and other[0].option.section_mm2 < option.section_mm2:
            advice.append(Message("place_better", (("s", _g(other[0].option.section_mm2)),)))
    if r.phases == 1 and ib > 32:
        advice.append(Message("three_phase", (("a", _g(ib / 3)),)))
    larger = options[-1]
    if larger.section_mm2 > option.section_mm2:
        saved = option.losses_w - larger.losses_w
        advice.append(
            Message(
                "next_section",
                (
                    ("s", _g(larger.section_mm2)),
                    ("w", _g(saved)),
                    ("kwh", _g(saved)),  # W · 1000 h = kWh
                    ("drop", f"{larger.drop_percent:.2f}"),
                ),
            )
        )
    if rating - ib >= 1:
        advice.append(Message("reserve", (("a", _g(rating - ib)),)))
    return advice
