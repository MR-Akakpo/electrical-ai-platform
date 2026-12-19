"""Maximum three-phase short-circuit current of a radial LV network, by the
method of IEC 60909-0 (equivalent voltage source at the fault location).

    I"k3 = c · Un / (√3 · |Zk|),   ip = κ · √2 · I"k3,   κ = 1.02 + 0.98 · e^(−3R/X)

Impedances are referred to the LV side, in ohms:

* network feeder Q: ZQ = c · UnQ / (√3 · I"kQ), referred by 1/tr², with
  RQ/XQ given (0.1 when unknown, as IEC 60909-0 allows), XQ = ZQ / √(1 + (R/X)²);
* transformer: ZT = ukr/100 · UrT²/SrT, RT = PkrT · UrT²/SrT², XT = √(ZT² − RT²),
  corrected by KT = 0.95 · cmax / (1 + 0.6 · xT), xT = XT / (UrT²/SrT);
* cables: R' and X' per km at 20 °C (maximum current), divided by the number
  of parallel cables.

The voltage factors c are inputs: the IEC module takes them from its derived
table. Checked against the low-voltage example of IEC TR 60909-4 (clause 3)
as reproduced by ieccalc.com: see tests/test_short_circuit.py.

Minimum currents: cmin, the minimum feeder level, and cable resistances at
the conductor temperature at the end of the fault, R = [1 + 0.004·(θe − 20)]·R20
(coefficient stated by Phase to Phase, Vision help "IEC 60909: General";
consistent with the physical coefficients of copper 0.00393 and aluminium
0.00403 given by Eupen). The transformer correction KT keeps cmax.

Line-to-earth fault: I"k1 = √3 · c · Un / |Z1 + Z2 + Z0| with Z2 = Z1 for
cables and transformers (mycableengineering.com, "IEC 60909 fault
calculations"; ieccalc.com). Zero-sequence impedances depend on the earthing
arrangement and return path and are inputs.

Not covered yet: motor contributions, meshed networks, two-phase faults.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from elec_engine.core.citation import Traced
from elec_engine.core.errors import InvalidInputError


def feeder_impedance(
    c_max: float,
    nominal_voltage_hv_v: float,
    initial_sc_current_hv_a: float,
    rated_ratio: float,
    r_over_x: float = 0.1,
) -> complex:
    """Network feeder impedance referred to the LV side (Ω). ``rated_ratio`` = tr."""
    if min(c_max, nominal_voltage_hv_v, initial_sc_current_hv_a, rated_ratio) <= 0:
        raise InvalidInputError("Feeder data must be positive")
    if r_over_x < 0:
        raise InvalidInputError("R/X cannot be negative")
    z = c_max * nominal_voltage_hv_v / (math.sqrt(3) * initial_sc_current_hv_a) / rated_ratio**2
    x = z / math.sqrt(1 + r_over_x**2)
    return complex(r_over_x * x, x)


@dataclass(frozen=True, slots=True)
class TransformerImpedance:
    uncorrected: complex
    correction_kt: float
    corrected: complex


def transformer_impedance(
    rated_power_va: float,
    rated_voltage_lv_v: float,
    ukr_percent: float,
    load_losses_w: float,
    c_max: float,
) -> TransformerImpedance:
    """Two-winding transformer impedance on the LV side, with KT."""
    if min(rated_power_va, rated_voltage_lv_v, ukr_percent, c_max) <= 0 or load_losses_w < 0:
        raise InvalidInputError("Transformer data must be positive")
    base = rated_voltage_lv_v**2 / rated_power_va
    z = ukr_percent / 100 * base
    r = load_losses_w * rated_voltage_lv_v**2 / rated_power_va**2
    if r >= z:
        raise InvalidInputError("Load losses imply a resistance above the short-circuit impedance")
    x = math.sqrt(z**2 - r**2)
    kt = 0.95 * c_max / (1 + 0.6 * x / base)
    return TransformerImpedance(complex(r, x), kt, complex(r, x) * kt)


def cable_impedance(
    resistance_ohm_per_km: float,
    reactance_ohm_per_km: float,
    length_m: float,
    parallel: int = 1,
) -> complex:
    if resistance_ohm_per_km <= 0 or reactance_ohm_per_km < 0 or length_m < 0 or parallel < 1:
        raise InvalidInputError("Cable data must be positive")
    return complex(resistance_ohm_per_km, reactance_ohm_per_km) * length_m / 1000 / parallel


RESISTANCE_TEMPERATURE_COEFFICIENT = 0.004  # 1/K, IEC 60909 convention


def cable_impedance_hot(
    resistance_20c_ohm_per_km: float,
    reactance_ohm_per_km: float,
    length_m: float,
    end_temperature_c: float,
    parallel: int = 1,
) -> complex:
    """Cable impedance with R at the conductor temperature at the end of the fault."""
    if not 20 <= end_temperature_c <= 400:
        raise InvalidInputError("End-of-fault temperature must be between 20 and 400 °C")
    factor = 1 + RESISTANCE_TEMPERATURE_COEFFICIENT * (end_temperature_c - 20)
    z = cable_impedance(resistance_20c_ohm_per_km, reactance_ohm_per_km, length_m, parallel)
    return complex(z.real * factor, z.imag)


def line_to_earth(
    c: float, nominal_voltage_v: float, z1: complex, z0: complex, z2: complex | None = None
) -> Traced[float]:
    """I"k1 = √3 · c · Un / |Z1 + Z2 + Z0| (Z2 = Z1 unless given)."""
    if c <= 0 or nominal_voltage_v <= 0:
        raise InvalidInputError("c and Un must be positive")
    if z0.real < 0 or z0.imag <= 0:
        raise InvalidInputError("The zero-sequence impedance needs R0 ≥ 0 and X0 > 0")
    loop = z1 + (z1 if z2 is None else z2) + z0
    return Traced(
        value=math.sqrt(3) * c * nominal_voltage_v / abs(loop),
        unit="A",
        formula='I"k1 = √3 · c · Un / |Z1 + Z2 + Z0|',
        inputs=(
            ("c", f"{c}"),
            ("Un", f"{nominal_voltage_v} V"),
            ("Z1", f"{z1.real * 1000:.3f} + j{z1.imag * 1000:.3f} mΩ"),
            ("Z0", f"{z0.real * 1000:.3f} + j{z0.imag * 1000:.3f} mΩ"),
        ),
    )


