"""Errors raised by the engine.

The engine is fail-closed: when data or inputs needed for a result are missing
or unverified, it raises instead of guessing a value.
"""


class ElecEngineError(Exception):
    """Base class for every engine error."""


class InvalidInputError(ElecEngineError):
    """An input value is missing, out of range or inconsistent."""


class MissingNormativeDataError(ElecEngineError):
    """A normative table needed for the calculation has not been loaded."""


class UnverifiedDataError(ElecEngineError):
    """A normative table was found but does not meet the traceability rules."""


class DisputedNormativeDataError(MissingNormativeDataError):
    """Sources disagree on a value, or too few confirm it: no value is given."""
