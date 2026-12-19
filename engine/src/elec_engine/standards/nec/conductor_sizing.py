"""NEC conductor sizing: smallest conductor whose Table 310.16 ampacity carries
the load, within the termination limit and the small-conductor caps.

Rules applied (NFPA 70, 2017 and later):

* 210.19(A)(1): required ampacity = noncontinuous load + 125 % of the
  continuous load, or 100 % of both when the assembly with its overcurrent
  devices is listed for operation at 100 % of its rating.
* 110.14(C)(1): the column used is the lowest temperature rating of conductor
  and terminations. Unless the terminations are known (listed and identified),
  a circuit of 100 A or less, or 14 to 1 AWG, uses the 60 °C column, and a
  circuit over 100 A uses the 75 °C column.
* 240.4(D): overcurrent protection at most 15 A on 14 AWG copper, 20 A on
  12 AWG copper, 30 A on 10 AWG copper, 15 A on 12 AWG aluminum, 25 A on
  10 AWG aluminum.
* Overcurrent device: the conductor's ampacity must be at least the device
  rating. This is stricter than 240.4(B), which allows the next standard size
  up to 800 A: the safer reading is kept (project rule: when in doubt, the
  safer value).

* 310.15(B)(1) and (C)(1): ambient correction and adjustment for more than
  three current-carrying conductors, applied to the insulation column; the
  result must carry 100 % of the load (second alternative of 210.19(A)(1)).

Not covered, so refused: 18 and 16 AWG, the 310.15(B)(2) rooftop adder (deleted
in recent editions for most raceways), and ambient cells only one source gives
(75 °C at 61-65 °C, 90 °C at 61-65 and 71-75 °C).

Sources: EEPower, "National Electrical Code Basics: Sizing and Protecting
Branch Circuit Conductors" (210.19(A)(1), 110.14(C), 240.4(D)); Schneider
Electric, data bulletin "NEC 210.19 Conductors, Minimum Ampacity and Size"
(210.19(A)(1) and its 100 % exception); EC&M, "Conductor Sizing, Part 1 of 2"
(110.14(C)(1), 240.4(D)); IAEI Magazine, "The Fourth Conductor" (110.14(C)(1)(a),
NFPA 70 2023 and 2026).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from elec_engine.core.citation import Source, Traced
from elec_engine.core.errors import InvalidInputError, MissingNormativeDataError
from elec_engine.data.tables import load_table

Material = Literal["copper", "aluminum"]
TABLE_ID = "nec.ampacity_raceway"
SIZES: tuple[str, ...] = (
    "14", "12", "10", "8", "6", "4", "3", "2", "1", "1/0", "2/0", "3/0", "4/0",
    "250", "300", "350", "400", "500", "600", "700", "750", "800", "900", "1000",
    "1250", "1500", "1750", "2000",
)  # fmt: skip
SMALL_AWG = ("14", "12", "10", "8", "6", "4", "3", "2", "1")
RATINGS = (60, 75, 90)

SMALL_CONDUCTOR_CAP_A: dict[tuple[Material, str], float] = {
    ("copper", "14"): 15.0,
    ("copper", "12"): 20.0,
    ("copper", "10"): 30.0,
    ("aluminum", "12"): 15.0,
    ("aluminum", "10"): 25.0,
}

RULE_SOURCES = (
    Source(
        "EEPower",
        "online",
        "National Electrical Code Basics: Sizing and Protecting Branch Circuit Conductors",
        "210.19(A)(1), 110.14(C), 240.4(D)",
    ),
    Source(
        "Schneider Electric, data bulletin",
        "NEC 2017",
        "NEC 210.19 Conductors, Minimum Ampacity and Size",
        "210.19(A)(1) and the 100 % exception",
    ),
    Source("EC&M", "2019", "Conductor Sizing, Part 1 of 2", "110.14(C)(1), 240.4(D)"),
    Source("IAEI Magazine", "NFPA 70 2023/2026", "The Fourth Conductor", "110.14(C)(1)(a)"),
)


ADJUSTMENT_BANDS: tuple[tuple[int, str], ...] = (
    (6, "4-6"),
    (9, "7-9"),
    (20, "10-20"),
    (30, "21-30"),
    (40, "31-40"),
)


@dataclass(frozen=True, slots=True)
class NecSizing:
    required_ampacity: Traced[float]
    column_c: int
    size: str
    ampacity: Traced[float]  # at the termination column, uncorrected
    corrected_ampacity: Traced[float]  # insulation column x correction x adjustment
    reasons: tuple[str, ...]


def required_ampacity(
    noncontinuous_a: float, continuous_a: float, listed_100_percent: bool = False
) -> Traced[float]:
    if noncontinuous_a < 0 or continuous_a < 0 or noncontinuous_a + continuous_a <= 0:
        raise InvalidInputError("Loads must be non-negative and not both zero")
    factor = 1.0 if listed_100_percent else 1.25
    return Traced(
        value=noncontinuous_a + factor * continuous_a,
        unit="A",
        formula=(
            "I = I_noncontinuous + I_continuous (assembly listed for 100 %)"
            if listed_100_percent
            else "I = I_noncontinuous + 1.25 · I_continuous"
        ),
        sources=RULE_SOURCES[:2],
        inputs=(
            ("noncontinuous load", f"{noncontinuous_a:g} A"),
            ("continuous load", f"{continuous_a:g} A"),
        ),
    )


def ambient_factor(rating_c: int, ambient_c: float, data_dir: Path | None = None) -> float:
    """Table 310.15(B)(1) factor. The table's ranges are whole degrees (11-15, 16-20...):
    a value between two ranges takes the warmer one, which is the safer reading."""
    if ambient_c > 85:
        raise MissingNormativeDataError("Ambient above 85 °C is outside Table 310.15(B)(1)")
    upper = next(u for u in range(10, 90, 5) if ambient_c <= u)
    table = load_table("nec.ambient_correction", data_dir)
    flag = table.flag(temperature_rating=rating_c, ambient_upper_c=upper)
    if flag is not None and flag.reason == "not_tabulated":
        raise InvalidInputError(
            f"A {rating_c} °C conductor cannot be used at {ambient_c:g} °C ambient"
        )
    return table.lookup(temperature_rating=rating_c, ambient_upper_c=upper)


def adjustment_factor(conductors: int, data_dir: Path | None = None) -> float:
    """Table 310.15(C)(1) factor for the number of current-carrying conductors."""
    if conductors < 1:
        raise InvalidInputError("At least one current-carrying conductor")
    if conductors <= 3:
        return 1.0
    band = next((name for top, name in ADJUSTMENT_BANDS if conductors <= top), "41+")
    return load_table("nec.adjustment_factors", data_dir).lookup(conductors=band)


def size_conductor(
    material: Material,
    insulation_rating_c: int,
    noncontinuous_a: float = 0.0,
    continuous_a: float = 0.0,
    ocpd_a: float | None = None,
    termination_rating_c: int | None = None,
    listed_100_percent: bool = False,
    ambient_c: float = 30.0,
    current_carrying_conductors: int = 3,
    data_dir: Path | None = None,
) -> NecSizing:
    """Smallest conductor that meets both alternatives of 210.19(A)(1):

    * the termination-column ampacity carries the noncontinuous load plus 125 %
      of the continuous load (110.14(C), no correction);
    * the insulation-column ampacity times the ambient and adjustment factors
      carries 100 % of both loads (310.15).

    The overcurrent device rating must not exceed either value (safer reading of
    240.4(B)), nor the 240.4(D) caps.
    """
    if material not in ("copper", "aluminum"):
        raise InvalidInputError("Material must be copper or aluminum")
    if insulation_rating_c not in RATINGS:
        raise InvalidInputError("Insulation rating must be 60, 75 or 90 °C")
    if termination_rating_c is not None and termination_rating_c not in RATINGS:
        raise InvalidInputError("Termination rating must be 60, 75 or 90 °C")
    if ocpd_a is not None and ocpd_a <= 0:
        raise InvalidInputError("Overcurrent device rating must be positive")
    need = required_ampacity(noncontinuous_a, continuous_a, listed_100_percent)
    load_a = noncontinuous_a + continuous_a
    k_ambient = ambient_factor(insulation_rating_c, ambient_c, data_dir)
    k_adjust = adjustment_factor(current_carrying_conductors, data_dir)
    circuit_a = max(need.value, ocpd_a or 0.0)
    table = load_table(TABLE_ID, data_dir)
    reasons: list[str] = []
    for size in SIZES:
        if table.flag(conductor_material=material, temperature_rating=60, size=size) is not None:
            continue  # not tabulated (aluminum 14 AWG)
        if termination_rating_c is not None:
            termination = termination_rating_c
        elif circuit_a <= 100.0 or size in SMALL_AWG:
            termination = 60
        else:
            termination = 75
        column = min(insulation_rating_c, termination)
        value = table.lookup(conductor_material=material, temperature_rating=column, size=size)
        base = table.lookup(
            conductor_material=material, temperature_rating=insulation_rating_c, size=size
        )
        corrected = base * k_ambient * k_adjust
        cap = SMALL_CONDUCTOR_CAP_A.get((material, size))
        if value < need.value or corrected < load_a:
            continue
        if ocpd_a is not None and min(value, corrected) < ocpd_a:
            reasons.append(f"{size}: {min(value, corrected):.4g} A < device {ocpd_a:g} A")
            continue
        if ocpd_a is not None and cap is not None and ocpd_a > cap:
            reasons.append(f"{size}: 240.4(D) caps the device at {cap:g} A")
            continue
        if cap is not None and need.value > cap:
            reasons.append(f"{size}: 240.4(D) caps the protection at {cap:g} A")
            continue
        sources = (table.content.source, *RULE_SOURCES)
        ampacity = Traced(
            value=value,
            unit="A",
            formula=f"Table 310.16, {material}, {column} °C column",
            sources=sources,
            inputs=(
                ("insulation", f"{insulation_rating_c} °C"),
                ("terminations", f"{termination} °C"),
                ("size", size),
            ),
        )
        corrected_traced = Traced(
            value=corrected,
            unit="A",
            formula="I' = I(insulation column) · k_ambient · k_adjustment",
            sources=sources,
            inputs=(
                ("I(insulation column)", f"{base:g} A"),
                ("k_ambient, Table 310.15(B)(1)", f"{k_ambient:g} at {ambient_c:g} °C"),
                (
                    "k_adjustment, Table 310.15(C)(1)",
                    f"{k_adjust:g} for {current_carrying_conductors} conductors",
                ),
            ),
        )
        return NecSizing(need, column, size, ampacity, corrected_traced, tuple(reasons))
    raise InvalidInputError(f"No single conductor up to 2000 kcmil carries {need.value:g} A")
