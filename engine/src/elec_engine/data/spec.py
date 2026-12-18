"""What a standard module expects of a table, before anyone has entered it."""

from __future__ import annotations

from dataclasses import dataclass

from elec_engine.core.errors import UnverifiedDataError
from elec_engine.data.tables import TableContent


@dataclass(frozen=True, slots=True)
class AxisSpec:
    name: str
    unit: str
    description: str


@dataclass(frozen=True, slots=True)
class TableSpec:
    """A table a module needs.

    ``locator`` is where we expect to find the table in ``document``. It is
    written from the catalogue, not from the standard itself, so
    ``locator_confirmed`` stays False until whoever enters the table has checked
    it against their copy and corrected it if needed.
    """

    table_id: str
    standard: str
    title: str
    unit: str
    document: str
    locator: str
    axes: tuple[AxisSpec, ...]
    locator_confirmed: bool = False
    notes: str = ""

    def check(self, content: TableContent) -> list[str]:
        """Return every way ``content`` departs from this spec (empty list = conforms)."""
        problems: list[str] = []
        if content.table_id != self.table_id:
            problems.append(f"table_id {content.table_id!r} != {self.table_id!r}")
        if content.standard != self.standard:
            problems.append(f"standard {content.standard!r} != {self.standard!r}")
        if content.unit != self.unit:
            problems.append(f"unit {content.unit!r} != {self.unit!r}")
        if content.source.document != self.document:
            problems.append(f"source.document {content.source.document!r} != {self.document!r}")
        expected = [(axis.name, axis.unit) for axis in self.axes]
        found = [(axis.name, axis.unit) for axis in content.axes]
        if found != expected:
            problems.append(f"axes {found} != {expected}")
        return problems

    def require(self, content: TableContent) -> None:
        problems = self.check(content)
        if problems:
            raise UnverifiedDataError(f"{self.table_id}: " + "; ".join(problems))
