"""Steady-state current rating of cables by the IEC 60287 method (Neher-McGrath).

Scope of this first version, kept narrow on purpose:

* low-voltage cables (dielectric losses Wd neglected, as IEC 60287-1-1 allows
  below the voltage thresholds it gives), 100 % load factor;
* single-core cables without metallic screen or armour (λ1 = λ2 = 0), three
  cables in trefoil touching, laid directly in the ground, no soil drying;
* copper or aluminium round stranded conductors (ks = kp = 1). Validated up to
  630 mm²: above that one catalogue disagrees by more than 5 % (see REPORT.md).

Every relation and constant used here was found in at least one free source,
listed next to it. The whole chain is then validated against manufacturers'
published ratings at their own stated conditions (see ``validation``).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from elec_engine.core.errors import InvalidInputError

# Copper temperature coefficient of resistance at 20 °C (1/K): IACS value,
# consistent with β = 234.5 °C used for k (1/0.00393 − 20 ≈ 234.5). Eupen
# (Technical Data LV 0.6/1 kV, § 1.4) gives the same 0.00393 and 0.00403.
ALPHA20_COPPER = 0.00393
# Aluminium: 0.00403, i.e. 1/(β + 20) with β = 228 °C, the same β as used for
# the adiabatic k values (see physics.py and the k cross-checks).
ALPHA20_ALUMINIUM = 0.00403
ALPHA20 = {"copper": ALPHA20_COPPER, "aluminium": ALPHA20_ALUMINIUM}

# Thermal resistivities (K·m/W), as listed under "IEC 60287" by buyawg.com
# (Appendix: thermal resistivity of materials); XLPE 3.5 also used by
# Lindström (KTH, 2011) and Karlstrand et al. (Jicable'23).
RHO_XLPE = 3.5
RHO_PVC_UP_TO_3KV = 5.0

# Touching trefoil: IEC 60287-2-1 multiplies the oversheath resistance by 1.6
# and uses T4 = 3·ρ/(2π)·(ln(2u) − 0.630), as reproduced by Karlstrand, Hatlo
# and Hovde, "Evaluation of thermal resistances T3 and T4 for touching
# formations in IEC 60287-2-1", Jicable'23, paper P3-5.
TREFOIL_T3_FACTOR = 1.6
TREFOIL_T4_DELTA = 0.630


@dataclass(frozen=True, slots=True)
class SingleCoreCable:
    """Geometry and resistance of a single-core LV cable (conductor/XLPE/PVC)."""

    cross_section_mm2: float
    dc_resistance_20c_ohm_per_km: float
    insulation_thickness_mm: float
    sheath_thickness_mm: float
    overall_diameter_mm: float
    conductor: str = "copper"

    def __post_init__(self) -> None:
        if self.conductor not in ALPHA20:
            raise InvalidInputError(f"Unknown conductor material {self.conductor!r}")

    @property
    def conductor_diameter_mm(self) -> float:
        """Derived from the catalogue's dimensions: De − 2·(sheath + insulation)."""
        dc = self.overall_diameter_mm - 2 * (
            self.sheath_thickness_mm + self.insulation_thickness_mm
        )
        if dc <= 0:
            raise InvalidInputError("Dimensions leave no room for the conductor")
        return dc


@dataclass(frozen=True, slots=True)
class BuriedConditions:
    ground_temperature_c: float
    soil_thermal_resistivity_k_m_per_w: float
    depth_to_axis_m: float
    max_conductor_temperature_c: float = 90.0
    frequency_hz: float = 50.0

    def __post_init__(self) -> None:
        if (
            min(self.soil_thermal_resistivity_k_m_per_w, self.depth_to_axis_m, self.frequency_hz)
            <= 0
        ):
            raise InvalidInputError("Soil resistivity, depth and frequency must be positive")
        if self.ground_temperature_c >= self.max_conductor_temperature_c:
            raise InvalidInputError("Ground temperature must be below the conductor maximum")


@dataclass(frozen=True, slots=True)
class Rating:
    current_a: float
    ac_resistance_ohm_per_m: float
    skin_effect: float
    proximity_effect: float
    t1: float
    t3: float
    t4: float


def ac_resistance(
    cable: SingleCoreCable, temperature_c: float, frequency_hz: float, spacing_mm: float
) -> tuple[float, float, float]:
    """R = R'(1 + ys + yp), IEC 60287-1-1 clause 2.1, with ks = kp = 1 (round
    stranded conductors). Formulas as given by Lindström (KTH, 2011):
    ys = xs⁴/(192 + 0.8·xs⁴), xs² = 8πf/R'·10⁻⁷·ks, and the three-cable
    proximity factor yp = F·(dc/s)²·[0.312·(dc/s)² + 1.18/(F + 0.27)]."""
    r_dc = (
        cable.dc_resistance_20c_ohm_per_km
        * 1e-3
        * (1 + ALPHA20[cable.conductor] * (temperature_c - 20))
    )
    xs2 = 8 * math.pi * frequency_hz / r_dc * 1e-7
    skin = xs2**2 / (192 + 0.8 * xs2**2)
    ratio = cable.conductor_diameter_mm / spacing_mm
    factor = xs2**2 / (192 + 0.8 * xs2**2)
    proximity = factor * ratio**2 * (0.312 * ratio**2 + 1.18 / (factor + 0.27))
    return r_dc * (1 + skin + proximity), skin, proximity


def trefoil_buried_rating(cable: SingleCoreCable, conditions: BuriedConditions) -> Rating:
    """Rating of one circuit of three single-core cables in touching trefoil,
    directly buried: I = √(Δθ / (R·(T1 + T3 + T4))) with Wd = 0, λ1 = λ2 = 0."""
    de = cable.overall_diameter_mm
    dc = cable.conductor_diameter_mm
    resistance, skin, proximity = ac_resistance(
        cable, conditions.max_conductor_temperature_c, conditions.frequency_hz, spacing_mm=de
    )
    t1 = RHO_XLPE / (2 * math.pi) * math.log(1 + 2 * cable.insulation_thickness_mm / dc)
    t3 = (
        TREFOIL_T3_FACTOR
        * RHO_PVC_UP_TO_3KV
        / (2 * math.pi)
        * math.log(1 + 2 * cable.sheath_thickness_mm / (de - 2 * cable.sheath_thickness_mm))
    )
    u = 2 * conditions.depth_to_axis_m * 1000 / de
    t4 = (
        3
        * conditions.soil_thermal_resistivity_k_m_per_w
        / (2 * math.pi)
        * (math.log(2 * u) - TREFOIL_T4_DELTA)
    )
    delta = conditions.max_conductor_temperature_c - conditions.ground_temperature_c
    current = math.sqrt(delta / (resistance * (t1 + t3 + t4)))
    return Rating(current, resistance, skin, proximity, t1, t3, t4)
