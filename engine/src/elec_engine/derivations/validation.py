"""Validation of physical models against manufacturers' published ratings,
each at the manufacturer's own stated conditions and with its own geometry."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from elec_engine.derivations.iec60287 import (
    BuriedConditions,
    SingleCoreCable,
    trefoil_buried_rating,
)
from elec_engine.derivations.sources import SOURCES

VALIDATION_FILES = sorted(Path(__file__).with_name("crosschecks").glob("validation_*.json"))


@dataclass(frozen=True, slots=True)
class Point:
    cross_section_mm2: float
    computed_a: float
    published_a: float
    excluded_reason: str | None = None

    @property
    def deviation_percent(self) -> float:
        return 100 * (self.computed_a - self.published_a) / self.published_a


@dataclass(frozen=True, slots=True)
class Validation:
    name: str
    source_id: str
    product: str
    conditions: dict[str, Any]
    assumptions: tuple[str, ...]
    tolerance_percent: float
    points: tuple[Point, ...]

    @property
    def passed(self) -> bool:
        return all(
            abs(p.deviation_percent) <= self.tolerance_percent
            for p in self.points
            if p.excluded_reason is None
        )


def run(path: Path) -> Validation:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data["source"] not in SOURCES:
        raise ValueError(f"unknown source {data['source']!r}")
    if data["model"] != "trefoil_buried_rating":
        raise ValueError(f"unknown model {data['model']!r}")
    conditions = BuriedConditions(**data["conditions"])
    points = []
    for row in data["cables"]:
        published = float(row.pop("published_rating_a"))
        excluded = row.pop("excluded_reason", None)
        cable = SingleCoreCable(**row)
        rating = trefoil_buried_rating(cable, conditions)
        points.append(Point(cable.cross_section_mm2, rating.current_a, published, excluded))
    return Validation(
        name=path.stem,
        source_id=data["source"],
        product=data["product"],
        conditions=data["conditions"],
        assumptions=tuple(data["assumptions"]),
        tolerance_percent=float(data["tolerance_percent"]),
        points=tuple(points),
    )


def run_all() -> list[Validation]:
    return [run(path) for path in VALIDATION_FILES]


def render(validations: list[Validation]) -> list[str]:
    lines = ["", "## Model validations (IEC 60287)", ""]
    for v in validations:
        source = SOURCES[v.source_id]
        kept = [p for p in v.points if p.excluded_reason is None]
        worst = max(kept, key=lambda p: abs(p.deviation_percent))
        reasons = sorted({p.excluded_reason for p in v.points if p.excluded_reason})
        lines += [
            f"### `{v.name}`: {'PASS' if v.passed else 'FAIL'}",
            "",
            f"{v.product}, {source.publisher}, *{source.title}*. Conditions: "
            + ", ".join(f"{k} = {val}" for k, val in v.conditions.items())
            + f". Tolerance ±{v.tolerance_percent:g} %. Largest deviation "
            f"{worst.deviation_percent:+.1f} % at {worst.cross_section_mm2:g} mm².",
            "",
            "Assumptions: " + " ".join(v.assumptions),
            "",
            *[f"Excluded from the check (shown in italics): {reason}" for reason in reasons],
            *([""] if reasons else []),
            "| mm² | Computed (A) | Published (A) | Deviation |",
            "| --- | --- | --- | --- |",
        ]
        for p in v.points:
            cells = [
                f"{p.cross_section_mm2:g}",
                f"{p.computed_a:.1f}",
                f"{p.published_a:g}",
                f"{p.deviation_percent:+.1f} %",
            ]
            if p.excluded_reason:
                cells = [f"*{c}*" for c in cells]
            lines.append("| " + " | ".join(cells) + " |")
    return lines
