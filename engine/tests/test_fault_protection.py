"""Schneider Electric EIG, "TN system - Earth-fault current calculation",
Figures F26 to F28 (copper, m = 1, 230/400 V; lengths rounded down by the
guide) and the worked example of chapter G (circuit C3)."""

import math

import pytest

from elec_engine.calculations.fault_protection import (
    Curve,
    protected,
    short_circuit_max_length,
    tn_max_length,
    trip_current_iec_60898,
    trip_current_iec_60947,
)
from elec_engine.core.errors import InvalidInputError

GUIDE = [  # curve, section, In, guide length (m)
    (Curve.B, 2.5, 16, 125),
    (Curve.B, 2.5, 20, 100),
    (Curve.B, 10, 32, 250),
    (Curve.B, 10, 63, 127),
    (Curve.B, 47.5, 63, 603),  # the guide computes 50 mm² with 47.5 mm²
    (Curve.B, 47.5, 125, 304),
    (Curve.C, 2.5, 16, 62),
    (Curve.C, 2.5, 20, 50),
    (Curve.C, 10, 32, 125),
    (Curve.C, 10, 63, 63),
    (Curve.C, 47.5, 63, 301),
    (Curve.C, 47.5, 125, 152),
]


@pytest.mark.parametrize(("curve", "section", "rated", "guide"), GUIDE)
def test_reproduces_the_guide_tables_b_and_c(
    curve: Curve, section: float, rated: float, guide: int
) -> None:
    length = tn_max_length(section, section, trip_current_iec_60898(curve, rated))
    assert math.floor(length.value + 1e-9) == guide or round(length.value) == guide


@pytest.mark.parametrize(
    ("section", "rated", "hager"), [(2.5, 16, 31), (2.5, 20, 25), (10, 32, 62), (10, 63, 32)]
)
def test_curve_d_matches_hager_tables(section: float, rated: float, hager: int) -> None:
    # Hager's D tables follow 20·In; Schneider's imply about 14·In (longer).
    ours = tn_max_length(section, section, trip_current_iec_60898(Curve.D, rated)).value
    assert math.floor(ours) == hager or round(ours) == hager


def test_worked_example_c3() -> None:
    # 2 × 120 mm² per phase, PE 120 mm² (m = 2), 630 A breaker, Im = 11 × 630 A:
    # the guide states Lmax ≈ 90 m (exact formula: 92.3 m).
    length = tn_max_length(120, 120, 11 * 630, parallel_phase_conductors=2)
    assert length.value == pytest.approx(92.3, abs=0.1)
    assert protected(20, length)


def test_large_sections_and_input_checks() -> None:
    base = 0.8 * 230 * 240 / (0.023 * 2 * 1000)
    assert tn_max_length(240, 240, 1000).value == pytest.approx(base / 1.25)
    assert trip_current_iec_60947(1000) == 1200
    with pytest.raises(InvalidInputError):
        tn_max_length(300, 300, 1000)
    with pytest.raises(InvalidInputError):
        tn_max_length(10, 10, 100, "silver")


def test_it_second_fault_lengths_relative_to_tn() -> None:
    from elec_engine.calculations.fault_protection import it_max_length, tn_max_length

    tn = tn_max_length(16, 16, 1000).value
    no_neutral = it_max_length(16, 16, 1000, distributed_neutral=False).value
    with_neutral = it_max_length(16, 16, 1000, distributed_neutral=True).value
    assert no_neutral == pytest.approx(tn * math.sqrt(3) / 2)  # 0.866, Hager's 0.86
    assert with_neutral == pytest.approx(tn / 2)
    # Reduced neutral (S1 = 25 mm² on 50 mm² phases, SPE 25): S1 = 25, m = Sph/SPE = 2
    reduced = it_max_length(50, 25, 1000, distributed_neutral=True, neutral_section_mm2=25).value
    assert reduced == pytest.approx(0.8 * 230 * 25 / (2 * 0.023 * 3 * 1000))
    with pytest.raises(InvalidInputError):
        it_max_length(16, 16, 1000, distributed_neutral=False, neutral_section_mm2=16)


def test_tt_earth_resistance() -> None:
    from elec_engine.calculations.fault_protection import tt_max_earth_resistance

    assert tt_max_earth_resistance(0.3).value == pytest.approx(166.67, abs=0.01)
    assert tt_max_earth_resistance(0.03).value == pytest.approx(1666.7, abs=0.1)
    assert tt_max_earth_resistance(0.3, special_location=True).value == pytest.approx(
        83.33, abs=0.01
    )


def test_short_circuit_max_length_uses_the_safer_resistivity() -> None:
    # C16 on 2.5 mm² copper, neutral distributed: 0.8·230·2.5 / (1.5·0.018·2·160)
    traced = short_circuit_max_length(2.5, 160)
    assert traced.value == pytest.approx(0.8 * 230 * 2.5 / (0.027 * 2 * 160))
    # shorter than the Schneider convention (ρ = 0.023) for the same circuit
    assert traced.value < 0.8 * 230 * 2.5 / (0.023 * 2 * 160)


def test_short_circuit_max_length_reduced_neutral_and_large_sections() -> None:
    full = short_circuit_max_length(150, 2_000)
    reduced = short_circuit_max_length(150, 2_000, neutral_section_mm2=70)
    assert reduced.value < full.value
    assert dict(full.inputs)["k_R"] == "1.15"
    with pytest.raises(InvalidInputError):
        short_circuit_max_length(300, 2_000)
    with pytest.raises(InvalidInputError):
        short_circuit_max_length(16, 160, neutral_section_mm2=25)
