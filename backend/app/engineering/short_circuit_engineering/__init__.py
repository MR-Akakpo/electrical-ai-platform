"""Canonical Short-Circuit Engineering orchestration package."""

from .engine import (
    CONTRACT_VERSION,
    ENGINE_VERSION,
    run_short_circuit_engineering,
)

__all__ = [
    "CONTRACT_VERSION",
    "ENGINE_VERSION",
    "run_short_circuit_engineering",
]
