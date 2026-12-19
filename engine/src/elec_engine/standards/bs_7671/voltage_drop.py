"""BS 7671 voltage drop, Appendix 4 method: Vd = (mV/A/m) · Ib · L / 1000.

Limits from the origin of the installation (Appendix 4, informative):

    supply              lighting   other uses
    public LV           3 %        5 %
    private supply      6 %        8 %

They are the same values as IEC 60364-5-52 Table G.52.1, already cross-checked
in the IEC core. Sources for the BS values: myCableEngineering, "BS 7671
Voltage Drop" (BS 7671:2018+A4:2026); Open Exam Prep, City & Guilds 2365 study
guide, "Voltage Drop Principles & Calculations" (formula and limits).

The mV/A/m value is an input: BS 7671 tables (4D1B, 4D2B, 4D5...) and
manufacturer data give it at the conductor's maximum operating temperature.
The Appendix 4 temperature correction Ct, which lowers the drop of a lightly
loaded cable, is not applied: only one free source states it here, and leaving
it out overstates the drop, which is the safer side.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from elec_engine.core.citation import Source, Traced
from elec_engine.core.errors import InvalidInputError

Supply = Literal["public", "private"]
Use = Literal["lighting", "other"]

LIMITS_PERCENT: dict[tuple[Supply, Use], float] = {
    ("public", "lighting"): 3.0,
    ("public", "other"): 5.0,
    ("private", "lighting"): 6.0,
    ("private", "other"): 8.0,
}
SOURCES = (
    Source("myCableEngineering", "BS 7671:2018+A4:2026", "BS 7671 Voltage Drop, Appendix 4"),
    Source(
        "Open Exam Prep",
        "online, 2026",
        "City & Guilds 2365, Voltage Drop Principles & Calculations",
        "formula Vd = mV/A/m · Ib · L / 1000 and limits",
    ),
)


@dataclass(frozen=True, slots=True)
class BsVoltageDrop:
    volts: Traced[float]
    percent: Traced[float]
    limit: Traced[float]
    compliant: bool


def check_voltage_drop(
    mv_per_a_m: float,
    design_current_a: float,
    length_m: float,
    nominal_voltage_v: float = 230.0,
    supply: Supply = "public",
    use: Use = "other",
    upstream_drop_v: float = 0.0,
) -> BsVoltageDrop:
    """``nominal_voltage_v``: 230 V for a single-phase circuit with a single-phase
    mV/A/m value, 400 V for a three-phase circuit with a three-phase value.
    ``upstream_drop_v`` adds the drop of the circuits between the origin and this one."""
    if mv_per_a_m <= 0 or design_current_a <= 0 or length_m <= 0 or nominal_voltage_v <= 0:
        raise InvalidInputError("mV/A/m, current, length and voltage must be positive")
    if upstream_drop_v < 0:
        raise InvalidInputError("Upstream drop cannot be negative")
    if (supply, use) not in LIMITS_PERCENT:
        raise InvalidInputError("Supply is public or private; use is lighting or other")
    volts = mv_per_a_m * design_current_a * length_m / 1000 + upstream_drop_v
    percent = 100 * volts / nominal_voltage_v
    limit = LIMITS_PERCENT[(supply, use)]
    inputs = (
        ("mV/A/m", f"{mv_per_a_m:g}"),
        ("Ib", f"{design_current_a:g} A"),
        ("L", f"{length_m:g} m"),
        ("upstream drop", f"{upstream_drop_v:g} V"),
    )
    return BsVoltageDrop(
        volts=Traced(volts, "V", "Vd = mV/A/m · Ib · L / 1000 + upstream", SOURCES, inputs),
        percent=Traced(
            percent, "%", "100 · Vd / U", SOURCES, (*inputs, ("U", f"{nominal_voltage_v:g} V"))
        ),
        limit=Traced(limit, "%", "Appendix 4 limit", SOURCES, (("supply", supply), ("use", use))),
        compliant=percent <= limit,
    )