@dataclass(frozen=True, slots=True)
class ShortCircuit:
    impedance_ohm: complex
    ik3: Traced[float]
    kappa: float
    ip: Traced[float]


def three_phase_max(c_max: float, nominal_voltage_v: float, *impedances: complex) -> ShortCircuit:
    """I"k3 and ip for the series impedances given (feeder, transformer, cables...).

    The same relation gives the minimum current when called with cmin and the
    minimum-case impedances (minimum feeder level, hot cables).
    """
    if c_max <= 0 or nominal_voltage_v <= 0:
        raise InvalidInputError("c and Un must be positive")
    zk = sum(impedances, complex(0, 0))
    if abs(zk) == 0:
        raise InvalidInputError("The fault loop needs a non-zero impedance")
    ik3 = c_max * nominal_voltage_v / (math.sqrt(3) * abs(zk))
    r_over_x = zk.real / zk.imag if zk.imag > 0 else math.inf
    kappa = 1.02 + 0.98 * math.exp(-3 * r_over_x) if math.isfinite(r_over_x) else 1.0
    inputs = (
        ("c", f"{c_max}"),
        ("Un", f"{nominal_voltage_v} V"),
        ("Zk", f"{zk.real * 1000:.3f} + j{zk.imag * 1000:.3f} mΩ"),
    )
    return ShortCircuit(
        impedance_ohm=zk,
        ik3=Traced(value=ik3, unit="A", formula='I"k3 = c · Un / (√3 · |Zk|)', inputs=inputs),
        kappa=kappa,
        ip=Traced(
            value=kappa * math.sqrt(2) * ik3,
            unit="A",
            formula='ip = κ · √2 · I"k3, κ = 1.02 + 0.98 · e^(−3R/X)',
            inputs=(("κ", f"{kappa:.4f}"), ("R/X", f"{r_over_x:.4f}")),
        ),
    )


__all__ = [
    "RESISTANCE_TEMPERATURE_COEFFICIENT",
    "ShortCircuit",
    "cable_impedance_hot",
    "line_to_earth",
    "TransformerImpedance",
    "cable_impedance",
    "feeder_impedance",
    "three_phase_max",
    "transformer_impedance",
]
