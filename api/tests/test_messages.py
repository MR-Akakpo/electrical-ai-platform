"""Every refusal of the engine has a French and a Spanish version."""

import ast
from pathlib import Path

import elec_engine
import pytest
from fastapi.testclient import TestClient

from elec_api.main import create_app
from elec_api.messages import CATALOGUE, translate

REFUSALS = {"InvalidInputError", "MissingNormativeDataError", "DisputedNormativeDataError"}


def _templates() -> set[str]:
    found = set()
    for path in Path(elec_engine.__file__).parent.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not (isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call)):
                continue
            if getattr(node.exc.func, "id", "") not in REFUSALS:
                continue
            text = node.exc.args[0]
            parts = text.values if isinstance(text, ast.JoinedStr) else [text]
            found.add("".join(p.value if isinstance(p, ast.Constant) else "{}" for p in parts))  # type: ignore[misc]
    return found


def test_catalogue_covers_the_engine() -> None:
    templates = _templates()
    assert len(templates) > 150
    assert templates - {entry[0] for entry in CATALOGUE} == set()


@pytest.mark.parametrize("entry", CATALOGUE, ids=lambda e: e[0][:40])
def test_each_entry_is_reached_and_keeps_its_values(entry: tuple[str, str, str]) -> None:
    english, *others = entry
    values = [f"v{i}" for i in range(english.count("{}"))]
    answers = translate(english.format(*values))
    for language, text in zip(("fr", "es"), others, strict=True):
        assert text.count("{}") == len(values)
        expected = text.format(*values)
        assert answers[language] == expected[0].upper() + expected[1:]


def test_api_gives_the_translations() -> None:
    client = TestClient(create_app())
    body = {"active_power_w": 9000, "voltage_v": 400, "system": "three_phase"}
    answer = client.post("/calculations/design-current", json=body)
    assert answer.status_code == 422
    assert "facteur de puissance" in answer.json()["translations"]["fr"]
    assert translate("not an engine message") == {}
