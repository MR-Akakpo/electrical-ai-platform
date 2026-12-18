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

Not covered yet: minimum currents (cable temperature at the end of the fault),
single-phase and two-phase faults (need zero-sequence impedances), motor
contributions, meshed networks.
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


@dataclass(frozen=True, slots=True)
class ShortCircuit:
    impedance_ohm: complex
    ik3: Traced[float]
    kappa: float
    ip: Traced[float]


def three_phase_max(c_max: float, nominal_voltage_v: float, *impedances: complex) -> ShortCircuit:
    """I"k3 and ip for the series impedances given (feeder, transformer, cables...)."""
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
    "ShortCircuit",
    "TransformerImpedance",
    "cable_impedance",
    "feeder_impedance",
    "three_phase_max",
    "transformer_impedance",
]
