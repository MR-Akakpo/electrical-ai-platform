import json
from pathlib import Path
from typing import Any

import pytest

from elec_engine.core import MissingNormativeDataError, UnverifiedDataError
from elec_engine.data import DATA_DIR_ENV, load_table


def _table(**overrides: Any) -> dict[str, Any]:
    table: dict[str, Any] = {
        "table_id": "demo.table",
        "standard": "iec",
        "unit": "A",
        "source": {"document": "DEMO 1", "edition": "2020", "locator": "Table 1"},
        "verification": {"entered_by": "A", "checked_by": "B", "checked_on": "2026-12-18"},
        "values": {"1.5": 1},
    }
    table.update(overrides)
    return table


def _write(folder: Path, content: dict[str, Any]) -> None:
    (folder / f"{content['table_id']}.json").write_text(json.dumps(content), encoding="utf-8")


def test_loads_a_sourced_and_checked_table(tmp_path: Path) -> None:
    _write(tmp_path, _table())
    table = load_table("demo.table", tmp_path)
    assert table.source.label() == "DEMO 1:2020, Table 1"
    assert table.values == {"1.5": 1}


def test_missing_table_fails_closed(tmp_path: Path) -> None:
    with pytest.raises(MissingNormativeDataError):
        load_table("absent.table", tmp_path)


def test_local_folder_from_environment(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _write(tmp_path, _table())
    monkeypatch.setenv(DATA_DIR_ENV, str(tmp_path))
    assert load_table("demo.table").unit == "A"


@pytest.mark.parametrize(
    "bad",
    [
        {"verification": {"entered_by": "A", "checked_by": "a", "checked_on": "2026-12-18"}},
        {"verification": {"entered_by": "A", "checked_by": "", "checked_on": "2026-12-18"}},
        {"source": {"document": "DEMO 1", "edition": "", "locator": "Table 1"}},
        {"source": {"document": "DEMO 1"}},
    ],
)
def test_rejects_unverified_tables(tmp_path: Path, bad: dict[str, Any]) -> None:
    _write(tmp_path, _table(**bad))
    with pytest.raises(UnverifiedDataError):
        load_table("demo.table", tmp_path)


def test_rejects_path_traversal(tmp_path: Path) -> None:
    with pytest.raises(MissingNormativeDataError):
        load_table("../secret", tmp_path)
