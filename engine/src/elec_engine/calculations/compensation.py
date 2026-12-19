"""Power factor correction: reactive power to install, effect on current and
losses, and the harmonic order at which the capacitor bank resonates with the
supply.

All of it follows from circuit theory, with no table:

* Qc = P · (tan φ1 − tan φ2): the reactive power drawn falls from P·tan φ1 to
  P·tan φ2 at constant active power;
* at constant active power and voltage, the line current scales as 1/cos φ,
  so Joule losses scale as (cos φ1 / cos φ2)²;
* the bank (reactance falling as 1/h) and the supply short-circuit reactance
  (rising as h) form a parallel circuit that resonates at
  h0 = √(Ssc / Qc), Ssc the short-circuit power at the bank's busbar.

The same results appear in Schneider Electric's Electrical Installation Guide,
chapter L ("Power factor correction"), used here to check the examples.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from elec_engine.core.citation import Source, Traced
from elec_engine.core.errors import InvalidInputError

EIG_L = Source(
    "Schneider Electric, Electrical Installation Guide",
    "wiki edition",
    "chapter L, Power factor correction (Qc = P (tan φ1 − tan φ2); h0 = √(Ssc/Q))",
    note="used to check the worked examples; the formulas follow from circuit theory",
)


def _check_pf(pf: float, name: str) -> None:
    if not 0 < pf <= 1:
        raise InvalidInputError(f"{name} must be in (0, 1]")


def required_reactive_power(
    active_power_kw: float, pf_initial: float, pf_target: float
) -> Traced[float]:
    """Capacitor reactive power (kvar) to raise the power factor."""
    if active_power_kw <= 0:
        raise InvalidInputError("Active power must be positive")
    _check_pf(pf_initial, "Initial power factor")
    _check_pf(pf_target, "Target power factor")
    if pf_target < pf_initial:
        raise InvalidInputError("The target power factor must not be below the initial one")
    tan1 = math.tan(math.acos(pf_initial))
    tan2 = math.tan(math.acos(pf_target))
    return Traced(
        value=active_power_kw * (tan1 - tan2),
        unit="kvar",
        formula="Qc = P · (tan φ1 − tan φ2)",
        sources=(EIG_L,),
        inputs=(
            ("P", f"{active_power_kw} kW"),
            ("cos φ1", f"{pf_initial}"),
            ("cos φ2", f"{pf_target}"),
            ("tan φ1", f"{tan1:.4f}"),
            ("tan φ2", f"{tan2:.4f}"),
        ),
    )


@dataclass(frozen=True, slots=True)
class CorrectionEffect:
    current_ratio: float  # I2 / I1
    loss_ratio: float  # P_loss2 / P_loss1
    apparent_power_kva_before: float
    apparent_power_kva_after: float


def correction_effect(
    active_power_kw: float, pf_initial: float, pf_target: float
) -> CorrectionEffect:
    """Current, losses and apparent power before and after correction."""
    if active_power_kw <= 0:
        raise InvalidInputError("Active power must be positive")
    _check_pf(pf_initial, "Initial power factor")
    _check_pf(pf_target, "Target power factor")
    ratio = pf_initial / pf_target
    return CorrectionEffect(
        current_ratio=ratio,
        loss_ratio=ratio**2,
        apparent_power_kva_before=active_power_kw / pf_initial,
        apparent_power_kva_after=active_power_kw / pf_target,
    )


def resonance_order(short_circuit_power_kva: float, bank_kvar: float) -> Traced[float]:
    """Harmonic order of the parallel resonance between bank and supply."""
    if short_circuit_power_kva <= 0 or bank_kvar <= 0:
        raise InvalidInputError("Short-circuit power and bank rating must be positive")
    return Traced(
        value=math.sqrt(short_circuit_power_kva / bank_kvar),
        unit="1",
        formula="h0 = √(Ssc / Qc)",
        sources=(EIG_L,),
        inputs=(("Ssc", f"{short_circuit_power_kva} kVA"), ("Qc", f"{bank_kvar} kvar")),
    )


def transformer_short_circuit_power(rated_power_kva: float, usc_percent: float) -> float:
    """Ssc at the LV busbar of a transformer fed by an infinite network: Sn / usc."""
    if rated_power_kva <= 0 or not 0 < usc_percent < 100:
        raise InvalidInputError("Give a positive rating and usc between 0 and 100 %")
    return rated_power_kva * 100 / usc_percent
