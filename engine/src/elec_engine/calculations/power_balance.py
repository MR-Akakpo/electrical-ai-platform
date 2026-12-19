"""Power balance (bilan de puissance) of an installation.

Each load gives its rated power, efficiency and power factor; the designer
gives its utilisation factor ku and the simultaneity (diversity) factor ks of
each group. The engine does the arithmetic and keeps active and reactive
power apart, adding them as vectors:

    P = Pn / η · ku,   Q = P · tan φ,   S = √(ΣP² + ΣQ²) per level, × ks.

ku and ks are the designer's choice: published tables (IEC 61439-2 for
assemblies, national guides for dwellings) differ, and none is imposed here
until two free sources agree on one.

The transformer is chosen from the R10 series of preferred numbers (ISO 3),
the series IEC 60076-1 uses for rated powers: 100, 125, 160, 200, 250, 315,
400, 500, 630, 800 × 10ⁿ kVA.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from elec_engine.core.citation import Traced
from elec_engine.core.errors import InvalidInputError

R10 = (100, 125, 160, 200, 250, 315, 400, 500, 630, 800)


@dataclass(frozen=True, slots=True)
class Load:
    name: str
    rated_power_kw: float  # mechanical output for motors, input for other loads
    power_factor: float
    efficiency: float = 1.0
    utilisation_factor: float = 1.0  # ku
    quantity: int = 1

    def __post_init__(self) -> None:
        if self.rated_power_kw < 0 or self.quantity < 1:
            raise InvalidInputError(f"{self.name}: power must be ≥ 0 and quantity ≥ 1")
        for value, label in (
            (self.power_factor, "power factor"),
            (self.efficiency, "efficiency"),
            (self.utilisation_factor, "utilisation factor"),
        ):
            if not 0 < value <= 1:
                raise InvalidInputError(f"{self.name}: {label} must be in (0, 1]")

    def demand(self) -> complex:
        """Active (real) and reactive (imaginary) demand in kW and kvar."""
        p = self.quantity * self.rated_power_kw / self.efficiency * self.utilisation_factor
        q = p * math.tan(math.acos(self.power_factor))
        return complex(p, q)


@dataclass(frozen=True, slots=True)
class Group:
    name: str
    items: Sequence[Load | Group]
    simultaneity_factor: float = 1.0  # ks

    def __post_init__(self) -> None:
        if not 0 < self.simultaneity_factor <= 1:
            raise InvalidInputError(f"{self.name}: simultaneity factor must be in (0, 1]")
        if not self.items:
            raise InvalidInputError(f"{self.name}: a group needs at least one item")

    def demand(self) -> complex:
        return sum((item.demand() for item in self.items), 0j) * self.simultaneity_factor


@dataclass(frozen=True, slots=True)
class Balance:
    active_kw: Traced[float]
    reactive_kvar: Traced[float]
    apparent_kva: Traced[float]
    power_factor: float


def balance(group: Group) -> Balance:
    s = group.demand()
    apparent = abs(s)
    pf = s.real / apparent if apparent else 1.0
    inputs = (("group", group.name), ("ks", f"{group.simultaneity_factor}"))
    return Balance(
        active_kw=Traced(s.real, "kW", "P = Σ (Pn / η · ku) · ks", inputs=inputs),
        reactive_kvar=Traced(s.imag, "kvar", "Q = Σ (P · tan φ) · ks", inputs=inputs),
        apparent_kva=Traced(apparent, "kVA", "S = √(P² + Q²)", inputs=inputs),
        power_factor=pf,
    )


def standard_transformer_rating(
    apparent_power_kva: float, reserve_factor: float = 1.0, maximum_kva: float = 3150
) -> float:
    """Smallest R10 rating ≥ S · reserve_factor (kVA), from 25 kVA up to ``maximum_kva``."""
    if apparent_power_kva <= 0 or reserve_factor < 1:
        raise InvalidInputError("Give a positive power and a reserve factor ≥ 1")
    needed = apparent_power_kva * reserve_factor
    for decade in (0.1, 1, 10, 100):
        for base in R10:
            rating = base * decade
            if rating >= 25 and rating >= needed - 1e-9:
                if rating > maximum_kva + 1e-9:
                    break
                return rating
    raise InvalidInputError(f"{needed:.0f} kVA exceeds {maximum_kva:.0f} kVA: split the supply")
