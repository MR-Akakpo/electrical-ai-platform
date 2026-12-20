"""Cross-section of protective conductors, IEC 60364-5-54, 543.1.

Two ways, as the standard gives them:

* simplified (Table 54.2), PE of the same material as the line conductor:
  S ≤ 16 mm² → SPE = S; 16 < S ≤ 35 → 16 mm²; S > 35 → S / 2.
  Sources: Schneider Electric, Electrical Installation Guide, "Sizing of
  protective earthing conductor" (Fig. G58); TLC Direct, electrical guide,
  §5.4.4 (same three rules, from BS 7671);
* adiabatic (543.1.2): SPE ≥ √(I²t) / k. Here only for a PE core of a
  multi-core cable, where k equals the line conductors' k (cross-checked
  Table 43A values, the same as the guide's Fig. G60 multi-core column). The k
  values of separate PE conductors have one free source so far: not covered.

Both results are rounded up to the next standard section (IEC 60228 series).
"""

from __future__ import annotations

import math
from pathlib import Path

from elec_engine.core.citation import Source, Traced
from elec_engine.core.errors import InvalidInputError
from elec_engine.standards.iec.thermal_withstand import thermal_withstand

STANDARD_SECTIONS = (
    1.5,
    2.5,
    4,
    6,
    10,
    16,
    25,
    35,
    50,
    70,
    95,
    120,
    150,
    185,
    240,
    300,
    400,
    500,
    630,
)
SIMPLIFIED_SOURCES = (
    Source(
        "Schneider Electric, Electrical Installation Guide",
        "wiki edition",
        "Sizing of protective earthing conductor, Fig. G58 (IEC 60364-5-54 Table 54.2)",
    ),
    Source("TLC Direct, electrical guide", "online", "§5.4.4 (BS 7671, same rules)"),
)


def _round_up(section: float) -> float:
    for standard in STANDARD_SECTIONS:
        if standard >= section - 1e-9:
            return standard
    raise InvalidInputError(f"{section:.0f} mm² exceeds the largest standard section")


def simplified_pe_section(phase_section_mm2: float) -> Traced[float]:
    """Minimum PE section (mm²), same material as the line conductor."""
    if phase_section_mm2 <= 0:
        raise InvalidInputError("Phase section must be positive")
    if phase_section_mm2 <= 16:
        raw, rule = phase_section_mm2, "S ≤ 16: SPE = S"
    elif phase_section_mm2 <= 35:
        raw, rule = 16.0, "16 < S ≤ 35: SPE = 16"
    else:
        raw, rule = phase_section_mm2 / 2, "S > 35: SPE = S / 2"
    return Traced(
        value=_round_up(raw),
        unit="mm²",
        formula=rule,
        sources=SIMPLIFIED_SOURCES,
        inputs=(("S", f"{phase_section_mm2} mm²"),),
    )


def adiabatic_pe_section(
    let_through_energy_a2s: float,
    conductor_material: str,
    insulation: str,
    data_dir: Path | None = None,
) -> Traced[float]:
    """Smallest standard PE core (multi-core cable) with k²S² ≥ I²t."""
    if let_through_energy_a2s <= 0:
        raise InvalidInputError("I²t must be positive")
    # k does not depend on S up to 300 mm²: read it once through the withstand check.
    probe = thermal_withstand(
        1.0, conductor_material, insulation, let_through_energy_a2s=1.0, data_dir=data_dir
    )
    k = math.sqrt(probe.allowed_energy.value)
    section = _round_up(math.sqrt(let_through_energy_a2s) / k)
    if section > 300:
        raise InvalidInputError("Above 300 mm² the adiabatic PE check is not covered here")
    return Traced(
        value=section,
        unit="mm²",
        formula="SPE ≥ √(I²t) / k",
        sources=probe.allowed_energy.sources,
        inputs=(("I²t", f"{let_through_energy_a2s:g} A²s"), ("k", f"{k:g}")),
    )
