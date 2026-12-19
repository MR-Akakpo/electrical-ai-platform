import pytest

from elec_engine.calculations.arc_flash import lee_flash_boundary, lee_incident_energy
from elec_engine.core.errors import InvalidInputError


def test_lee_open_air() -> None:
    # 480 V, 25 kA, 0.1 s, 457 mm: 5.12e5 · 0.48 · 25 · 0.1 / 457² = 2.94 cal/cm²
    energy = lee_incident_energy(480, 25, 0.1, 457, enclosed=False)
    assert energy.value == pytest.approx(614_400 / 457**2)
    assert energy.value == pytest.approx(2.94, abs=0.01)
    boundary = lee_flash_boundary(480, 25, 0.1, energy.value, enclosed=False)
    assert boundary.value == pytest.approx(457)


def test_enclosed_and_high_voltage_are_refused() -> None:
    with pytest.raises(InvalidInputError, match="IEEE 1584"):
        lee_incident_energy(400, 25, 0.1, 455, enclosed=True)
    with pytest.raises(InvalidInputError, match="15 kV"):
        lee_incident_energy(20_000, 10, 0.1, 900, enclosed=False)
