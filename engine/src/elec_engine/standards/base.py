"""Interface every standard module implements."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from elec_engine.core.units import UnitSystem
from elec_engine.data.spec import TableSpec
from elec_engine.regional.settings import Frequency


class DataStatus(StrEnum):
    """How far a module's normative data has been entered and verified."""

    NOT_LOADED = "not_loaded"
    """No verified table yet. Calculations needing them raise MissingNormativeDataError."""

    PARTIAL = "partial"
    """Some required tables are available (verified or provisional), others are not."""

    VERIFIED = "verified"
    """Every required table is loaded, sourced and double-checked."""


@dataclass(frozen=True, slots=True)
class StandardModule:
    """Description of a standard module.

    A national module names the module it builds on (``extends``). The IEC core
    extends nothing. ``required_tables`` lists the tables the module needs before
    it can produce final results. Its data status is computed from the tables
    actually available (``standards.coverage``), never declared by hand.
    """

    id: str
    name: str
    documents: tuple[str, ...]
    regions: tuple[str, ...]
    default_frequency: Frequency
    default_unit_system: UnitSystem
    extends: str | None = None
    required_tables: tuple[TableSpec, ...] = field(default_factory=tuple)
