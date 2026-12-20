"""Normative tables: format, loading and lookup.

A table is a JSON file named ``<table_id>.json``. There are two kinds:

* an **entry**: one person's transcription of a table from the standard
  (``"entry": {"entered_by", "entered_on"}``). The engine never computes with it.
* a **verified table**: two independent entries of the same table that matched
  value for value, merged by ``elec-tables compare``
  (``"verification": {"entered_by", "checked_by", "checked_on"}``).
* a **derived table**: values computed from published physics, or taken from
  the consensus of several free sources, then cross-checked against at least
  two independent sources (``"derivation": {...}``, built by
  ``elec_engine.derivations``). Its status is always "pending comparison with
  the official standard". A cell on which sources disagree, or that fewer than
  two sources confirm, is left empty and flagged: looking it up raises.

``load_table`` returns verified and derived tables, never single entries.
Tables under copyright are not shipped in the public repository: users who
hold the standard keep them in a local folder named by ``ELEC_ENGINE_DATA_DIR``.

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
from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum
from pathlib import Path
from typing import Any

from elec_engine.core.citation import Source
from elec_engine.core.errors import (
    DisputedNormativeDataError,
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


class Provenance(StrEnum):
    VERIFIED_TRANSCRIPTION = "verified_transcription"
    """Transcribed from the official standard by two people, entries matched."""

    COMPUTED_CROSS_CHECKED = "computed_cross_checked"
    """Computed from published physics, cross-checked against free sources."""

    CROSS_CHECKED_CONSENSUS = "cross_checked_consensus"
    """Not computable: taken where several free sources agree."""


PENDING_OFFICIAL = "pending_official_comparison"
DERIVED_KINDS = (Provenance.COMPUTED_CROSS_CHECKED, Provenance.CROSS_CHECKED_CONSENSUS)
MIN_INDEPENDENT_SOURCES = 2


@dataclass(frozen=True, slots=True)
class Flag:
    """A cell left empty on purpose, with the reason."""

    at: tuple[tuple[str, Key], ...]
    reason: str
    detail: str


@dataclass(frozen=True, slots=True)
class Ruling:
    """An engineer's decision on a cell the sources did not settle."""

    at: tuple[tuple[str, Key], ...]
    value: float
    decided_by: str
    decided_on: date
    rule: str
    reason: str


@dataclass(frozen=True, slots=True)
class Derivation:
    kind: Provenance
    method: str
    sources_checked: tuple[str, ...]
    flags: tuple[Flag, ...] = field(default_factory=tuple)
    rulings: tuple[Ruling, ...] = field(default_factory=tuple)
    raw: Any = None


@dataclass(frozen=True, slots=True)
class NormativeTable:
    content: TableContent
    provenance: Provenance
    verification: Verification | None = None
    derivation: Derivation | None = None

    @property
    def table_id(self) -> str:
        return self.content.table_id

    @property
    def is_provisional(self) -> bool:
        """True until the values have been compared with the official standard."""
        return self.provenance is not Provenance.VERIFIED_TRANSCRIPTION

    def lookup(self, **coordinates: Key) -> float:
        try:
            return self.content.lookup(**coordinates)
        except MissingNormativeDataError:
            flag = self._flag_at(coordinates)
            if flag is None:
                raise
            raise DisputedNormativeDataError(
                f"{self.table_id} {coordinates}: {flag.reason}. {flag.detail}"
            ) from None

    def flag(self, **coordinates: Key) -> Flag | None:
        """Why a cell is empty (disputed, unconfirmed, not_tabulated), if it is flagged."""
        return self._flag_at(coordinates)

    def _flag_at(self, coordinates: dict[str, Key]) -> Flag | None:
        if self.derivation is None:
            return None
        for flag in self.derivation.flags:
            if all(_same_key(coordinates[name], key) for name, key in flag.at):
                return flag
        return None


@dataclass(frozen=True, slots=True)
class TableEntry:
    content: TableContent
    entry: Entry


# --------------------------------------------------------------------------- loading


