"""Normative tables.

Rules a table must meet before the engine uses it:

1. It cites its source precisely (document, edition, table or clause).
2. It was entered by one person and checked against the source by another.

Tables under copyright are not shipped in the public repository. Users who
hold the standard put them in a local folder named by ``ELEC_ENGINE_DATA_DIR``.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from elec_engine.core.citation import Source
from elec_engine.core.errors import MissingNormativeDataError, UnverifiedDataError

DATA_DIR_ENV = "ELEC_ENGINE_DATA_DIR"
BUNDLED_DATA_DIR = Path(__file__).with_name("tables")


@dataclass(frozen=True, slots=True)
class Verification:
    entered_by: str
    checked_by: str
    checked_on: date


@dataclass(frozen=True, slots=True)
class NormativeTable:
    table_id: str
    standard: str
    unit: str
    source: Source
    verification: Verification
    values: Any


def load_table(table_id: str, data_dir: Path | None = None) -> NormativeTable:
    """Load a table by id, from ``data_dir``, then the local folder, then the bundled tables."""
    path = _find(table_id, data_dir)
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise UnverifiedDataError(f"{path}: invalid JSON ({error})") from error
    return _parse(raw, table_id, path)


def _find(table_id: str, data_dir: Path | None) -> Path:
    if not table_id or "/" in table_id or "\\" in table_id or table_id.startswith("."):
        raise MissingNormativeDataError(f"Invalid table id {table_id!r}")
    folders = [data_dir] if data_dir is not None else []
    if local := os.environ.get(DATA_DIR_ENV):
        folders.append(Path(local))
    folders.append(BUNDLED_DATA_DIR)
    for folder in folders:
        candidate = folder / f"{table_id}.json"
        if candidate.is_file():
            return candidate
    raise MissingNormativeDataError(
        f"Normative table {table_id!r} is not loaded. Enter it from the source standard "
        f"or point {DATA_DIR_ENV} to a folder that holds it."
    )


def _parse(raw: Any, table_id: str, path: Path) -> NormativeTable:
    if not isinstance(raw, dict):
        raise UnverifiedDataError(f"{path}: a table must be a JSON object")
    try:
        if raw["table_id"] != table_id:
            raise UnverifiedDataError(f"{path}: table_id {raw['table_id']!r} != {table_id!r}")
        source = Source(**raw["source"])
        check = raw["verification"]
        verification = Verification(
            entered_by=str(check["entered_by"]).strip(),
            checked_by=str(check["checked_by"]).strip(),
            checked_on=date.fromisoformat(check["checked_on"]),
        )
        table = NormativeTable(
            table_id=table_id,
            standard=str(raw["standard"]),
            unit=str(raw["unit"]),
            source=source,
            verification=verification,
            values=raw["values"],
        )
    except (KeyError, TypeError, ValueError) as error:
        if isinstance(error, UnverifiedDataError):
            raise
        raise UnverifiedDataError(f"{path}: incomplete or malformed table ({error})") from error
    if not verification.entered_by or not verification.checked_by:
        raise UnverifiedDataError(f"{path}: entered_by and checked_by are both required")
    if verification.entered_by.casefold() == verification.checked_by.casefold():
        raise UnverifiedDataError(f"{path}: the checker must be a different person")
    return table
