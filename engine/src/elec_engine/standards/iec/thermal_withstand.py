"""Thermal withstand of a conductor under short circuit, IEC 60364-4-43,
434.5.2 (adiabatic): the fault is cleared before the conductor reaches its
limit temperature when

    t ≤ (k · S / I)²,   or, with the device's let-through energy, I²t ≤ k² · S²

k from the cross-checked k_values table (Table 43A). The adiabatic formula
holds for durations up to 5 s.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from elec_engine.core.citation import Traced
from elec_engine.core.errors import InvalidInputError
from elec_engine.data.tables import load_table

INSULATION_KEY = {"PVC": "PVC 70 °C", "XLPE": "XLPE/EPR 90 °C", "EPR": "XLPE/EPR 90 °C"}


@dataclass(frozen=True, slots=True)
class WithstandCheck:
    allowed_energy: Traced[float]  # k²S², A²s
    let_through_energy_a2s: float
    compliant: bool


def thermal_withstand(
    cross_section_mm2: float,
    conductor_material: str,
    insulation: str,
    fault_current_a: float | None = None,
    clearing_time_s: float | None = None,
    let_through_energy_a2s: float | None = None,
    data_dir: Path | None = None,
) -> WithstandCheck:
    """Give either the device's I²t, or the fault current and clearing time."""
    if cross_section_mm2 <= 0:
        raise InvalidInputError("Cross-section must be positive")
    if insulation not in INSULATION_KEY:
        raise InvalidInputError(f"Unknown insulation {insulation!r}")
    if let_through_energy_a2s is None:
        if fault_current_a is None or clearing_time_s is None:
            raise InvalidInputError("Give I²t, or the fault current and the clearing time")
        if fault_current_a <= 0 or not 0 < clearing_time_s <= 5:
            raise InvalidInputError("Fault current > 0 and clearing time in (0, 5] s")
        energy = fault_current_a**2 * clearing_time_s
    else:
        if let_through_energy_a2s <= 0:
            raise InvalidInputError("I²t must be positive")
        energy = let_through_energy_a2s
    table = load_table("iec_60364_4_43.k_values", data_dir)
    band = "up_to_300mm2" if cross_section_mm2 <= 300 else "above_300mm2"
    k = table.lookup(
        insulation=INSULATION_KEY[insulation],
        conductor_material=conductor_material,
        section_band=band,
    )
    allowed = (k * cross_section_mm2) ** 2
    return WithstandCheck(
        allowed_energy=Traced(
            value=allowed,
            unit="A²s",
            formula="k² · S²",
            sources=(table.content.source,),
            inputs=(("k", f"{k}"), ("S", f"{cross_section_mm2} mm²")),
        ),
        let_through_energy_a2s=energy,
        compliant=energy <= allowed,
    )
