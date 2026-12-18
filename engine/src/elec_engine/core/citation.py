"""Traceability: every value the engine returns says where it comes from."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Generic, TypeVar

T = TypeVar("T")


@dataclass(frozen=True, slots=True)
class Source:
    """A precise reference to the origin of a value or a formula.

    ``document`` is the standard or publication (e.g. "IEC 60364-5-52"),
    ``edition`` its edition or year, ``locator`` the clause, table or equation.
    """

    document: str
    edition: str
    locator: str
    note: str = ""

    def __post_init__(self) -> None:
        for name in ("document", "edition", "locator"):
            if not getattr(self, name).strip():
                raise ValueError(f"Source.{name} must not be empty")

    def label(self) -> str:
        text = f"{self.document}:{self.edition}, {self.locator}"
        return f"{text} ({self.note})" if self.note else text


@dataclass(frozen=True, slots=True)
class Traced(Generic[T]):
    """A value with its unit, the formula that produced it and its sources."""

    value: T
    unit: str
    formula: str
    sources: tuple[Source, ...] = field(default_factory=tuple)
    inputs: tuple[tuple[str, str], ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if not self.formula.strip():
            raise ValueError("Traced.formula must not be empty")
