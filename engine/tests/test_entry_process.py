from datetime import date

import pytest

from elec_engine.core import UnverifiedDataError
from elec_engine.data.entry_tools import compare, merge, template
from elec_engine.data.tables import parse_entry
from elec_engine.standards import find_table_spec
from tests.helpers import K_VALUES, filled_entry


def test_template_has_no_values() -> None:
    entry = template(find_table_spec(K_VALUES))
    assert entry["values"] == []
    assert all(axis["keys"] == [] for axis in entry["axes"])
    assert entry["source"]["locator"] == "Clause 434.5.2, Table 43A"


def test_matching_entries_merge_into_a_verified_table() -> None:
    a = parse_entry(filled_entry("Alice"), "a")
    b = parse_entry(filled_entry("Bob"), "b")
    assert compare(a, b) == []
    verified = merge(a, b, date(2027, 1, 15))
    assert verified["verification"] == {
        "entered_by": "Alice",
        "checked_by": "Bob",
        "checked_on": "2027-01-15",
    }
    assert "entry" not in verified


def test_differences_are_located_cell_by_cell() -> None:
    a = parse_entry(filled_entry("Alice", value=115), "a")
    b = parse_entry(filled_entry("Bob", value=151), "b")
    [difference] = compare(a, b)
    assert difference.where == (
        "values[insulation=PVC, conductor_material=copper, section_band=all]"
    )
    with pytest.raises(UnverifiedDataError, match="differ in 1"):
        merge(a, b, date(2027, 1, 15))


def test_different_editions_do_not_merge() -> None:
    a = parse_entry(filled_entry("Alice"), "a")
    raw = filled_entry("Bob")
    raw["source"]["edition"] = "OTHER"
    assert [d.where for d in compare(a, parse_entry(raw, "b"))] == ["source.edition"]


def test_same_person_cannot_check_their_own_entry() -> None:
    a = parse_entry(filled_entry("Alice"), "a")
    with pytest.raises(UnverifiedDataError, match="two different people"):
        merge(a, parse_entry(filled_entry("ALICE"), "b"), date(2027, 1, 15))


def test_entry_must_match_the_module_spec() -> None:
    raw = filled_entry("Alice")
    raw["unit"] = "A"
    content = parse_entry(raw, "a").content
    with pytest.raises(UnverifiedDataError, match="unit"):
        find_table_spec(K_VALUES).require(content)
