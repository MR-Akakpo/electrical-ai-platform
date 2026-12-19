import pytest

from elec_engine.core.errors import InvalidInputError
from elec_engine.standards.iec.protective_conductor import (
    adiabatic_pe_section,
    simplified_pe_section,
)


@pytest.mark.parametrize(
    ("phase", "pe"),
    [
        (2.5, 2.5),
        (16, 16),
        (25, 16),
        (35, 16),
        (50, 25),
        (95, 50),
        (120, 70),
        (185, 95),
        (240, 120),
    ],
)
def test_simplified_rule(phase: float, pe: float) -> None:
    assert simplified_pe_section(phase).value == pe  # 95/2 = 47.5 → 50, 185/2 → 95


def test_adiabatic_core() -> None:
    # Cu PVC k = 115; I²t = 1e6 A²s → 8.7 mm² → 10 mm²
    assert adiabatic_pe_section(1e6, "copper", "PVC").value == 10
    # Cu XLPE k = 143; 2e7 A²s → 31.3 mm² → 35 mm²
    assert adiabatic_pe_section(2e7, "copper", "XLPE").value == 35
    with pytest.raises(InvalidInputError):
        adiabatic_pe_section(0, "copper", "PVC")
