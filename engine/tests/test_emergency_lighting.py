import math

import pytest

from elec_engine.calculations.emergency_lighting import (
    FC_TO_LUX,
    Luminaire,
    en1838_escape_route,
    en1838_high_risk,
    en1838_open_area,
    fr_erp_ambiance,
    fr_erp_evacuation_count,
    nfpa101_egress,
    point_illuminance,
)
from elec_engine.core.errors import InvalidInputError

ISOTROPIC = ((0.0, 100.0), (90.0, 100.0))


def test_inverse_square_and_cosine() -> None:
    lum = Luminaire(0, 0, 2.5, ISOTROPIC)
    assert point_illuminance([lum], 0, 0).value == pytest.approx(100 / 2.5**2)
    # 45°: E = I cos³θ / h²
    assert point_illuminance([lum], 2.5, 0).value == pytest.approx(
        100 * math.cos(math.pi / 4) ** 3 / 2.5**2
    )


def test_corridor_spacing_design() -> None:
    # Two 100 cd luminaires at 2.5 m, 10 m apart: mid-point gets 2 × 100 × cos³θ / h².
    lums = [Luminaire(0, 0, 2.5, ISOTROPIC), Luminaire(10, 0, 2.5, ISOTROPIC)]
    values = [point_illuminance(lums, x / 2, 0).value for x in range(21)]
    check = en1838_escape_route(values)
    assert check.minimum_lx == pytest.approx(2 * 100 * (2.5 / math.hypot(2.5, 5)) ** 3 / 2.5**2)
    assert check.compliant


def test_intensity_table_limits() -> None:
    narrow = Luminaire(0, 0, 2.5, ((0.0, 100.0), (30.0, 50.0)))
    with pytest.raises(InvalidInputError):
        point_illuminance([narrow], 5, 0)


def test_en1838_checks() -> None:
    assert not en1838_escape_route([0.9, 5]).compliant
    assert not en1838_escape_route([1, 50]).compliant  # ratio 50 > 40
    assert not en1838_escape_route([1, 2], central_band_lx=[0.4]).compliant
    assert en1838_open_area([0.5, 10]).compliant
    assert not en1838_open_area([0.4, 10]).compliant
    assert not en1838_high_risk([40, 60], 500).compliant  # 50 lx needed
    assert en1838_high_risk([16, 20], 100).compliant  # 15 lx floor


def test_nfpa101() -> None:
    assert pytest.approx(10.764, abs=1e-3) == FC_TO_LUX
    assert nfpa101_egress([11, 12, 10.8, 2]).compliant is False  # average 8.95 lx < 10.76
    assert nfpa101_egress([16, 14, 12, 1.2]).compliant
    assert nfpa101_egress([7, 6.6, 0.7], end_of_duration=True).compliant is False  # avg 4.77


def test_fr_erp() -> None:
    room = fr_erp_ambiance(200, 360, 3, 3, 10)
    assert room.required_flux_lm.value == 1000
    assert room.compliant
    assert not fr_erp_ambiance(200, 360, 2, 3, 10).compliant  # 720 lm
    assert not fr_erp_ambiance(50, 400, 1, 3, 0).compliant  # one luminaire
    assert not fr_erp_ambiance(200, 500, 3, 2.5, 12).compliant  # 12 > 10 m
    assert fr_erp_evacuation_count(40) == 4
    assert fr_erp_evacuation_count(30, extra_points=2) == 5
