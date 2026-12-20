"""Build the derived tables and their cross-check reports.

    python -m elec_engine.derivations.build          # write the tables
    python -m elec_engine.derivations.build --check  # fail if a written table is stale

Rule for every cell, without exception:

* computed tables: the computed value, rounded like the table, is kept only if
  at least two independent sources give that cell and every source that gives
  it agrees (compared at that source's own precision);
* consensus tables (nothing to compute): the value is kept only if at least two
  sources give it and all of them agree;
* otherwise the cell is left empty and flagged, with every observation, so
  that an engineer can settle it against the official standard;
* an engineer's ruling (``rulings`` in the cross-check record: value, who,
  when, rule, reason) fills a flagged cell. The ruling and the observations it
  settled stay recorded in the table. A ruling on a cell that is not flagged
  is an error, so rulings never override agreeing sources silently.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from elec_engine.data.spec import TableSpec
from elec_engine.data.tables import (
    BUNDLED_DATA_DIR,
    FORMAT_VERSION,
    MIN_INDEPENDENT_SOURCES,
    PENDING_OFFICIAL,
    Key,
    Provenance,
    parse_table,
)
from elec_engine.derivations.physics import adiabatic_k, round_half_up, temperature_correction
from elec_engine.derivations.sources import SOURCES
from elec_engine.derivations.validation import render as render_validations
from elec_engine.derivations.validation import run_all as run_validations
from elec_engine.standards import find_table_spec

CROSSCHECK_DIR = Path(__file__).with_name("crosschecks")
REPORT_PATH = Path(__file__).with_name("REPORT.md")
EDITION = "not compared: computed or cross-checked"
NOTE = (
    "Computed and cross-checked against free sources, pending comparison with the "
    "official standard. Not a transcription of the standard."
)


@dataclass(frozen=True, slots=True)
class Input:
    name: str
    value: str
    sources: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Definition:
    table_id: str
    kind: Provenance
    method: str
    formula: str
    decimals: int
    axes: tuple[tuple[str, tuple[Key, ...]], ...]
    inputs: tuple[Input, ...]
    compute: Callable[[dict[str, Key]], float | None] | None


# --------------------------------------------------------------------- definitions

TEMPERATURES: tuple[Key, ...] = tuple(range(10, 85, 5))
INSULATIONS_TEMPERATURE: tuple[Key, ...] = ("PVC", "XLPE/EPR")
MAX_CONDUCTOR_TEMPERATURE = {"PVC": 70.0, "XLPE/EPR": 90.0}
CONDUCTOR_TEMPERATURE_SOURCES = (
    "eupen_lv_2022",
    "schneider_eig_sc_withstand",
    "myelectrical_fault_ratings",
)


def _temperature_compute(reference: float, axis: str) -> Callable[[dict[str, Key]], float | None]:
    def compute(at: dict[str, Key]) -> float | None:
        theta_max = MAX_CONDUCTOR_TEMPERATURE[str(at["insulation"])]
        ambient = float(at[axis])
        if ambient >= theta_max:
            return None
        return temperature_correction(theta_max, ambient, reference)

    return compute


def _temperature_definition(table_id: str, axis: str, reference: float) -> Definition:
    return Definition(
        table_id=table_id,
        kind=Provenance.COMPUTED_CROSS_CHECKED,
        method="steady-state heat balance (Neher-McGrath), same thermal resistance",
        formula=f"k = √((θc − θa) / (θc − {reference:g}))",
        decimals=2,
        axes=((axis, TEMPERATURES), ("insulation", INSULATIONS_TEMPERATURE)),
        inputs=(
            Input(
                "θc, maximum conductor temperature in normal service",
                "PVC 70 °C, XLPE/EPR 90 °C",
                CONDUCTOR_TEMPERATURE_SOURCES,
            ),
            Input(
                "reference temperature of the current-carrying capacity tables",
                f"{reference:g} °C",
                ("schneider_eig_cable_sizing", "eupen_lv_2022"),
            ),
            Input("heat balance", "I²·R·T = θc − θa", ("wikipedia_neher_mcgrath",)),
        ),
        compute=_temperature_compute(reference, axis),
    )


MATERIALS = {
    # Qc [J/(K·mm³)], β [°C], ρ20 [Ω·mm]
    "copper": (3.45e-3, 234.5, 17.241e-6),
    "aluminium": (2.5e-3, 228.0, 28.267e-6),
}
K_TEMPERATURES = {
    # insulation -> {section band -> (θi, θf)}
    "PVC 70 °C": {"up_to_300mm2": (70.0, 160.0), "above_300mm2": (70.0, 140.0)},
    "XLPE/EPR 90 °C": {"up_to_300mm2": (90.0, 250.0), "above_300mm2": (90.0, 250.0)},
    "rubber 60 °C": {"up_to_300mm2": (60.0, 200.0), "above_300mm2": (60.0, 200.0)},
}


def _k_compute(at: dict[str, Key]) -> float:
    qc, beta, rho = MATERIALS[str(at["conductor_material"])]
    theta_i, theta_f = K_TEMPERATURES[str(at["insulation"])][str(at["section_band"])]
    return adiabatic_k(qc, beta, rho, theta_i, theta_f)


METHODS: tuple[Key, ...] = ("A1", "A2", "B1", "B2", "C", "D1", "D2")
SECTIONS: tuple[Key, ...] = (1.5, 2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120, 150, 185, 240, 300)


def _ampacity_definition(table_id: str, insulation: str) -> Definition:
    return Definition(
        table_id=table_id,
        kind=Provenance.CROSS_CHECKED_CONSENSUS,
        method=(
            "consensus of free sources reproducing IEC 60364-5-52 (2009 edition onwards, "
            "with D1 in ducts and D2 direct in ground)"
        ),
        formula=(
            "none used to fill cells; the D2 column is checked for plausibility against "
            "the IEC 60287 model (see Model validations)"
        ),
        decimals=1,
        axes=(
            ("installation_method", METHODS),
            ("conductor_material", ("copper", "aluminium")),
            ("cross_section", SECTIONS),
        ),
        inputs=(
            Input(
                "reference conditions",
                f"{insulation}; air 30 °C (A1 to C); ground 20 °C, 2.5 K·m/W, 0.7 m (D1, D2)",
                ("eupen_lv_2022", "prysmian_asean_lv_electrical"),
            ),
        ),
        compute=None,
    )


EFG_ARRANGEMENTS: tuple[Key, ...] = (
    "E: multi-core, 2 loaded conductors",
    "E: multi-core, 3 loaded conductors",
    "F: single-core, 2 loaded conductors, touching",
    "F: single-core, 3 loaded conductors, trefoil",
    "F: single-core, 3 loaded conductors, flat touching",
    "G: single-core, 3 loaded conductors, flat spaced horizontally",
    "G: single-core, 3 loaded conductors, flat spaced vertically",
)
EFG_SECTIONS: tuple[Key, ...] = SECTIONS + (400, 500, 630)


def _efg_definition(table_id: str, insulation: str) -> Definition:
    return Definition(
        table_id=table_id,
        kind=Provenance.CROSS_CHECKED_CONSENSUS,
        method="consensus of free sources reproducing IEC 60364-5-52 (methods E, F, G)",
        formula="none used to fill cells",
        decimals=1,
        axes=(
            ("arrangement", EFG_ARRANGEMENTS),
            ("conductor_material", ("copper", "aluminium")),
            ("cross_section", EFG_SECTIONS),
        ),
        inputs=(
            Input(
                "reference conditions",
                f"{insulation}; free air at 30 °C",
                ("eupen_lv_2022", "prysmian_asean_lv_electrical"),
            ),
        ),
        compute=None,
    )


NF_DWELLING_CIRCUITS: tuple[Key, ...] = (
    "lighting",
    "sockets 16 A on 1.5 mm²",
    "sockets 16 A on 2.5 mm²",
    "kitchen worktop sockets",
    "dedicated appliance circuit (dishwasher, washing machine, dryer, oven, freezer)",
    "roller shutters",
    "electric heating up to 4500 W",
    "cooking hob or cooker, single-phase",
    "electric vehicle socket or 16 A charging point",
    "ventilation (VMC)",
    "non-instantaneous water heater",
    "cooking hob or cooker, three-phase",
    "electric vehicle charging point 32 A",
)


NEC_AMBIENT_UPPER: tuple[Key, ...] = tuple(range(10, 90, 5))


def _nec_ambient_compute(at: dict[str, Key]) -> float | None:
    rating = float(at["temperature_rating"])
    ambient = float(at["ambient_upper_c"])  # the table uses the warmest value of each range
    if ambient >= rating:
        return None
    return temperature_correction(rating, ambient, 30.0)


NEC_SIZES: tuple[Key, ...] = (
    "14",
    "12",
    "10",
    "8",
    "6",
    "4",
    "3",
    "2",
    "1",
    "1/0",
    "2/0",
    "3/0",
    "4/0",
    "250",
    "300",
    "350",
    "400",
    "500",
    "600",
    "700",
    "750",
    "800",
    "900",
    "1000",
    "1250",
    "1500",
    "1750",
    "2000",
)


def _nf_dwelling_definition(table_id: str, decimals: int) -> Definition:
    return Definition(
        table_id=table_id,
        kind=Provenance.CROSS_CHECKED_CONSENSUS,
        method="consensus of free publications reproducing NF C 15-100 part 7-771",
        formula="none: values set by the standard, not computed here",
        decimals=decimals,
        axes=(("circuit_type", NF_DWELLING_CIRCUITS),),
        inputs=(
            Input(
                "edition",
                "NF C 15-100 as reproduced by the sources (2015 edition and amendments); "
                "not compared with the official text",
                ("nexans_sections_calibres", "legrand_infographie_nfc15100"),
            ),
        ),
        compute=None,
    )


def _factor_definition(
    table_id: str,
    axes: tuple[tuple[str, tuple[Key, ...]], ...],
    decimals: int = 2,
    sources: tuple[str, ...] = ("eupen_lv_2022", "prysmian_asean_lv_electrical"),
) -> Definition:
    return Definition(
        table_id=table_id,
        kind=Provenance.CROSS_CHECKED_CONSENSUS,
        method="consensus of free sources reproducing IEC 60364-5-52 (2009 edition onwards)",
        formula="none: values set by the standard, not computed here",
        decimals=decimals,
        axes=axes,
        inputs=(
            Input(
                "edition",
                "IEC 60364-5-52:2009 as reproduced by the sources; "
                "not compared with the official text",
                sources,
            ),
        ),
        compute=None,
    )


IEC_60228_SECTIONS: tuple[Key, ...] = (
    1.5,
    2.5,
    4,
    6,
    10,
    16,
    25,
    35,
    50,
    70,
    95,
    120,
    150,
    185,
    240,
    300,
    400,
    500,
    630,
)

DEFINITIONS: tuple[Definition, ...] = (
    _temperature_definition("iec_60364_5_52.ambient_air_correction", "ambient_temperature", 30.0),
    _temperature_definition(
        "iec_60364_5_52.ground_temperature_correction", "ground_temperature", 20.0
    ),
    Definition(
        table_id="iec_60364_4_43.k_values",
        kind=Provenance.COMPUTED_CROSS_CHECKED,
        method="adiabatic heating of the conductor during a short circuit",
        formula="k = √(Qc·(β + 20) / ρ20 · ln((β + θf) / (β + θi)))",
        decimals=0,
        axes=(
            ("insulation", tuple(K_TEMPERATURES)),
            ("conductor_material", tuple(MATERIALS)),
            ("section_band", ("up_to_300mm2", "above_300mm2")),
        ),
        inputs=(
            Input(
                "copper: Qc, β, ρ20",
                "3.45e-3 J/(K·mm³), 234.5 °C, 17.241e-6 Ω·mm",
                ("mycableengineering_k", "myelectrical_fault_ratings"),
            ),
            Input(
                "aluminium: Qc, β, ρ20",
                "2.5e-3 J/(K·mm³), 228 °C, 28.267e-6 Ω·mm",
                ("mycableengineering_k", "myelectrical_fault_ratings"),
            ),
            Input(
                "θi → θf",
                "PVC 70 → 160 °C (≤ 300 mm²), 70 → 140 °C (> 300 mm²); "
                "XLPE/EPR 90 → 250 °C; rubber 60 → 200 °C",
                ("schneider_eig_sc_withstand", "eupen_lv_2022", "myelectrical_fault_ratings"),
            ),
        ),
        compute=_k_compute,
    ),
    Definition(
        table_id="iec_60909_0.voltage_factor_c",
        kind=Provenance.CROSS_CHECKED_CONSENSUS,
        method="consensus of free sources describing IEC 60909-0 (2001 and 2016 editions)",
        formula="none: c is a convention of the standard, not a physical quantity",
        decimals=2,
        axes=(
            (
                "nominal_voltage_range",
                (
                    "LV 100 V-1 kV, tolerance +6 %",
                    "LV 100 V-1 kV, tolerance +10 %",
                    "MV above 1 kV up to 35 kV",
                    "HV above 35 kV up to 230 kV",
                ),
            ),
            ("case", ("cmax", "cmin")),
        ),
        inputs=(
            Input(
                "edition",
                "2001/2016 as described by the sources; IEC 60909-0:2026 (ed. 3) not checked",
                ("phasetophase_vision_iec60909",),
            ),
        ),
        compute=None,
    ),
    _ampacity_definition("iec_60364_5_52.ampacity_pvc_2_loaded", "PVC, conductor 70 °C"),
    _ampacity_definition("iec_60364_5_52.ampacity_xlpe_2_loaded", "XLPE/EPR, conductor 90 °C"),
    _ampacity_definition("iec_60364_5_52.ampacity_pvc_3_loaded", "PVC, conductor 70 °C"),
    _ampacity_definition("iec_60364_5_52.ampacity_xlpe_3_loaded", "XLPE/EPR, conductor 90 °C"),
    _factor_definition(
        "iec_60364_5_52.harmonic_reduction",
        (
            ("third_harmonic_band", ("0-15 %", "15-33 %", "33-45 %", "> 45 %")),
            ("size_selection_basis", ("phase current", "neutral current")),
        ),
        sources=("schneider_eig_neutral_sizing", "baggini_neutral_sizing"),
    ),
    Definition(
        table_id="nec.ampacity_raceway",
        kind=Provenance.CROSS_CHECKED_CONSENSUS,
        method="consensus of free publications reproducing NEC 2017+ Table 310.16",
        formula="none: values set by the standard, not computed here",
        decimals=0,
        axes=(
            ("conductor_material", ("copper", "aluminum")),
            ("temperature_rating", (60, 75, 90)),
            ("size", NEC_SIZES),
        ),
        inputs=(
            Input(
                "edition",
                "NEC 2017 and later as reproduced by the sources; not compared with NFPA 70",
                ("omnicable_nec_ampacity", "schneider_nec_2017_ampacity"),
            ),
        ),
        compute=None,
    ),
    Definition(
        table_id="nec.ambient_correction",
        kind=Provenance.COMPUTED_CROSS_CHECKED,
        method="steady-state heat balance (Neher-McGrath) at the warmest ambient of each range",
        formula="k = √((Tc − Ta) / (Tc − 30))",
        decimals=2,
        axes=(("temperature_rating", (60, 75, 90)), ("ambient_upper_c", NEC_AMBIENT_UPPER)),
        inputs=(
            Input("Tc, conductor temperature rating", "the column: 60, 75 or 90 °C", ()),
            Input(
                "reference ambient of Table 310.16",
                "30 °C",
                ("elliott_nec_2020_ambient", "schneider_nec_correction_adjustment"),
            ),
            Input("heat balance", "I²·R·T = Tc − Ta", ("wikipedia_neher_mcgrath",)),
        ),
        compute=_nec_ambient_compute,
    ),
    Definition(
        table_id="nec.adjustment_factors",
        kind=Provenance.CROSS_CHECKED_CONSENSUS,
        method="consensus of free publications reproducing the NEC adjustment table",
        formula="none: values set by the standard, not computed here",
        decimals=2,
        axes=(("conductors", ("4-6", "7-9", "10-20", "21-30", "31-40", "41+")),),
        inputs=(
            Input(
                "edition",
                "NEC 2017 and later as reproduced by the sources",
                ("omnicable_nec_ampacity_pdf", "schneider_nec_correction_adjustment"),
            ),
        ),
        compute=None,
    ),
    _nf_dwelling_definition("nf_c_15_100.dwelling_min_section", 1),
    _nf_dwelling_definition("nf_c_15_100.dwelling_max_breaker", 0),
    _nf_dwelling_definition("nf_c_15_100.dwelling_max_points", 0),
    _efg_definition("iec_60364_5_52.ampacity_pvc_methods_efg", "PVC, conductor 70 °C"),
    _efg_definition("iec_60364_5_52.ampacity_xlpe_methods_efg", "XLPE/EPR, conductor 90 °C"),
    _factor_definition(
        "iec_60364_5_52.soil_resistivity_correction",
        (
            ("laying", ("Cables in buried ducts", "Cables direct in the ground")),
            ("soil_thermal_resistivity", (0.5, 0.7, 1.0, 1.5, 2.0, 2.5, 3.0)),
        ),
    ),
    _factor_definition(
        "iec_60364_5_52.grouping_in_air",
        (
            (
                "arrangement",
                (
                    "1. bunched in air, on a surface, embedded or enclosed (methods A to F)",
                    "2. single layer on wall, floor or unperforated tray (method C)",
                    "3. single layer fixed directly under a wooden ceiling (method C)",
                    "4. single layer on perforated horizontal or vertical tray (methods E, F)",
                    "5. single layer on ladder support or cleats (methods E, F)",
                ),
            ),
            ("number_of_circuits", (1, 2, 3, 4, 5, 6, 7, 8, 9, 12, 16, 20)),
        ),
    ),
    _factor_definition(
        "iec_60364_5_52.grouping_buried_direct",
        (
            ("number_of_circuits", (2, 3, 4, 5, 6, 7, 8, 9, 12, 16, 20)),
            ("spacing", ("touching", "one cable diameter", "0.125 m", "0.25 m", "0.5 m")),
        ),
    ),
    _factor_definition(
        "iec_60364_5_52.grouping_buried_ducts",
        (
            ("number_of_circuits", tuple(range(2, 21))),
            (
                "spacing",
                tuple(
                    f"{kind}: {gap}"
                    for kind in (
                        "multi-core cables, one per duct",
                        "single-core cables, non-magnetic ducts",
                    )
                    for gap in ("ducts touching", "0.25 m", "0.5 m", "1.0 m")
                ),
            ),
        ),
    ),
    _factor_definition(
        "iec_60364_5_52.voltage_drop_limits",
        (
            (
                "installation_type",
                (
                    "A: supplied directly from a public LV distribution system",
                    "B: supplied from a private LV supply",
                ),
            ),
            ("use", ("lighting", "other uses")),
        ),
        decimals=0,
        sources=("schneider_eig_voltage_drop", "cabledatasheet_voltage_drop"),
    ),
    _factor_definition(
        "iec_60364_5_52.voltage_drop_resistivity",
        (("conductor_material", ("copper", "aluminium")),),
        decimals=4,
        sources=("prysmian_asean_lv_electrical", "cabledatasheet_voltage_drop"),
    ),
    Definition(
        table_id="iec_60228.conductor_resistance",
        kind=Provenance.CROSS_CHECKED_CONSENSUS,
        method="consensus of free publications reproducing IEC 60228 Table 2 (class 2)",
        formula="none: maximum values set by the standard, not computed here",
        decimals=4,
        axes=(
            ("conductor_material", ("copper", "aluminium")),
            ("cross_section", IEC_60228_SECTIONS),
        ),
        inputs=(
            Input(
                "edition",
                "IEC 60228:2004 as reproduced by the sources; not compared with the official text",
                ("mycableengineering_iec60228", "bayka_conductor_resistance"),
            ),
        ),
        compute=None,
    ),
)


# --------------------------------------------------------------------- building


def build(definition: Definition) -> tuple[dict[str, Any], dict[str, Any]]:
    """Return the table JSON and a summary for the report."""
    spec = find_table_spec(definition.table_id)
    record = json.loads(
        (CROSSCHECK_DIR / f"{definition.table_id}.json").read_text(encoding="utf-8")
    )
    observations = record["observations"]
    for observation in observations:
        if observation["source"] not in SOURCES:
            raise ValueError(f"unknown source {observation['source']!r}")

    flags: list[dict[str, Any]] = []
    rulings_applied: list[dict[str, Any]] = []
    rulings = list(record.get("rulings", []))
    for ruling in rulings:
        for field in ("at", "value", "decided_by", "decided_on", "rule", "reason"):
            if not ruling.get(field) and ruling.get(field) != 0:
                raise ValueError(f"ruling {ruling.get('at')} lacks {field!r}")
        _check_validation(ruling)
    counts = {"kept": 0, "ruled": 0, "disputed": 0, "unconfirmed": 0, "not_tabulated": 0}

    def cell(at: dict[str, Key]) -> float | None:
        seen = [
            (obs["source"], obs["decimals"], _observed(obs, at))
            for obs in observations
            if _covers(obs, at)
        ]
        computed = definition.compute(at) if definition.compute else None
        value, reason, detail = _decide(definition, computed, seen)
        ruling = next((r for r in rulings if r["at"] == at), None)
        if ruling is not None:
            if reason not in ("disputed", "unconfirmed"):
                raise ValueError(f"ruling on {at}, which is {reason}, not flagged")
            rulings.remove(ruling)
            rulings_applied.append({**ruling, "settled": f"{reason}: {detail}"})
            counts["ruled"] += 1
            return float(ruling["value"])
        counts[reason] += 1
        if reason != "kept":
            flags.append({"at": at, "reason": reason, "detail": detail})
        return value

    values = _grid(definition.axes, {}, cell)
    if rulings:
        raise ValueError(f"rulings on unknown cells: {[r['at'] for r in rulings]}")
    checks = [
        {
            "source": SOURCES[obs["source"]].as_json(),
            "cells_compared": len(obs["cells"]),
            **({"note": obs["note"]} if "note" in obs else {}),
        }
        for obs in observations
    ]
    table = {
        "format": FORMAT_VERSION,
        "table_id": definition.table_id,
        "standard": spec.standard,
        "title": spec.title,
        "unit": spec.unit,
        "source": {
            "document": spec.document,
            "edition": EDITION,
            "locator": f"{spec.locator} (presumed)",
            "note": NOTE,
        },
        "axes": [
            {"name": name, "unit": axis.unit, "keys": list(keys)}
            for (name, keys), axis in zip(definition.axes, spec.axes, strict=True)
        ],
        "values": values,
        "derivation": {
            "kind": definition.kind.value,
            "status": PENDING_OFFICIAL,
            "method": definition.method,
            "formula": definition.formula,
            "decimals": definition.decimals,
            "inputs": [
                {
                    "name": item.name,
                    "value": item.value,
                    "sources": [SOURCES[source].url for source in item.sources],
                }
                for item in definition.inputs
            ],
            "cross_checks": checks,
            "excluded_sources": [
                {"source": SOURCES[ex["source"]].as_json(), "reason": ex["reason"]}
                for ex in record.get("excluded", [])
            ],
            "flags": flags,
            "rulings": rulings_applied,
        },
    }
    parse_table(table, definition.table_id)  # the loader must accept what we build
    _check_spec(spec, table)
    return table, {
        "definition": definition,
        "counts": counts,
        "flags": flags,
        "rulings": rulings_applied,
    }


def _decide(
    definition: Definition,
    computed: float | None,
    seen: Sequence[tuple[str, int, float | None]],
) -> tuple[float | None, str, str]:
    listed = "; ".join(f"{source}: {_fmt(value)}" for source, _, value in seen) or "none"
    given = [(source, decimals, value) for source, decimals, value in seen if value is not None]
    blank = [source for source, _, value in seen if value is None]

    if definition.compute is not None and computed is None:
        if given:
            return None, "disputed", f"not computable, yet sources give a value ({listed})"
        return None, "not_tabulated", "outside the formula's range; sources leave it empty"
    if not given and blank:
        detail = "sources leave this cell empty"
        if computed is not None:
            detail += f" (the formula would give {computed:.4f})"
        return None, "not_tabulated", detail

    kept: float | None
    if definition.compute is not None:
        assert computed is not None
        kept = round_half_up(computed, definition.decimals)
        disagree = [
            (source, value)
            for source, decimals, value in given
            if round_half_up(computed, decimals) != value
        ]
        detail_head = f"computed {computed:.4f} (rounded {_fmt(kept)})"
    else:
        distinct = {value for _, _, value in given}
        kept = given[0][2] if len(distinct) == 1 and given else None
        disagree = [] if len(distinct) <= 1 else [(s, v) for s, _, v in given]
        detail_head = "consensus"

    if disagree or blank:
        return None, "disputed", f"{detail_head}; observations: {listed}"
    if len(given) < MIN_INDEPENDENT_SOURCES:
        return (
            None,
            "unconfirmed",
            (f"{detail_head}; only {len(given)} source(s) give this cell ({listed})"),
        )
    return kept, "kept", ""


def _grid(
    axes: tuple[tuple[str, tuple[Key, ...]], ...],
    at: dict[str, Key],
    cell: Callable[[dict[str, Key]], float | None],
) -> Any:
    if not axes:
        return cell(dict(at))
    (name, keys), rest = axes[0], axes[1:]
    return [_grid(rest, {**at, name: key}, cell) for key in keys]


VALIDATION_FIELDS = ("by", "qualification", "on")


def _check_validation(ruling: dict[str, Any]) -> None:
    """A ruling made on delegation awaits a qualified person's validation:
    ``validation = {by, qualification, on}``, filled by that person only."""
    validation = ruling.get("validation")
    if validation is None:
        return
    missing = [f for f in VALIDATION_FIELDS if not validation.get(f)]
    if missing:
        raise ValueError(f"ruling {ruling['at']}: validation lacks {missing}")


def _sentence(text: str) -> str:
    return text[:1].upper() + text[1:]


def validation_text(ruling: dict[str, Any]) -> str:
    validation = ruling.get("validation")
    if validation:
        return (
            f"validated by {validation['by']} ({validation['qualification']}) on {validation['on']}"
        )
    if "delegation" in str(ruling["decided_by"]):
        return "human validation pending"
    return "decided by the project owner"


def _covers(observation: dict[str, Any], at: dict[str, Key]) -> bool:
    return any(c["at"] == at for c in observation["cells"])


def _observed(observation: dict[str, Any], at: dict[str, Key]) -> float | None:
    for c in observation["cells"]:
        if c["at"] == at:
            value = c["value"]
            return None if value is None else float(value)
    return None


def _check_spec(spec: TableSpec, table: dict[str, Any]) -> None:
    content = parse_table(table, spec.table_id).content
    spec.require(content)


def _fmt(value: float | None) -> str:
    return "empty" if value is None else f"{value:g}"


# --------------------------------------------------------------------- output


def render_report(summaries: list[dict[str, Any]]) -> str:
    lines = [
        "# Cross-check report",
        "",
        "Generated by `python -m elec_engine.derivations.build`. Do not edit by hand.",
        "",
        "Every value is **computed and cross-checked, pending comparison with the official "
        "standard**. A cell is kept only if at least two independent free sources give it "
        "and none disagrees. Every other cell is left empty and listed below, unless "
        "an engineer's ruling (who, when, rule, reason) settles it.",
        "",
        "| Table | Kept | Ruled | Disputed | Unconfirmed | Not tabulated |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for summary in summaries:
        c = summary["counts"]
        lines.append(
            f"| `{summary['definition'].table_id}` | {c['kept']} | {c['ruled']} "
            f"| {c['disputed']} | {c['unconfirmed']} | {c['not_tabulated']} |"
        )
    for summary in summaries:
        flagged = [f for f in summary["flags"] if f["reason"] != "not_tabulated"]
        if not flagged and not summary["rulings"]:
            continue
        lines += ["", f"## `{summary['definition'].table_id}`", ""]
        for flag in flagged:
            where = ", ".join(f"{k} = {v}" for k, v in flag["at"].items())
            lines.append(f"- **{flag['reason']}** ({where}): {flag['detail']}")
        for ruling in summary["rulings"]:
            where = ", ".join(f"{k} = {v}" for k, v in ruling["at"].items())
            lines.append(
                f"- **ruled {ruling['value']:g}** ({where}) by {ruling['decided_by']} on "
                f"{ruling['decided_on']}, rule: {ruling['rule']}. {ruling['reason']} "
                f"Settled: {ruling['settled']}. **{_sentence(validation_text(ruling))}.**"
            )
    lines += render_validations(run_validations())
    lines += ["", "## Sources", ""]
    for source in SOURCES.values():
        lines.append(
            f"- `{source.id}`: {source.publisher}, *{source.title}* ({source.edition}), "
            f"{source.locator}. <{source.url}>"
        )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="elec_engine.derivations.build")
    parser.add_argument("--check", action="store_true", help="fail if outputs are stale")
    args = parser.parse_args(argv)

    stale: list[str] = []
    summaries = []
    for definition in DEFINITIONS:
        table, summary = build(definition)
        summaries.append(summary)
        path = BUNDLED_DATA_DIR / f"{definition.table_id}.json"
        stale += _write_or_check(path, json.dumps(table, ensure_ascii=False, indent=1) + "\n", args)
    stale += _write_or_check(REPORT_PATH, render_report(summaries), args)
    if stale:
        print("stale: " + ", ".join(stale), file=sys.stderr)
        return 1
    return 0


def _write_or_check(path: Path, text: str, args: argparse.Namespace) -> list[str]:
    if args.check:
        current = path.read_text(encoding="utf-8") if path.exists() else None
        return [] if current == text else [str(path)]
    path.write_text(text, encoding="utf-8")
    print(f"written {path}")
    return []


if __name__ == "__main__":
    raise SystemExit(main())
