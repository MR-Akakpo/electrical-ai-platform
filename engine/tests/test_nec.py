import pytest

from elec_engine.core.errors import (
    DisputedNormativeDataError,
    InvalidInputError,
    MissingNormativeDataError,
)
from elec_engine.data.tables import load_table
from elec_engine.standards.nec.conductor_sizing import (
    adjustment_factor,
    ambient_factor,
    required_ampacity,
    size_conductor,
)


def test_table_ruled_cells_and_monotony() -> None:
    table = load_table("nec.ampacity_raceway")
    assert table.lookup(conductor_material="copper", temperature_rating=90, size="4/0") == 260
    assert table.lookup(conductor_material="copper", temperature_rating=75, size="2000") == 665
    assert table.flag(conductor_material="aluminum", temperature_rating=60, size="14")
    for material in ("copper", "aluminum"):
        for size in ("12", "1/0", "500"):
            row = [
                table.lookup(conductor_material=material, temperature_rating=t, size=size)
                for t in (60, 75, 90)
            ]
            assert row == sorted(row)


def test_continuous_load_125_percent() -> None:
    assert required_ampacity(10, 16).value == pytest.approx(30)
    assert required_ampacity(10, 16, listed_100_percent=True).value == pytest.approx(26)


def test_small_circuit_uses_60c_column() -> None:
    # 40 A continuous, THHN copper: 50 A required, 60 °C terminations by default:
    # 8 AWG gives 40 A at 60 °C, 6 AWG gives 55 A.
    result = size_conductor("copper", 90, continuous_a=40, ocpd_a=50)
    assert result.column_c == 60
    assert result.size == "6"


def test_known_terminations_allow_75c() -> None:
    result = size_conductor("copper", 90, continuous_a=40, ocpd_a=50, termination_rating_c=75)
    assert result.size == "8"  # 50 A at 75 °C


def test_large_circuit_uses_75c_column() -> None:
    result = size_conductor("copper", 90, noncontinuous_a=380, ocpd_a=400)
    assert result.column_c == 75
    assert result.size == "600"  # 500 kcmil: 380 A < 400 A device; 600 kcmil: 420 A


def test_small_conductor_cap() -> None:
    # 12 AWG copper at 60 °C carries 20 A but 240.4(D) caps it at 20 A: a 25 A
    # device needs 10 AWG.
    assert size_conductor("copper", 60, noncontinuous_a=18, ocpd_a=25).size == "10"
    assert size_conductor("copper", 60, noncontinuous_a=12, ocpd_a=15).size == "14"


def test_aluminum_starts_at_12() -> None:
    assert size_conductor("aluminum", 75, noncontinuous_a=10, ocpd_a=15).size == "12"


def test_refusals() -> None:
    with pytest.raises(DisputedNormativeDataError):
        size_conductor("copper", 90, noncontinuous_a=20, ambient_c=63)
    with pytest.raises(InvalidInputError):
        size_conductor("copper", 60, noncontinuous_a=20, ambient_c=58)  # not tabulated
    with pytest.raises(MissingNormativeDataError):
        size_conductor("copper", 90, noncontinuous_a=20, ambient_c=90)
    with pytest.raises(InvalidInputError):
        size_conductor("copper", 105, noncontinuous_a=20)
    with pytest.raises(InvalidInputError):
        size_conductor("copper", 90, noncontinuous_a=5000)


def test_factors() -> None:
    assert ambient_factor(90, 40) == 0.91
    assert ambient_factor(90, 40.5) == 0.87  # between ranges: the warmer one
    assert ambient_factor(75, 5) == 1.20
    assert adjustment_factor(3) == 1.0
    assert adjustment_factor(6) == 0.80
    assert adjustment_factor(12) == 0.50
    assert adjustment_factor(50) == 0.35


def test_derating_from_90c_column() -> None:
    # Classic case: 9 current-carrying THHN copper conductors at 40 °C, 30 A
    # noncontinuous, 75 °C terminations. 10 AWG: 40 A x 0.91 x 0.70 = 25.5 A < 30 A;
    # 8 AWG: 55 x 0.91 x 0.70 = 35.0 A, and 50 A at 75 °C.
    result = size_conductor(
        "copper",
        90,
        noncontinuous_a=30,
        ocpd_a=30,
        termination_rating_c=75,
        ambient_c=40,
        current_carrying_conductors=9,
    )
    assert result.size == "8"
    assert result.corrected_ampacity.value == pytest.approx(55 * 0.91 * 0.70)
