"""Voltage drop along a cable in steady state.

ΔU = b · I · L · (R·cos φ + X·sin φ), the usual approximation of the phasor
drop (exact when the angle between sending and receiving voltages is small,
which holds for LV cables). b = √3 for a three-phase circuit (drop between
lines), 2 for a two-wire single-phase circuit, 2 for DC (X ignored).

This is circuit theory, not a normative value: R and X are inputs. Which R a
standard expects (conductor resistance at its operating temperature, or a
conventional resistivity) is decided by the standard module that calls this,
and is recorded in the result's inputs. Limits (3 %, 5 %, ...) belong to the
standard modules too.

Checked against the worked examples of the Schneider Electric Electrical
Installation Guide (Figures G29 to G32): see tests/test_voltage_drop.py.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from elec_engine.calculations.design_current import SystemType
from elec_engine.core.citation import Traced
from elec_engine.core.errors import InvalidInputError


@dataclass(frozen=True, slots=True)
class VoltageDrop:
    volts: Traced[float]
    percent: Traced[float]


def drop_per_amp_km(
    system: SystemType,
    resistance_ohm_per_km: float,
    reactance_ohm_per_km: float,
    power_factor: float | None,
) -> float:
    """b·(R·cos φ + X·sin φ), in V/(A·km): the figure tabulated by many guides."""
    if resistance_ohm_per_km <= 0:
        raise InvalidInputError("Conductor resistance must be positive")
    if reactance_ohm_per_km < 0:
        raise InvalidInputError("Reactance cannot be negative")
    if system is SystemType.DC:
        if power_factor is not None:
            raise InvalidInputError("A power factor does not apply to a DC circuit")
        return 2 * resistance_ohm_per_km
    if power_factor is None or not 0 < power_factor <= 1:
        raise InvalidInputError("An AC circuit needs a power factor in ]0, 1]")
    sin_phi = math.sqrt(1 - power_factor**2)
    b = math.sqrt(3) if system is SystemType.THREE_PHASE else 2.0
    return b * (resistance_ohm_per_km * power_factor + reactance_ohm_per_km * sin_phi)


def voltage_drop(
    current_a: float,
    length_m: float,
    nominal_voltage_v: float,
    system: SystemType,
    resistance_ohm_per_km: float,
    reactance_ohm_per_km: float = 0.0,
    power_factor: float | None = None,
) -> VoltageDrop:
    """Drop over ``length_m`` of cable carrying ``current_a``.

    ``nominal_voltage_v`` is the line-to-line voltage for three-phase and the
    supply voltage of the two wires otherwise; the percentage is taken on it.
    """
    if current_a < 0:
        raise InvalidInputError("Current cannot be negative")
    if length_m < 0:
        raise InvalidInputError("Length cannot be negative")
    if nominal_voltage_v <= 0:
        raise InvalidInputError("Voltage must be positive")
    k = drop_per_amp_km(system, resistance_ohm_per_km, reactance_ohm_per_km, power_factor)
    volts = k * current_a * length_m / 1000
    b = {SystemType.THREE_PHASE: "√3", SystemType.SINGLE_PHASE: "2", SystemType.DC: "2"}[system]
    formula = (
        f"ΔU = {b} · I · L · R"
        if system is SystemType.DC
        else f"ΔU = {b} · I · L · (R·cos φ + X·sin φ)"
    )
    inputs: tuple[tuple[str, str], ...] = (
        ("I", f"{current_a} A"),
        ("L", f"{length_m} m"),
        ("R", f"{resistance_ohm_per_km} Ω/km"),
        ("X", f"{reactance_ohm_per_km} Ω/km"),
        ("cos φ", "n/a (DC)" if power_factor is None else f"{power_factor}"),
        ("Un", f"{nominal_voltage_v} V"),
    )
    return VoltageDrop(
        volts=Traced(value=volts, unit="V", formula=formula, inputs=inputs),
        percent=Traced(
            value=100 * volts / nominal_voltage_v,
            unit="%",
            formula="ΔU% = 100 · ΔU / Un",
            inputs=(("ΔU", f"{volts:.4f} V"), ("Un", f"{nominal_voltage_v} V")),
        ),
    )
