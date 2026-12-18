"""How much of a module's normative data is actually available and verified."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from elec_engine.core.errors import MissingNormativeDataError, UnverifiedDataError
from elec_engine.data.tables import load_table
from elec_engine.standards.base import DataStatus, StandardModule


@dataclass(frozen=True, slots=True)
class Coverage:
    """``verified``: transcribed from the official standard by two people.
    ``provisional``: computed and cross-checked, pending official comparison."""

    module_id: str
    required: tuple[str, ...]
    verified: tuple[str, ...]
    provisional: tuple[str, ...]
    missing: tuple[str, ...]
    invalid: tuple[tuple[str, str], ...]

    @property
    def status(self) -> DataStatus:
        if self.required and len(self.verified) == len(self.required):
            return DataStatus.VERIFIED
        return DataStatus.PARTIAL if self.verified or self.provisional else DataStatus.NOT_LOADED


def coverage(module: StandardModule, data_dir: Path | None = None) -> Coverage:
    verified: list[str] = []
    provisional: list[str] = []
    missing: list[str] = []
    invalid: list[tuple[str, str]] = []
    for spec in module.required_tables:
        try:
            table = load_table(spec.table_id, data_dir)
            spec.require(table.content)
        except MissingNormativeDataError:
            missing.append(spec.table_id)
        except UnverifiedDataError as error:
            invalid.append((spec.table_id, str(error)))
        else:
            (provisional if table.is_provisional else verified).append(spec.table_id)
    return Coverage(
        module_id=module.id,
        required=tuple(spec.table_id for spec in module.required_tables),
        verified=tuple(verified),
        provisional=tuple(provisional),
        missing=tuple(missing),
        invalid=tuple(invalid),
    )
