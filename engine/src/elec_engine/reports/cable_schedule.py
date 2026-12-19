"""Cable schedule (carnet de câbles): one row per circuit, from the circuit
notes, exportable as CSV for a spreadsheet.

A circuit that the engine refuses (unconfirmed data, out of scope) is kept
in the schedule with the reason, never dropped silently.
"""

from __future__ import annotations

import csv
import io
from collections.abc import Sequence
from dataclasses import dataclass

from elec_engine.core.errors import ElecEngineError
from elec_engine.reports.circuit_note import Circuit, circuit_note
from elec_engine.standards.iec.protective_conductor import simplified_pe_section

COLUMNS = (
    "circuit",
    "method",
    "conductor",
    "insulation",
    "section_mm2",
    "pe_mm2",
    "length_m",
    "ib_a",
    "in_a",
    "iz_a",
    "drop_from_origin_percent",
    "compliant",
    "remark",
)


@dataclass(frozen=True, slots=True)
class ScheduleRow:
    values: dict[str, str]


def cable_schedule(circuits: Sequence[Circuit]) -> list[ScheduleRow]:
    rows: list[ScheduleRow] = []
    for c in circuits:
        base = {
            "circuit": c.name,
            "method": c.installation.method,
            "conductor": c.installation.conductor_material,
            "insulation": c.installation.insulation,
            "length_m": f"{c.length_m:g}",
            "ib_a": f"{c.design_current_a:g}",
            "in_a": f"{c.rated_current_a:g}",
        }
        try:
            note = circuit_note(c)
        except ElecEngineError as error:
            rows.append(
                ScheduleRow(
                    {
                        **dict.fromkeys(COLUMNS, ""),
                        **base,
                        "compliant": "refused",
                        "remark": str(error),
                    }
                )
            )
            continue
        checks = {check.key: check for check in note.checks}
        section = note.cross_section_mm2
        pe = c.pe_section_mm2 or simplified_pe_section(section).value
        iz = checks["section"].traces[0].value
        drop = checks["voltage_drop"].value.rsplit("=", 1)[-1].strip().rstrip("%").strip()
        failed = [key for key, check in checks.items() if not check.compliant]
        rows.append(
            ScheduleRow(
                {
                    **base,
                    "section_mm2": f"{section:g}",
                    "pe_mm2": f"{pe:g}",
                    "iz_a": f"{iz:.1f}",
                    "drop_from_origin_percent": drop,
                    "compliant": "yes" if note.compliant else "no",
                    "remark": ", ".join(failed),
                }
            )
        )
    return rows


def to_csv(rows: Sequence[ScheduleRow]) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow(row.values)
    return buffer.getvalue()
