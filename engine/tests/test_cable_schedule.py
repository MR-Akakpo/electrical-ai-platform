import csv
import dataclasses
import io

from elec_engine.calculations.design_current import SystemType
from elec_engine.reports.cable_schedule import COLUMNS, cable_schedule, to_csv
from elec_engine.reports.circuit_note import Circuit
from elec_engine.standards.iec.cable_sizing import Installation

CIRCUIT = Circuit(
    name="Atelier, prises",
    design_current_a=39,
    rated_current_a=40,
    installation=Installation("C", "copper", "PVC", 3),
    length_m=50,
    nominal_voltage_v=400,
    system=SystemType.THREE_PHASE,
    power_factor=0.85,
    installation_type="B: supplied from a private LV supply",
    use="other uses",
    upstream_drop_percent=1.0,
    trip_current_a=400,
    pe_section_mm2=6,
)


def test_schedule_rows_and_csv() -> None:
    long = dataclasses.replace(CIRCUIT, name="Long", length_m=80)
    refused = dataclasses.replace(
        CIRCUIT,
        name="Alu",
        installation=Installation("A1", "aluminium", "XLPE", 3),
        rated_current_a=63,
        design_current_a=60,
    )
    no_pe = dataclasses.replace(CIRCUIT, name="Sans PE", trip_current_a=None, pe_section_mm2=None)
    rows = cable_schedule([CIRCUIT, long, refused, no_pe])
    values = [r.values for r in rows]
    assert values[0]["section_mm2"] == "6" and values[0]["compliant"] == "yes"
    assert values[1]["compliant"] == "no" and values[1]["remark"] == "tn_length"
    assert values[2]["compliant"] == "refused" and "unconfirmed" in values[2]["remark"]
    assert values[3]["pe_mm2"] == "6"  # simplified rule
    parsed = list(csv.DictReader(io.StringIO(to_csv(rows))))
    assert tuple(parsed[0].keys()) == COLUMNS
    assert parsed[0]["drop_from_origin_percent"] == "3.73"
