import json
from pathlib import Path

import pytest

from elec_engine.data.cli import main
from tests.helpers import K_VALUES, filled_entry


def _dump(path: Path, data: object) -> Path:
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_full_two_person_workflow(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["template", K_VALUES, "-o", str(tmp_path / "blank.json")]) == 0
    a = _dump(tmp_path / "a.json", filled_entry("Alice"))
    b = _dump(tmp_path / "b.json", filled_entry("Bob"))
    assert main(["validate", str(a), str(b)]) == 0
    data = tmp_path / "data"
    data.mkdir()
    out = data / f"{K_VALUES}.json"
    assert main(["compare", str(a), str(b), "--merge", str(out), "--checked-on", "2027-01-15"]) == 0
    assert main(["validate", str(out)]) == 0
    capsys.readouterr()
    assert main(["status", "--data-dir", str(data)]) == 0
    assert "IEC core: partial (1/17 verified, 16 provisional)" in capsys.readouterr().out


def test_compare_reports_differences(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    a = _dump(tmp_path / "a.json", filled_entry("Alice", value=115))
    b = _dump(tmp_path / "b.json", filled_entry("Bob", value=151))
    assert main(["compare", str(a), str(b), "--merge", str(tmp_path / "out.json")]) == 1
    assert "1 difference" in capsys.readouterr().out
    assert not (tmp_path / "out.json").exists()


def test_validate_flags_a_bad_file(tmp_path: Path) -> None:
    bad = _dump(tmp_path / "bad.json", {"format": 1})
    assert main(["validate", str(bad)]) == 1


def test_unknown_table_is_an_error() -> None:
    assert main(["template", "nope"]) == 2
