"""Calculations. Each one returns Traced values: value, unit, formula, sources."""

from elec_engine.calculations.design_current import SystemType, design_current

__all__ = ["SystemType", "design_current"]
