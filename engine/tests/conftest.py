import json
from collections.abc import Callable
from pathlib import Path

import pytest

from elec_engine.data.tables import BUNDLED_DATA_DIR, DATA_DIR_ENV


@pytest.fixture
def unconfirm(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Callable[[str, str], None]:
    """Make one cell of a one-axis bundled table unconfirmed, for the test only."""

    def apply(table_id: str, key: str) -> None:
        raw = json.loads((BUNDLED_DATA_DIR / f"{table_id}.json").read_text(encoding="utf-8"))
        axis = raw["axes"][0]
        raw["values"][axis["keys"].index(key)] = None
        raw["derivation"]["flags"].append(
            {"at": {axis["name"]: key}, "reason": "unconfirmed", "detail": "test"}
        )
        (tmp_path / f"{table_id}.json").write_text(json.dumps(raw), encoding="utf-8")
        monkeypatch.setenv(DATA_DIR_ENV, str(tmp_path))

    return apply
