"""Tools for the two-person entry process: template, comparison, merge."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any

from elec_engine.core.errors import UnverifiedDataError
from elec_engine.data.spec import TableSpec
from elec_engine.data.tables import FORMAT_VERSION, TableEntry, content_to_json


def template(spec: TableSpec) -> dict[str, Any]:
    """An empty entry to fill from the standard. Keys and values are left empty on purpose."""
    return {
        "format": FORMAT_VERSION,
        "table_id": spec.table_id,
        "standard": spec.standard,
        "title": spec.title,
        "unit": spec.unit,
        "source": {
            "document": spec.document,
            "edition": "",
            "locator": spec.locator,
            "note": "",
        },
        "axes": [
            {"name": axis.name, "unit": axis.unit, "keys": [], "_help": axis.description}
            for axis in spec.axes
        ],
        "values": [],
        "entry": {"entered_by": "", "entered_on": ""},
    }


@dataclass(frozen=True, slots=True)
class Difference:
    where: str
    first: Any
    second: Any

    def __str__(self) -> str:
        return f"{self.where}: {self.first!r} ≠ {self.second!r}"


def compare(first: TableEntry, second: TableEntry) -> list[Difference]:
    """Every difference between two entries of the same table, cell by cell."""
    a, b = first.content, second.content
    differences: list[Difference] = []
    for field in ("table_id", "standard", "unit"):
        if getattr(a, field) != getattr(b, field):
            differences.append(Difference(field, getattr(a, field), getattr(b, field)))
    for field in ("document", "edition", "locator"):
        if getattr(a.source, field) != getattr(b.source, field):
            differences.append(
                Difference(f"source.{field}", getattr(a.source, field), getattr(b.source, field))
            )
    if [(x.name, x.unit, x.keys) for x in a.axes] != [(x.name, x.unit, x.keys) for x in b.axes]:
        for i in range(max(len(a.axes), len(b.axes))):
            left = a.axes[i] if i < len(a.axes) else None
            right = b.axes[i] if i < len(b.axes) else None
            if left != right:
                differences.append(
                    Difference(
                        f"axes[{i}]",
                        None if left is None else (left.name, left.unit, list(left.keys)),
                        None if right is None else (right.name, right.unit, list(right.keys)),
                    )
                )
        return differences  # cells cannot be aligned when axes differ
    _compare_cells(a.values, b.values, a.axes, (), differences)
    return differences


def merge(first: TableEntry, second: TableEntry, checked_on: date) -> dict[str, Any]:
    """Merge two matching entries by two different people into a verified table."""
    if first.entry.entered_by.casefold() == second.entry.entered_by.casefold():
        raise UnverifiedDataError("The two entries must come from two different people")
    differences = compare(first, second)
    if differences:
        raise UnverifiedDataError(
            f"The entries differ in {len(differences)} place(s); resolve them against "
            "the standard first:\n" + "\n".join(f"  - {d}" for d in differences)
        )
    verified = content_to_json(first.content)
    verified["verification"] = {
        "entered_by": first.entry.entered_by,
        "checked_by": second.entry.entered_by,
        "checked_on": checked_on.isoformat(),
    }
    return verified


def _compare_cells(
    left: Any, right: Any, axes: Any, at: tuple[str, ...], out: list[Difference]
) -> None:
    if not axes:
        if left != right:
            out.append(Difference("values[" + ", ".join(at) + "]", left, right))
        return
    axis = axes[0]
    for key, l_item, r_item in zip(axis.keys, left, right, strict=True):
        _compare_cells(l_item, r_item, axes[1:], (*at, f"{axis.name}={key}"), out)
