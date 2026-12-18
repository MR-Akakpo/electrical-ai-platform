"""Interface every standard module implements."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from elec_engine.core.units import UnitSystem
from elec_engine.regional.settings import Frequency


class DataStatus(StrEnum):
    """How far a module's normative data has been entered and verified."""

    NOT_LOADED = "not_loaded"
    """Structure only. Calculations needing its tables raise MissingNormativeDataError."""

    PARTIAL = "partial"
    """Some tables are loaded and verified, others are still missing."""

    VERIFIED = "verified"
    """Every table the module needs is loaded, sourced and double-checked."""


@dataclass(frozen=True, slots=True)
class StandardModule:
    """Description of a standard module.

    A national module names the module it builds on (``extends``). The IEC core
    extends nothing. ``required_tables`` lists the table identifiers the module
    needs before it can produce final results.
    """

    id: str
    name: str
    documents: tuple[str, ...]
    regions: tuple[str, ...]
    default_frequency: Frequency
    default_unit_system: UnitSystem
    extends: str | None = None
    required_tables: tuple[str, ...] = field(default_factory=tuple)
    data_status: DataStatus = DataStatus.NOT_LOADED
