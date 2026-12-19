"""Voltage drop check of IEC 60364-5-52 Annex G.

u = b · (ρ1 · L / S · cos φ + λ · L · sin φ) · IB, Δu = 100 · u / U0, with
b = 1 for three-phase and 2 for single-phase. This is the generic formula of
``elec_engine.calculations.voltage_drop`` with R = ρ1 / S and X = λ, taken on
the line-to-line voltage for three-phase (identical result).

ρ1 and the limits come from the derived tables (cross-checked, pending
comparison with the official standard): a lookup refuses any value that is not
confirmed. λ = 0.08 mΩ/m is the default the annex gives "in the absence of
other information"; it is stated by Prysmian (Electrical Information for LV
Cables, section 5), cabledatasheet.com (G.52.1 page) and the Schneider EIG
(X = 0.08 Ω/km). The extension of +0.005 % per metre beyond 100 m is given by
one free source only, so it is not applied.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from elec_engine.calculations.design_current import SystemType
from elec_engine.calculations.voltage_drop import VoltageDrop, voltage_drop
from elec_engine.core.citation import Traced
from elec_engine.core.errors import InvalidInputError
from elec_engine.data.tables import load_table

DEFAULT_REACTANCE_MOHM_PER_M = 0.08


@dataclass(frozen=True, slots=True)
class VoltageDropCheck:
    drop: VoltageDrop
    limit: Traced[float]
    compliant: bool


def check_voltage_drop(
    current_a: float,
    length_m: float,
    nominal_voltage_v: float,
    system: SystemType,
    conductor_material: str,
    cross_section_mm2: float,
    power_factor: float,
    installation_type: str,
    use: str,
    reactance_mohm_per_m: float = DEFAULT_REACTANCE_MOHM_PER_M,
    data_dir: Path | None = None,
) -> VoltageDropCheck:
    """Drop from the origin of the installation, compared with Table G.52.1.

    ``nominal_voltage_v`` is line-to-line for three-phase, line-to-neutral for
    single-phase. ``length_m`` and ``current_a`` describe one circuit; for a
    whole path, add the drops of its circuits before comparing.
    """
    if system is SystemType.DC:
        raise InvalidInputError("IEC 60364-5-52 Annex G covers AC circuits")
    if cross_section_mm2 <= 0:
        raise InvalidInputError("Cross-section must be positive")
    rho_table = load_table("iec_60364_5_52.voltage_drop_resistivity", data_dir)
    rho1 = rho_table.lookup(conductor_material=conductor_material)
    limits = load_table("iec_60364_5_52.voltage_drop_limits", data_dir)
    limit = limits.lookup(installation_type=installation_type, use=use)

    drop = voltage_drop(
        current_a,
        length_m,
        nominal_voltage_v,
        system,
        resistance_ohm_per_km=rho1 * 1000 / cross_section_mm2,
        reactance_ohm_per_km=reactance_mohm_per_m,
        power_factor=power_factor,
    )
    sources = (rho_table.content.source, limits.content.source)
    traced_drop = VoltageDrop(
        volts=Traced(
            value=drop.volts.value,
            unit="V",
            formula=drop.volts.formula + ", R = ρ1 / S, X = λ",
            sources=sources,
            inputs=drop.volts.inputs
            + (("ρ1", f"{rho1} Ω·mm²/m"), ("S", f"{cross_section_mm2} mm²")),
        ),
        percent=drop.percent,
    )
    traced_limit = Traced(
        value=limit,
        unit="%",
        formula="Table G.52.1",
        sources=(limits.content.source,),
        inputs=(("installation type", installation_type), ("use", use)),
    )
    return VoltageDropCheck(traced_drop, traced_limit, drop.percent.value <= limit)
