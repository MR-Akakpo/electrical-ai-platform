from typing import Any

from elec_engine.data.entry_tools import template
from elec_engine.standards import find_table_spec

K_VALUES = "iec_60364_4_43.k_values"


def filled_entry(person: str, value: float = 1.0, **overrides: Any) -> dict[str, Any]:
    """A filled entry for the k-values table, with made-up numbers (test data only)."""
    entry = template(find_table_spec(K_VALUES))
    for axis in entry["axes"]:
        axis.pop("_help")
    entry["axes"][0]["keys"] = ["PVC", "XLPE"]
    entry["axes"][1]["keys"] = ["copper", "aluminium"]
    entry["axes"][2]["keys"] = ["all"]
    entry["values"] = [[[value], [2.0]], [[3.0], [None]]]
    entry["source"]["edition"] = "TEST"
    entry["entry"] = {"entered_by": person, "entered_on": "2026-12-18"}
    entry.update(overrides)
    return entry
