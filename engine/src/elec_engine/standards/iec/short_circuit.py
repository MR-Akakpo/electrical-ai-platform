"""IEC 60909-0 maximum three-phase short-circuit current with the voltage
factors c taken from the derived table (cross-checked, pending comparison
with the official standard). A factor that is not confirmed is refused."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from elec_engine.calculations.short_circuit import (
    ShortCircuit,
    cable_impedance,
    cable_impedance_hot,
    feeder_impedance,
    three_phase_max,
    transformer_impedance,
)
from elec_engine.core.citation import Traced
from elec_engine.core.errors import InvalidInputError
from elec_engine.data.tables import load_table

C_TABLE = "iec_60909_0.voltage_factor_c"
LV_RANGE = {
    6: "LV 100 V-1 kV, tolerance +6 %",
    10: "LV 100 V-1 kV, tolerance +10 %",
}


@dataclass(frozen=True, slots=True)
class Cable:
    resistance_ohm_per_km: float  # at 20 °C
    reactance_ohm_per_km: float
    length_m: float
    parallel: int = 1


def _hv_range(voltage_v: float) -> str:
    if 1_000 < voltage_v <= 35_000:
        return "MV above 1 kV up to 35 kV"
    if 35_000 < voltage_v <= 230_000:
        return "HV above 35 kV up to 230 kV"
    raise InvalidInputError("The feeder voltage must be above 1 kV and up to 230 kV")


def lv_three_phase_max(
    feeder_voltage_v: float,
    feeder_sc_current_a: float,
    transformer_power_va: float,
    transformer_lv_voltage_v: float,
    transformer_ukr_percent: float,
    transformer_losses_w: float,
    nominal_voltage_v: float,
    cables: tuple[Cable, ...] = (),
    lv_tolerance_percent: int = 10,
    feeder_r_over_x: float = 0.1,
    data_dir: Path | None = None,
) -> tuple[ShortCircuit, tuple[Traced[float], ...]]:
    """I"k3 max at the end of ``cables`` (or at the transformer terminals).

    Returns the result and the c factors used, each traced to the table.
    """
    if lv_tolerance_percent not in LV_RANGE:
        raise InvalidInputError("LV tolerance class must be 6 or 10 (%)")
    table = load_table(C_TABLE, data_dir)
    hv_key = _hv_range(feeder_voltage_v)
    c_hv = table.lookup(nominal_voltage_range=hv_key, case="cmax")
    c_lv = table.lookup(nominal_voltage_range=LV_RANGE[lv_tolerance_percent], case="cmax")
    ratio = feeder_voltage_v / transformer_lv_voltage_v
    zq = feeder_impedance(c_hv, feeder_voltage_v, feeder_sc_current_a, ratio, feeder_r_over_x)
    zt = transformer_impedance(
        transformer_power_va,
        transformer_lv_voltage_v,
        transformer_ukr_percent,
        transformer_losses_w,
        c_lv,
    )
    zl = [
        cable_impedance(c.resistance_ohm_per_km, c.reactance_ohm_per_km, c.length_m, c.parallel)
        for c in cables
    ]
    result = three_phase_max(c_lv, nominal_voltage_v, zq, zt.corrected, *zl)
    source = table.content.source
    used = (
        Traced(
            value=c_hv,
            unit="1",
            formula="cmax (feeder)",
            sources=(source,),
            inputs=(("range", hv_key),),
        ),
        Traced(
            value=c_lv,
            unit="1",
            formula="cmax (LV)",
            sources=(source,),
            inputs=(("range", LV_RANGE[lv_tolerance_percent]),),
        ),
    )
    return result, used


def lv_three_phase_min(
    feeder_voltage_v: float,
    feeder_min_sc_current_a: float,
    transformer_power_va: float,
    transformer_lv_voltage_v: float,
    transformer_ukr_percent: float,
    transformer_losses_w: float,
    nominal_voltage_v: float,
    cables: tuple[Cable, ...],
    end_temperature_c: float,
    lv_tolerance_percent: int = 10,
    feeder_r_over_x: float = 0.1,
    data_dir: Path | None = None,
) -> tuple[ShortCircuit, tuple[Traced[float], ...]]:
    """I"k3 min: cmin, minimum feeder level, cables at ``end_temperature_c``.

    KT keeps cmax (IEC 60909-0). For a protection check, take the conductor
    temperature limit at the end of the fault (e.g. 160 °C PVC, 250 °C XLPE).
    """
    if lv_tolerance_percent not in LV_RANGE:
        raise InvalidInputError("LV tolerance class must be 6 or 10 (%)")
    table = load_table(C_TABLE, data_dir)
    hv_key = _hv_range(feeder_voltage_v)
    lv_key = LV_RANGE[lv_tolerance_percent]
    c_hv_min = table.lookup(nominal_voltage_range=hv_key, case="cmin")
    c_lv_min = table.lookup(nominal_voltage_range=lv_key, case="cmin")
    c_lv_max = table.lookup(nominal_voltage_range=lv_key, case="cmax")
    ratio = feeder_voltage_v / transformer_lv_voltage_v
    zq = feeder_impedance(
        c_hv_min, feeder_voltage_v, feeder_min_sc_current_a, ratio, feeder_r_over_x
    )
    zt = transformer_impedance(
        transformer_power_va,
        transformer_lv_voltage_v,
        transformer_ukr_percent,
        transformer_losses_w,
        c_lv_max,
    )
    zl = [
        cable_impedance_hot(
            c.resistance_ohm_per_km,
            c.reactance_ohm_per_km,
            c.length_m,
            end_temperature_c,
            c.parallel,
        )
        for c in cables
    ]
    result = three_phase_max(c_lv_min, nominal_voltage_v, zq, zt.corrected, *zl)
    source = table.content.source
    used = tuple(
        Traced(value=v, unit="1", formula=name, sources=(source,), inputs=(("range", key),))
        for v, name, key in (
            (c_hv_min, "cmin (feeder)", hv_key),
            (c_lv_min, "cmin (LV)", lv_key),
            (c_lv_max, "cmax (LV, for KT)", lv_key),
        )
    )
    return result, used
