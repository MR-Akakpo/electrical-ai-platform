import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from elec_engine.core import InvalidInputError, MissingNormativeDataError, UnverifiedDataError
from elec_engine.data import DATA_DIR_ENV, load_table
from elec_engine.data.entry_tools import merge
from elec_engine.data.tables import parse_entry
from tests.helpers import K_VALUES, filled_entry


def _verified() -> dict[str, Any]:
    a, b = filled_entry("Alice"), filled_entry("Bob")
    return merge(parse_entry(a, "a"), parse_entry(b, "b"), date(2026, 12, 18))


def _write(folder: Path, content: dict[str, Any]) -> None:
    (folder / f"{content['table_id']}.json").write_text(json.dumps(content), encoding="utf-8")


def test_loads_a_verified_table_and_looks_up_exact_keys(tmp_path: Path) -> None:
    _write(tmp_path, _verified())
    table = load_table(K_VALUES, tmp_path)
    assert table.verification is not None
    assert table.verification.checked_by == "Bob"
    assert table.lookup(insulation="XLPE", conductor_material="copper", section_band="all") == 3.0


def test_lookup_never_guesses(tmp_path: Path) -> None:
    _write(tmp_path, _verified())
    table = load_table(K_VALUES, tmp_path)
    with pytest.raises(MissingNormativeDataError):  # cell left empty by the standard
        table.lookup(insulation="XLPE", conductor_material="aluminium", section_band="all")
    with pytest.raises(InvalidInputError):  # key not in the table
        table.lookup(insulation="EPR", conductor_material="copper", section_band="all")
    with pytest.raises(InvalidInputError):  # missing coordinate
        table.lookup(insulation="PVC", conductor_material="copper")


def test_missing_table_fails_closed(tmp_path: Path) -> None:
    with pytest.raises(MissingNormativeDataError):
        load_table("absent.table", tmp_path)


def test_local_folder_from_environment(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _write(tmp_path, _verified())
    monkeypatch.setenv(DATA_DIR_ENV, str(tmp_path))
    assert load_table(K_VALUES).content.unit == "A·s^0.5/mm²"


def test_a_single_entry_is_never_used(tmp_path: Path) -> None:
    _write(tmp_path, filled_entry("Alice"))
    with pytest.raises(UnverifiedDataError, match="single entry"):
        load_table(K_VALUES, tmp_path)


@pytest.mark.parametrize(
    "change",
    [
        lambda t: t["verification"].update(checked_by="alice"),
        lambda t: t["verification"].update(checked_by=""),
        lambda t: t["source"].update(edition=""),
        lambda t: t.pop("verification"),
        lambda t: t.update(values=[[[1.0], [2.0]]]),
        lambda t: t.update(values=[[["1"], [2.0]], [[3.0], [None]]]),
        lambda t: t["axes"][0].update(keys=["PVC", "PVC"]),
        lambda t: t.update(format=2),
    ],
)
def test_rejects_unverified_or_malformed_tables(tmp_path: Path, change: Any) -> None:
    table = _verified()
    change(table)
    _write(tmp_path, table)
    with pytest.raises(UnverifiedDataError):
        load_table(K_VALUES, tmp_path)


def test_rejects_path_traversal(tmp_path: Path) -> None:
    with pytest.raises(MissingNormativeDataError):
        load_table("../secret", tmp_path)
