"""Photovoltaic arrays: maximum string voltage and string overcurrent
protection.

Maximum open-circuit voltage at the lowest cell temperature, from the module
data sheet (physics, no table):

    Uoc,max = Ns · Uoc,STC · (1 + βUoc · (Tmin − 25 °C)),   βUoc in 1/K (negative)

String overcurrent protection, IEC 60364-7-712:2017, 712.433.1.101.2, as
quoted by two free sources: Schneider Electric, Electrical Installation
Guide, "PV System: how to ensure safety during normal operation", and GSES
(technical article on AS/NZS 5033:2014, the same rules):

* rating In: 1.5 · Isc,MOD < In < 2.4 · Isc,MOD, and In ≤ the module's maximum
  overcurrent protection rating (IMOD_MAX_OCPR, its reverse-current rating);
* when it is needed: the sources differ. The Schneider guide (IEC 60364-7-712)
  requires it when 1.35 · IRM < (Np − 1) · Isc,MOD; AS/NZS 5033:2014 when
  (Np − 1) · Isc,MOD > IMOD_MAX_OCPR. The second, stricter test is kept:
  it asks for protection in every case the first one does.

Not covered: string cable sizing (the editions differ on the factor applied to
Isc) and DC arc-fault detection.
"""

from __future__ import annotations

from dataclasses import dataclass

from elec_engine.core.citation import Source, Traced
from elec_engine.core.errors import InvalidInputError

FUSE_MIN_FACTOR = 1.5
FUSE_MAX_FACTOR = 2.4

SOURCES = (
    Source(
        "Schneider Electric, Electrical Installation Guide",
        "wiki edition",
        "PV System: how to ensure safety during normal operation "
        "(citing IEC 60364-7-712:2017, 712.433.1.101.2)",
    ),
    Source(
        "GSES, Overcurrent protection (technical article)",
        "online",
        "AS/NZS 5033:2014 string protection rules",
    ),
)


def max_string_voltage(
    modules_in_series: int,
    open_circuit_voltage_stc_v: float,
    voltage_temperature_coefficient_per_k: float,
    minimum_cell_temperature_c: float,
) -> Traced[float]:
    """Highest string open-circuit voltage, at the lowest cell temperature.

    ``voltage_temperature_coefficient_per_k``: βUoc as a fraction per kelvin,
    e.g. -0.0029 for -0.29 %/K.
    """
    if modules_in_series < 1 or open_circuit_voltage_stc_v <= 0:
        raise InvalidInputError("Give at least one module and a positive Uoc")
    if not -0.01 <= voltage_temperature_coefficient_per_k <= 0:
        raise InvalidInputError("βUoc is a small negative fraction per kelvin (e.g. -0.0029)")
    if minimum_cell_temperature_c > 25:
        raise InvalidInputError("The minimum cell temperature is normally below 25 °C")
    factor = 1 + voltage_temperature_coefficient_per_k * (minimum_cell_temperature_c - 25)
    return Traced(
        value=modules_in_series * open_circuit_voltage_stc_v * factor,
        unit="V",
        formula="Uoc,max = Ns · Uoc,STC · (1 + βUoc · (Tmin − 25))",
        inputs=(
            ("Ns", str(modules_in_series)),
            ("Uoc,STC", f"{open_circuit_voltage_stc_v} V"),
            ("βUoc", f"{voltage_temperature_coefficient_per_k} /K"),
            ("Tmin", f"{minimum_cell_temperature_c} °C"),
        ),
    )


@dataclass(frozen=True, slots=True)
class StringProtection:
    required: bool
    min_rating_a: float  # exclusive
    max_rating_a: float  # inclusive where it is IMOD_MAX_OCPR
    reverse_current_a: float  # (Np − 1) · Isc,MOD
    notes: tuple[str, ...]


def string_protection(
    parallel_strings: int,
    module_short_circuit_current_a: float,
    module_max_overcurrent_protection_a: float,
) -> StringProtection:
    if parallel_strings < 1:
        raise InvalidInputError("At least one string")
    if module_short_circuit_current_a <= 0 or module_max_overcurrent_protection_a <= 0:
        raise InvalidInputError("Currents must be positive")
    isc = module_short_circuit_current_a
    reverse = (parallel_strings - 1) * isc
    required = reverse > module_max_overcurrent_protection_a
    low = FUSE_MIN_FACTOR * isc
    high = min(FUSE_MAX_FACTOR * isc, module_max_overcurrent_protection_a)
    notes: list[str] = []
    if required and high <= low:
        notes.append(
            "No rating fits: 1.5 · Isc,MOD is not below the module's maximum protection "
            "rating; reduce the number of strings per protected group"
        )
    return StringProtection(
        required=required,
        min_rating_a=low,
        max_rating_a=high,
        reverse_current_a=reverse,
        notes=tuple(notes),
    )
