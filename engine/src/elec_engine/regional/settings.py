"""Regional settings: frequency, nominal voltages, unit system and language."""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum

from elec_engine.core.errors import InvalidInputError
from elec_engine.core.units import UnitSystem

SUPPORTED_LOCALES = ("fr", "en", "es")


class Frequency(IntEnum):
    HZ_50 = 50
    HZ_60 = 60


@dataclass(frozen=True, slots=True)
class RegionalSettings:
    """Settings chosen per project. They never override a standard's rules."""

    frequency: Frequency
    line_to_line_voltage_v: float
    line_to_neutral_voltage_v: float
    unit_system: UnitSystem = UnitSystem.METRIC
    locale: str = "fr"

    def __post_init__(self) -> None:
        if self.line_to_line_voltage_v <= 0 or self.line_to_neutral_voltage_v <= 0:
            raise InvalidInputError("Nominal voltages must be positive")
        if self.line_to_neutral_voltage_v >= self.line_to_line_voltage_v:
            raise InvalidInputError("Line-to-neutral voltage must be below line-to-line voltage")
        if self.locale not in SUPPORTED_LOCALES:
            raise InvalidInputError(
                f"Unsupported locale {self.locale!r}; expected one of {SUPPORTED_LOCALES}"
            )
