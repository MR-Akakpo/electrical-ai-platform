"""Normative tables: format, loading and lookup.

A table is a JSON file named ``<table_id>.json``. There are two kinds:

* an **entry**: one person's transcription of a table from the standard
  (``"entry": {"entered_by", "entered_on"}``). The engine never computes with it.
* a **verified table**: two independent entries of the same table that matched
  value for value, merged by ``elec-tables compare``
  (``"verification": {"entered_by", "checked_by", "checked_on"}``).

``load_table`` returns verified tables only. Tables under copyright are not
shipped in the public repository: users who hold the standard keep them in a
local folder named by ``ELEC_ENGINE_DATA_DIR``.

Format (``format: 1``)::

    {
      "format": 1,
      "table_id": "iec_60364_4_43.k_values",
      "standard": "iec",
      "title": "...",
      "unit": "A·s^0.5/mm²",
      "source": {"document": "IEC 60364-4-43", "edition": "2008", "locator": "Table 43A"},
      "axes": [
        {"name": "conductor_material", "unit": "", "keys": ["copper", "aluminium"]},
        {"name": "insulation", "unit": "", "keys": ["PVC", "XLPE"]}
      ],
      "values": [[1, 2], [3, 4]],
      "verification": {"entered_by": "A", "checked_by": "B", "checked_on": "2027-01-15"}
    }

``values`` is nested in axis order. ``null`` marks a cell the standard leaves
empty; looking it up raises instead of returning a value.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from elec_engine.core.citation import Source
from elec_engine.core.errors import (
    InvalidInputError,
    MissingNormativeDataError,
    UnverifiedDataError,
)

FORMAT_VERSION = 1
DATA_DIR_ENV = "ELEC_ENGINE_DATA_DIR"
BUNDLED_DATA_DIR = Path(__file__).with_name("tables")

Key = str | int | float
Cell = float | None


@dataclass(frozen=True, slots=True)
class Axis:
    name: str
    unit: str
    keys: tuple[Key, ...]

    def index(self, key: Key) -> int:
        for position, candidate in enumerate(self.keys):
            if _same_key(candidate, key):
                return position
        raise InvalidInputError(
            f"{key!r} is not a value of {self.name!r} in this table; "
            f"the table gives {list(self.keys)}"
        )


@dataclass(frozen=True, slots=True)
class Verification:
    entered_by: str
    checked_by: str
    checked_on: date


@dataclass(frozen=True, slots=True)
class Entry:
    entered_by: str
    entered_on: date


@dataclass(frozen=True, slots=True)
class TableContent:
    """What a table says, independent of who entered or checked it."""

    table_id: str
    standard: str
    title: str
    unit: str
    source: Source
    axes: tuple[Axis, ...]
    values: Any

    def lookup(self, **coordinates: Key) -> float:
        """Exact lookup. No interpolation or extrapolation: the caller applies the
        standard's own rule for values between rows."""
        names = [axis.name for axis in self.axes]
        if sorted(coordinates) != sorted(names):
            raise InvalidInputError(f"{self.table_id}: expected coordinates {names}")
        cell: Any = self.values
        for axis in self.axes:
            cell = cell[axis.index(coordinates[axis.name])]
        if cell is None:
            raise MissingNormativeDataError(
                f"{self.table_id}: the standard gives no value for {coordinates}"
            )
        return float(cell)


@dataclass(frozen=True, slots=True)
class NormativeTable:
    content: TableContent
    verification: Verification

    @property
    def table_id(self) -> str:
        return self.content.table_id

    def lookup(self, **coordinates: Key) -> float:
        return self.content.lookup(**coordinates)


@dataclass(frozen=True, slots=True)
class TableEntry:
    content: TableContent
    entry: Entry


# --------------------------------------------------------------------------- loading


def load_table(table_id: str, data_dir: Path | None = None) -> NormativeTable:
    """Load a verified table, from ``data_dir``, then ``ELEC_ENGINE_DATA_DIR``,
    then the tables bundled with the engine."""
    path = find_table_file(table_id, data_dir)
    table = parse_verified(read_json(path), path)
    if table.table_id != table_id:
        raise UnverifiedDataError(f"{path}: table_id {table.table_id!r} != {table_id!r}")
    return table


def find_table_file(table_id: str, data_dir: Path | None = None) -> Path:
    if not table_id or "/" in table_id or "\\" in table_id or table_id.startswith("."):
        raise MissingNormativeDataError(f"Invalid table id {table_id!r}")
    for folder in search_folders(data_dir):
        candidate = folder / f"{table_id}.json"
        if candidate.is_file():
            return candidate
    raise MissingNormativeDataError(
        f"Normative table {table_id!r} is not loaded. Enter it from the source standard "
        f"(see docs/saisie-des-tables.md) or point {DATA_DIR_ENV} to a folder that holds it."
    )


