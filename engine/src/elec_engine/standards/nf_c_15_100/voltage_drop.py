"""NF C 15-100 voltage drop (part 5-52, Table 52W).

    supply                               lighting   other uses
    public LV distribution network       3 %        5 %
    private HV/LV substation             6 %        8 %

These are the values of IEC 60364-5-52 Table G.52.1; the drop itself is
computed with the IEC core (ρ1 from the cross-checked table, λ = 0.08 mΩ/m by
default), so only the limits carry NF sources.

Sources: macalculatriceenligne.com, "Calcul chute de tension câble : section et
formule NF C 15-100" (cites part 5-52, Table 52W); Ministère de l'Éducation
nationale (Eduscol), BTS Électrotechnique 2025, dossier ressources, Figure G25
"Limite maximale de la chute de tension" (Schneider Electric, NF C 15-100).
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from elec_engine.calculations.design_current import SystemType
from elec_engine.core.citation import Source, Traced
from elec_engine.standards.iec.voltage_drop import (
    DEFAULT_REACTANCE_MOHM_PER_M,
    VoltageDropCheck,
)
from elec_engine.standards.iec.voltage_drop import check_voltage_drop as iec_check

Supply = Literal["public", "private"]
Use = Literal["lighting", "other"]

LIMITS_PERCENT: dict[tuple[Supply, Use], float] = {
    ("public", "lighting"): 3.0,
    ("public", "other"): 5.0,
    ("private", "lighting"): 6.0,
    ("private", "other"): 8.0,
}
IEC_KEYS: dict[Supply, str] = {
    "public": "A: supplied directly from a public LV distribution system",
    "private": "B: supplied from a private LV supply",
}
IEC_USE: dict[Use, str] = {"lighting": "lighting", "other": "other uses"}
SOURCES = (
    Source(
        "macalculatriceenligne.com",
        "2026",
        "Calcul chute de tension câble : section et formule NF C 15-100",
        "NF C 15-100 partie 5-52, tableau 52W",
    ),
    Source(
        "Eduscol, BTS Électrotechnique, dossier ressources",
        "2025",
        "Figure G25, Limite maximale de la chute de tension (Schneider Electric)",
        "NF C 15-100",
    ),
)


def check_voltage_drop(
    current_a: float,
    length_m: float,
    nominal_voltage_v: float,
    system: SystemType,
    conductor_material: str,
    cross_section_mm2: float,
    power_factor: float,
    supply: Supply = "public",
    use: Use = "other",
    reactance_mohm_per_m: float = DEFAULT_REACTANCE_MOHM_PER_M,
    data_dir: Path | None = None,
) -> VoltageDropCheck:
    result = iec_check(
        current_a,
        length_m,
        nominal_voltage_v,
        system,
        conductor_material,
        cross_section_mm2,
        power_factor,
        IEC_KEYS[supply],
        IEC_USE[use],
        reactance_mohm_per_m,
        data_dir,
    )
    limit = LIMITS_PERCENT[(supply, use)]
    traced = Traced(
        value=limit,
        unit="%",
        formula="NF C 15-100, Table 52W",
        sources=SOURCES + result.limit.sources,
        inputs=(("supply", supply), ("use", use)),
    )
    return VoltageDropCheck(result.drop, traced, result.drop.percent.value <= limit)
