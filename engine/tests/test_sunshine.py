import pytest

from elec_engine.calculations.sunshine import (
    MEAN_DAY,
    beam_ratio,
    find_cities,
    on_tilted_plane,
    recommended_tilt,
    sunshine,
)
from elec_engine.core.errors import InvalidInputError


# Whole-month integration of the beam with the solar positions of pvlib 0.13
# (every 5 min of 2023), tilt as recommended: an independent route to Rb.
@pytest.mark.parametrize(
    ("latitude", "month", "expected"),
    [(-34, 1, 0.833), (-34, 3, 1.166), (40, 3, 1.355), (40, 10, 1.605), (49, 10, 2.034)],
)
def test_beam_ratio_matches_an_hourly_integration(
    latitude: float, month: int, expected: float
) -> None:
    ratio = beam_ratio(latitude, recommended_tilt(latitude), MEAN_DAY[month - 1])
    assert ratio == pytest.approx(expected, rel=0.04)


def test_flat_panel_receives_the_horizontal_irradiation() -> None:
    assert on_tilted_plane(5.0, 2.0, 14.7, 0, 17) == pytest.approx(5.0)
    with pytest.raises(InvalidInputError):
        on_tilted_plane(2.0, 5.0, 14.7, 0, 17)


def test_dakar() -> None:
    dakar = sunshine(find_cities("dakar")[0])
    assert dakar.city.country == "SN"
    assert dakar.tilt_deg == 15
    assert len(dakar.monthly) == 12
    assert dakar.peak_sun_hours == min(dakar.monthly) == dakar.monthly[dakar.worst_month - 1]
    assert 5.0 < dakar.peak_sun_hours < 5.6


def test_worst_month_follows_the_climate() -> None:
    assert sunshine(find_cities("paris")[0]).worst_month == 12
    assert sunshine(find_cities("sydney")[0]).worst_month == 6
    assert sunshine(find_cities("douala")[0]).worst_month == 8  # rainy season
    assert sunshine(find_cities("tromso")[0]).peak_sun_hours == 0  # polar night


def test_search_ignores_accents_and_accepts_three_languages() -> None:
    assert {c.names[0] for c in find_cities("sevilla")} >= {"Séville"}
    assert find_cities("SEVILLE")[0] == find_cities("séville")[0]
    assert {c.country for c in find_cities("saint louis")} >= {"SN", "US"}
    assert find_cities("d") == ()
    assert find_cities("zzzz") == ()
    assert len(find_cities("san", limit=5)) == 5