def search_folders(data_dir: Path | None = None) -> list[Path]:
    folders = [data_dir] if data_dir is not None else []
    if local := os.environ.get(DATA_DIR_ENV):
        folders.append(Path(local))
    folders.append(BUNDLED_DATA_DIR)
    return folders


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise UnverifiedDataError(f"{path}: invalid JSON ({error})") from error


def parse_verified(raw: Any, origin: Path | str) -> NormativeTable:
    content = parse_content(raw, origin)
    if "entry" in raw:
        raise UnverifiedDataError(
            f"{origin}: this is a single entry, not a verified table. "
            "Compare it with a second, independent entry (elec-tables compare)."
        )
    try:
        check = raw["verification"]
        verification = Verification(
            entered_by=_name(check["entered_by"]),
            checked_by=_name(check["checked_by"]),
            checked_on=date.fromisoformat(check["checked_on"]),
        )
    except (KeyError, TypeError, ValueError) as error:
        raise UnverifiedDataError(
            f"{origin}: missing or malformed verification ({error})"
        ) from error
    if verification.entered_by.casefold() == verification.checked_by.casefold():
        raise UnverifiedDataError(f"{origin}: the checker must be a different person")
    return NormativeTable(content=content, verification=verification)


def parse_entry(raw: Any, origin: Path | str) -> TableEntry:
    content = parse_content(raw, origin)
    try:
        info = raw["entry"]
        entry = Entry(
            entered_by=_name(info["entered_by"]),
            entered_on=date.fromisoformat(info["entered_on"]),
        )
    except (KeyError, TypeError, ValueError) as error:
        raise UnverifiedDataError(f"{origin}: missing or malformed entry ({error})") from error
    return TableEntry(content=content, entry=entry)


def parse_content(raw: Any, origin: Path | str) -> TableContent:
    if not isinstance(raw, dict):
        raise UnverifiedDataError(f"{origin}: a table must be a JSON object")
    try:
        if raw["format"] != FORMAT_VERSION:
            raise UnverifiedDataError(f"{origin}: unsupported format {raw['format']!r}")
        axes = tuple(_parse_axis(axis) for axis in raw["axes"])
        content = TableContent(
            table_id=_text(raw["table_id"]),
            standard=_text(raw["standard"]),
            title=_text(raw["title"]),
            unit=str(raw["unit"]),
            source=Source(**raw["source"]),
            axes=axes,
            values=raw["values"],
        )
    except UnverifiedDataError:
        raise
    except (KeyError, TypeError, ValueError) as error:
        raise UnverifiedDataError(f"{origin}: incomplete or malformed table ({error})") from error
    if not axes:
        raise UnverifiedDataError(f"{origin}: a table needs at least one axis")
    _check_shape(content.values, axes, origin, ())
    return content


def content_to_json(content: TableContent) -> dict[str, Any]:
    return {
        "format": FORMAT_VERSION,
        "table_id": content.table_id,
        "standard": content.standard,
        "title": content.title,
        "unit": content.unit,
        "source": {
            "document": content.source.document,
            "edition": content.source.edition,
            "locator": content.source.locator,
            "note": content.source.note,
        },
        "axes": [
            {"name": axis.name, "unit": axis.unit, "keys": list(axis.keys)} for axis in content.axes
        ],
        "values": content.values,
    }


# --------------------------------------------------------------------------- helpers


def _parse_axis(raw: Any) -> Axis:
    keys = raw["keys"]
    if not isinstance(keys, list) or not keys:
        raise ValueError(f"axis {raw.get('name')!r} needs a non-empty list of keys")
    for key in keys:
        if isinstance(key, bool) or not isinstance(key, str | int | float):
            raise ValueError(f"axis key {key!r} must be a string or a number")
    for i, key in enumerate(keys):
        if any(_same_key(key, other) for other in keys[i + 1 :]):
            raise ValueError(f"axis {raw['name']!r} repeats key {key!r}")
    return Axis(name=_text(raw["name"]), unit=str(raw["unit"]), keys=tuple(keys))


def _check_shape(
    values: Any, axes: tuple[Axis, ...], origin: Path | str, at: tuple[int, ...]
) -> None:
    if not axes:
        if values is not None and (isinstance(values, bool) or not isinstance(values, int | float)):
            raise UnverifiedDataError(f"{origin}: value at {list(at)} must be a number or null")
        return
    axis = axes[0]
    if not isinstance(values, list) or len(values) != len(axis.keys):
        raise UnverifiedDataError(
            f"{origin}: values at {list(at)} must be a list of {len(axis.keys)} "
            f"items, one per {axis.name!r} key"
        )
    for i, item in enumerate(values):
        _check_shape(item, axes[1:], origin, (*at, i))


def _same_key(a: Key, b: Key) -> bool:
    if isinstance(a, str) or isinstance(b, str):
        return isinstance(a, str) and isinstance(b, str) and a == b
    return float(a) == float(b)


def _text(value: Any) -> str:
    text = str(value).strip()
    if not text:
        raise ValueError("empty text")
    return text


def _name(value: Any) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("a person's name is required")
    return value.strip()
