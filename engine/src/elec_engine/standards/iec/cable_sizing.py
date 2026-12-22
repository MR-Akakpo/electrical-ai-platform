"""Choice of cross-section by current-carrying capacity, IEC 60364-5-52.

Iz = I0 · k_temperature · k_soil · k_grouping, and the smallest section with
Iz ≥ In is kept (In: rated or setting current of the protective device, which
itself is ≥ IB). This is the overload condition of IEC 60364-4-43 for devices
whose conventional operating current I2 ≤ 1.45 · In (circuit-breakers to
IEC 60898-1 and IEC 60947-2).

gG fuses rated 16 A or more have I2 = If = 1.6 · In, so I2 ≤ 1.45 · Iz gives
Iz ≥ In · 1.6 / 1.45 (k3 = 1.10). Sources: Schneider Electric, Electrical
Installation Guide, "Practical values for a protective scheme" (k3 = 1.10 for
In ≥ 16 A) and its fuse catalogue CA908036E p. 2 (If = 1.6 In); VIOX, IEC 60269
fuse selection guide (If = 1.6 In). Below 16 A (If = 1.9 In for 4 A to 16 A in
the guide) no second free source was found: such fuses are refused.

Every factor comes from a derived table; a factor or a capacity that is not
confirmed stops the selection with an error naming the cell, never a guess.
Exact lookups only: no interpolation between tabulated temperatures.

Methods E, F and G (free air) use the E/F/G tables; a group of circuits on
trays or ladders takes rows 1, 4 or 5 of the grouping table (B.52.17). This
simplified table is kept on purpose: for single-core circuits it is more
conservative than the detailed tray tables (B.52.20, B.52.21), which are not
cross-checked yet. A group of spaced single-core cables (method G) is refused
for the same reason.

Third-harmonic currents (four-core and five-core cables, three loaded
conductors) follow IEC 60364-5-52 Annex E, factors from a cross-checked table:
up to 33 % the size is chosen on the phase current with a factor of 1 or
0.86; above 33 % on the neutral current IN = 3 · h · I, with 0.86 or 1. The
neutral current is computed from In, not IB: a little larger, so safer. On a
band boundary (15, 33, 45 %) both bands are checked and the larger section
is kept.

Voltage drop and short-circuit conditions are separate checks.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from elec_engine.core.citation import Traced
from elec_engine.core.errors import InvalidInputError
from elec_engine.data.tables import load_table

AIR_METHODS = ("A1", "A2", "B1", "B2", "C")
FREE_AIR_METHODS = ("E", "F", "G")
# Row keys of the grouping table allowed for methods E and F.
EF_GROUPING_ROWS = ("1.", "4.", "5.")
# (method, loaded conductors, single-core arrangement) -> arrangement key of the E/F/G table
EFG_KEYS: dict[tuple[str, int, str | None], str] = {
    ("E", 2, None): "E: multi-core, 2 loaded conductors",
    ("E", 3, None): "E: multi-core, 3 loaded conductors",
    ("F", 2, "touching"): "F: single-core, 2 loaded conductors, touching",
    ("F", 3, "trefoil"): "F: single-core, 3 loaded conductors, trefoil",
    ("F", 3, "flat touching"): "F: single-core, 3 loaded conductors, flat touching",
    ("G", 3, "flat spaced horizontally"): (
        "G: single-core, 3 loaded conductors, flat spaced horizontally"
    ),
    ("G", 3, "flat spaced vertically"): (
        "G: single-core, 3 loaded conductors, flat spaced vertically"
    ),
}
BURIED_METHODS = ("D1", "D2")
INSULATION_KEY = {"PVC": "PVC", "XLPE": "XLPE/EPR", "EPR": "XLPE/EPR"}
SECTIONS = (1.5, 2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120, 150, 185, 240, 300)
EFG_SECTIONS = SECTIONS + (400, 500, 630)
# Smallest aluminium conductor proposed. A prudent choice of the platform, not a
# normative minimum: the two free IEC 60228 sources list no aluminium class 2
# conductor below 10 mm², so its resistance, hence its voltage drop, is unknown.
# The smaller sizes of the ampacity tables are kept for reference only.
ALUMINIUM_MIN_SECTION_MM2 = 10.0


class ProtectiveDevice(StrEnum):
    CIRCUIT_BREAKER = "circuit_breaker"
    FUSE = "fuse"  # gG to IEC 60269, In >= 16 A


GG_FUSE_MIN_RATING_A = 16.0
GG_FUSING_FACTOR = 1.6  # If / In, gG fuses from 16 A


@dataclass(frozen=True, slots=True)
class Installation:
    method: str  # A1 ... D2, E, F, G
    conductor_material: str  # copper | aluminium
    insulation: str  # PVC | XLPE | EPR
    loaded_conductors: int  # 2 or 3
    ambient_temperature_c: float = 30  # air (A1 to C)
    ground_temperature_c: float = 20  # D1, D2
    soil_thermal_resistivity_k_m_per_w: float = 2.5  # D1, D2
    circuits_in_group: int = 1
    grouping_arrangement: str | None = None  # row (air) or spacing column (buried)
    single_core_arrangement: str | None = None  # F, G: touching, trefoil, flat touching, ...
    third_harmonic_percent: float | None = None  # share of the phase current, 4- or 5-core


@dataclass(frozen=True, slots=True)
class SectionChoice:
    cross_section_mm2: float
    capacity: Traced[float]  # Iz
    factors: tuple[Traced[float], ...]


def _check(inst: Installation) -> None:
    if inst.method not in AIR_METHODS + FREE_AIR_METHODS + BURIED_METHODS:
        raise InvalidInputError(f"Method {inst.method!r} is not covered (A1 to G)")
    if inst.insulation not in INSULATION_KEY:
        raise InvalidInputError(f"Unknown insulation {inst.insulation!r}")
    if inst.loaded_conductors not in (2, 3):
        raise InvalidInputError("Loaded conductors must be 2 or 3")
    if inst.circuits_in_group < 1:
        raise InvalidInputError("A group has at least one circuit")
    if inst.circuits_in_group > 1 and not inst.grouping_arrangement:
        raise InvalidInputError("A group of circuits needs its arrangement or spacing")
    if inst.method in FREE_AIR_METHODS:
        _efg_key(inst)
        if inst.circuits_in_group > 1:
            if inst.method == "G":
                raise InvalidInputError(
                    "Groups of spaced single-core cables (method G) are not covered yet"
                )
            assert inst.grouping_arrangement is not None
            if not inst.grouping_arrangement.startswith(EF_GROUPING_ROWS):
                raise InvalidInputError(
                    "Methods E and F take grouping rows 1, 4 or 5 (bunched, perforated tray, "
                    "ladder or cleats)"
                )
    elif inst.single_core_arrangement is not None:
        raise InvalidInputError("A single-core arrangement applies to methods F and G only")
    if inst.third_harmonic_percent is not None:
        if inst.method in ("F", "G") or inst.loaded_conductors != 3:
            raise InvalidInputError(
                "Harmonic factors apply to four-core and five-core cables with three loaded "
                "conductors"
            )
        if not 0 <= inst.third_harmonic_percent <= 100:
            raise InvalidInputError("The third-harmonic share is between 0 and 100 %")


HARMONIC_BANDS = (
    (0.0, 15.0, "0-15 %", "phase current"),
    (15.0, 33.0, "15-33 %", "phase current"),
    (33.0, 45.0, "33-45 %", "neutral current"),
    (45.0, 100.0, "> 45 %", "neutral current"),
)


def _harmonic_cases(
    inst: Installation, required_a: float, rated_current_a: float, data_dir: Path | None
) -> list[tuple[Traced[float], float]]:
    """(factor, current to carry) for each Annex E band that ``inst`` falls in."""
    h = inst.third_harmonic_percent
    if h is None:
        return []
    table = load_table("iec_60364_5_52.harmonic_reduction", data_dir)
    cases: list[tuple[Traced[float], float]] = []
    for low, high, band, basis in HARMONIC_BANDS:
        if not low <= h <= high:
            continue
        value = table.lookup(third_harmonic_band=band, size_selection_basis=basis)
        current = required_a if basis == "phase current" else 3 * h / 100 * rated_current_a
        factor = Traced(
            value=value,
            unit="1",
            formula="k_harmonic",
            sources=(table.content.source,),
            inputs=(("band", band), ("basis", basis), ("current to carry", f"{current:.1f} A")),
        )
        cases.append((factor, max(current, required_a) if basis == "neutral current" else current))
    return cases


def _efg_key(inst: Installation) -> str:
    key = EFG_KEYS.get((inst.method, inst.loaded_conductors, inst.single_core_arrangement))
    if key is None:
        allowed = sorted(
            f"{m}, {n} loaded, {a or 'multi-core'}" for m, n, a in EFG_KEYS if m == inst.method
        )
        raise InvalidInputError(
            f"Method {inst.method} with {inst.loaded_conductors} loaded conductors and "
            f"arrangement {inst.single_core_arrangement!r} is not tabulated; "
            f"choose one of: {'; '.join(allowed)}"
        )
    return key


def correction_factors(inst: Installation, data_dir: Path | None = None) -> list[Traced[float]]:
    """The factors that apply to ``inst``, each traced to its table."""
    _check(inst)
    insulation = INSULATION_KEY[inst.insulation]
    factors: list[Traced[float]] = []

    def traced(table_id: str, name: str, **at: object) -> Traced[float]:
        table = load_table(table_id, data_dir)
        value = table.lookup(**at)  # type: ignore[arg-type]
        return Traced(
            value=value,
            unit="1",
            formula=name,
            sources=(table.content.source,),
            inputs=tuple((k, str(v)) for k, v in at.items()),
        )

    if inst.method in AIR_METHODS + FREE_AIR_METHODS:
        factors.append(
            traced(
                "iec_60364_5_52.ambient_air_correction",
                "k_ambient",
                ambient_temperature=_tabulated(inst.ambient_temperature_c),
                insulation=insulation,
            )
        )
        if inst.circuits_in_group > 1:
            assert inst.grouping_arrangement is not None
            factors.append(
                traced(
                    "iec_60364_5_52.grouping_in_air",
                    "k_grouping",
                    arrangement=inst.grouping_arrangement,
                    number_of_circuits=inst.circuits_in_group,
                )
            )
    else:
        factors.append(
            traced(
                "iec_60364_5_52.ground_temperature_correction",
                "k_ground_temperature",
                ground_temperature=_tabulated(inst.ground_temperature_c),
                insulation=insulation,
            )
        )
        laying = "Cables in buried ducts" if inst.method == "D1" else "Cables direct in the ground"
        factors.append(
            traced(
                "iec_60364_5_52.soil_resistivity_correction",
                "k_soil",
                laying=laying,
                soil_thermal_resistivity=inst.soil_thermal_resistivity_k_m_per_w,
            )
        )
        if inst.circuits_in_group > 1:
            assert inst.grouping_arrangement is not None
            table_id = (
                "iec_60364_5_52.grouping_buried_ducts"
                if inst.method == "D1"
                else "iec_60364_5_52.grouping_buried_direct"
            )
            factors.append(
                traced(
                    table_id,
                    "k_grouping",
                    number_of_circuits=inst.circuits_in_group,
                    spacing=inst.grouping_arrangement,
                )
            )
    return factors


def select_section(
    rated_current_a: float,
    inst: Installation,
    device: ProtectiveDevice = ProtectiveDevice.CIRCUIT_BREAKER,
    data_dir: Path | None = None,
    minimum_section_mm2: float = 0.0,
) -> SectionChoice:
    """Smallest tabulated section with Iz ≥ In (circuit-breaker) or Iz ≥ 1.6 In / 1.45 (gG).

    ``minimum_section_mm2`` skips smaller sections, for a section raised for
    another reason (voltage drop, fault protection): Iz is then the chosen
    section's own capacity. Aluminium is never proposed below 10 mm².
    """
    if rated_current_a <= 0:
        raise InvalidInputError("Rated current must be positive")
    required = rated_current_a
    if device is ProtectiveDevice.FUSE:
        if rated_current_a < GG_FUSE_MIN_RATING_A:
            raise InvalidInputError(
                "gG fuses below 16 A are not covered: their fusing current is not cross-checked"
            )
        required = rated_current_a * GG_FUSING_FACTOR / 1.45
    factors = correction_factors(inst, data_dir)
    product = 1.0
    for factor in factors:
        product *= factor.value
    harmonic = _harmonic_cases(inst, required, rated_current_a, data_dir)
    insulation = "pvc" if inst.insulation == "PVC" else "xlpe"
    if inst.method in FREE_AIR_METHODS:
        table = load_table(f"iec_60364_5_52.ampacity_{insulation}_methods_efg", data_dir)
        sections: tuple[float, ...] = EFG_SECTIONS
        position: dict[str, str] = {"arrangement": _efg_key(inst)}
    else:
        table = load_table(
            f"iec_60364_5_52.ampacity_{insulation}_{inst.loaded_conductors}_loaded", data_dir
        )
        sections = SECTIONS
        position = {"installation_method": inst.method}
    if inst.conductor_material == "aluminium":
        minimum_section_mm2 = max(minimum_section_mm2, ALUMINIUM_MIN_SECTION_MM2)
    for section in sections:
        if section < minimum_section_mm2:
            continue
        at: dict[str, str | float] = {
            **position,
            "conductor_material": inst.conductor_material,
            "cross_section": section,
        }
        flag = table.flag(**at)
        if flag is not None and flag.reason == "not_tabulated":
            continue  # the sources list no such cable (e.g. aluminium below 16 mm²)
        # Any other flag (disputed, unconfirmed) raises here: a smaller section
        # that cannot be confirmed is never skipped when it might be the answer.
        base = table.lookup(**at)
        iz = base * product
        if harmonic:
            # Every band case must hold; the capacity reported is the governing one.
            margins = [(base * product * k.value - current, k) for k, current in harmonic]
            if min(m for m, _ in margins) < 0:
                continue
            governing = min(margins, key=lambda item: item[0])[1]
            iz = base * product * governing.value
            factors = correction_factors(inst, data_dir) + [governing]
            required = next(c for k, c in harmonic if k is governing)
        if iz >= required:
            return SectionChoice(
                cross_section_mm2=section,
                capacity=Traced(
                    value=iz,
                    unit="A",
                    formula="Iz = I0 · Π k",
                    sources=(table.content.source,) + tuple(s for f in factors for s in f.sources),
                    inputs=(
                        ("I0", f"{base} A"),
                        ("Π k", f"{product:.4f}"),
                        ("In", f"{rated_current_a} A"),
                        ("Iz required", f"{required:.1f} A ({device.value})"),
                    ),
                ),
                factors=tuple(factors),
            )
    raise InvalidInputError(
        f"No tabulated section up to {sections[-1]} mm² carries {rated_current_a} A here; "
        "use parallel conductors"
    )


def _tabulated(temperature: float) -> int:
    if temperature != int(temperature) or int(temperature) % 5:
        raise InvalidInputError(
            "Temperatures are looked up exactly, in steps of 5 °C; round up to the next step"
        )
    return int(temperature)
