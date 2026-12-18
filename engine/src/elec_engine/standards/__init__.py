"""Standard modules: an IEC core and national modules plugged on top of it."""

from elec_engine.standards.base import DataStatus, StandardModule
from elec_engine.standards.coverage import Coverage, coverage
from elec_engine.standards.registry import (
    available_standards,
    find_table_spec,
    get_standard,
    register,
)

__all__ = [
    "Coverage",
    "DataStatus",
    "StandardModule",
    "available_standards",
    "coverage",
    "find_table_spec",
    "get_standard",
    "register",
]