def load_table(table_id: str, data_dir: Path | None = None) -> NormativeTable:
    """Load a verified table, from ``data_dir``, then ``ELEC_ENGINE_DATA_DIR``,
    then the tables bundled with the engine."""
    path = find_table_file(table_id, data_dir)
    table = parse_table(read_json(path), path)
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


def parse_table(raw: Any, origin: Path | str) -> NormativeTable:
    """Parse a verified or derived table. Single entries are refused."""
    content = parse_content(raw, origin)
    if "entry" in raw:
        raise UnverifiedDataError(
            f"{origin}: this is a single entry, not a verified table. "
            "Compare it with a second, independent entry (elec-tables compare)."
        )
    if "derivation" in raw and "verification" in raw:
        raise UnverifiedDataError(f"{origin}: a table is either verified or derived, not both")
    if "derivation" in raw:
        derivation = _parse_derivation(raw["derivation"], content, origin)
        return NormativeTable(content=content, provenance=derivation.kind, derivation=derivation)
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
    return NormativeTable(
        content=content,
        provenance=Provenance.VERIFIED_TRANSCRIPTION,
        verification=verification,
    )


def _parse_derivation(raw: Any, content: TableContent, origin: Path | str) -> Derivation:
    kind = raw.get("kind") if isinstance(raw, dict) else None
    if kind not in {derived.value for derived in DERIVED_KINDS}:
        raise UnverifiedDataError(f"{origin}: unknown derivation kind {kind!r}")
    try:
        if raw["status"] != PENDING_OFFICIAL:
            raise UnverifiedDataError(
                f"{origin}: a derived table stays {PENDING_OFFICIAL!r} until it is compared "
                "with the official standard and transcribed as a verified table"
            )
        checks = raw["cross_checks"]
        sources = tuple(_text(check["source"]["url"]) for check in checks)
        flags = tuple(
            Flag(
                at=tuple((str(name), key) for name, key in flag["at"].items()),
                reason=_text(flag["reason"]),
                detail=str(flag.get("detail", "")),
            )
            for flag in raw["flags"]
        )
        rulings = tuple(
            Ruling(
                at=tuple((str(name), key) for name, key in ruling["at"].items()),
                value=float(ruling["value"]),
                decided_by=_name(ruling["decided_by"]),
                decided_on=date.fromisoformat(ruling["decided_on"]),
                rule=_text(ruling["rule"]),
                reason=_text(ruling["reason"]),
            )
            for ruling in raw.get("rulings", [])
        )
        derivation = Derivation(
            kind=Provenance(raw["kind"]),
            method=_text(raw["method"]),
            sources_checked=sources,
            flags=flags,
            rulings=rulings,
            raw=raw,
        )
    except UnverifiedDataError:
        raise
    except (KeyError, TypeError, ValueError, AttributeError) as error:
        raise UnverifiedDataError(f"{origin}: malformed derivation ({error})") from error
    if len(set(sources)) < MIN_INDEPENDENT_SOURCES:
        raise UnverifiedDataError(
            f"{origin}: a derived table needs at least {MIN_INDEPENDENT_SOURCES} "
            "independent cross-check sources"
        )
    for flag in flags:
        coordinates = dict(flag.at)
        try:
            cell: Any = content.values
            for axis in content.axes:
                cell = cell[axis.index(coordinates[axis.name])]
        except (KeyError, InvalidInputError) as error:
            raise UnverifiedDataError(f"{origin}: flag at unknown cell {coordinates}") from error
        if cell is not None:
            raise UnverifiedDataError(f"{origin}: flagged cell {coordinates} must be empty")
    for ruling in derivation.rulings:
        coordinates = dict(ruling.at)
        try:
            ruled = content.lookup(**coordinates)
        except (InvalidInputError, MissingNormativeDataError) as error:
            raise UnverifiedDataError(f"{origin}: ruling on unusable cell {coordinates}") from error
        if ruled != ruling.value:
            raise UnverifiedDataError(f"{origin}: cell {coordinates} differs from its ruling")
    return derivation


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
