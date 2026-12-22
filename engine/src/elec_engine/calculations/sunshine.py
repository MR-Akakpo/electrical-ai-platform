"""Peak sun hours of a town, in the plane of the panels, month by month.

Monthly means on a horizontal plane come from NASA POWER (global and diffuse,
2001-2020, cells of 1°). They are brought to the tilted plane with the isotropic
model of Liu and Jordan and the monthly beam ratio Rb of Klein:

    HT = (H − Hd) · Rb + Hd · (1 + cos β) / 2 + ρ · H · (1 − cos β) / 2

The panels face the equator, tilted by the latitude, at least 10° so that the
rain cleans them (SEIAPI guide). These are means over twenty years: a given year
can be worse, which the days of autonomy and the array margin are there for.
"""

from __future__ import annotations

import json
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from importlib.resources import files
from math import acos, cos, pi, radians, sin, tan

from elec_engine.core.citation import Source
from elec_engine.core.errors import InvalidInputError

POWER = Source(
    "NASA Prediction Of Worldwide Energy Resources (POWER)",
    "v10, SYN1deg climatology 2001-2020",
    "ALLSKY_SFC_SW_DWN, ALLSKY_SFC_SW_DIFF",
    "Mean over a cell of 1° (about 110 km). Licence CC BY 4.0.",
)
KLEIN = Source(
    "Klein, Calculation of monthly average insolation on tilted surfaces",
    "Solar Energy 19 (1977) 325-329",
    "monthly beam ratio, isotropic sky",
)
GEONAMES = Source(
    "GeoNames, cities15000",
    "2025",
    "latitude and longitude of the town",
    "www.geonames.org, licence CC BY 4.0; names completed with Natural Earth.",
)

# Day whose declination is the mean of the month (Klein).
MEAN_DAY = (17, 47, 75, 105, 135, 162, 198, 228, 258, 288, 318, 344)
GROUND_REFLECTION = 0.2
MINIMUM_TILT_DEG = 10
MAXIMUM_TILT_DEG = 60
MINIMUM_QUERY = 2


@dataclass(frozen=True, slots=True)
class City:
    names: tuple[str, ...]  # one for all, or French, English, Spanish and maybe the local one
    country: str  # ISO 3166-1 alpha-2
    latitude: float
    longitude: float
    cell: str


@dataclass(frozen=True, slots=True)
class Sunshine:
    city: City
    tilt_deg: int
    monthly: tuple[float, ...]  # kWh/m² a day in the plane of the panels, January first
    worst_month: int  # 1 to 12
    peak_sun_hours: float
    sources: tuple[Source, ...] = (POWER, KLEIN, GEONAMES)


LETTERS = str.maketrans({"ø": "o", "ł": "l", "đ": "d", "ð": "d", "ı": "i", "æ": "ae", "œ": "oe"})


def _plain(text: str) -> str:
    """Lower case, without accents, hyphens or apostrophes."""
    bare = "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c))
    return " ".join(
        "".join(c if c.isalnum() else " " for c in bare.casefold().translate(LETTERS)).split()
    )


@lru_cache(maxsize=1)
def _data() -> tuple[tuple[tuple[tuple[str, ...], City], ...], dict[str, list[list[int]]]]:
    raw = json.loads(
        files("elec_engine.data").joinpath("sunshine/cities.json").read_text(encoding="utf-8")
    )
    cities = tuple(
        (tuple(_plain(n) for n in names), City(tuple(names), country, lat, lon, cell))
        for names, country, lat, lon, cell in raw["cities"]
    )
    return cities, raw["cells"]


def beam_ratio(latitude_deg: float, tilt_deg: float, day: int) -> float:
    """Rb: daily beam energy on a plane facing the equator over that on the
    horizontal plane. 0 when the sun does not rise."""
    phi = radians(abs(latitude_deg))
    beta = radians(tilt_deg)
    declination = radians(23.45) * sin(2 * pi * (284 + day) / 365)
    if latitude_deg < 0:
        declination = -declination

    def sunset(slope: float) -> float:
        return acos(max(-1.0, min(1.0, -tan(slope) * tan(declination))))

    ws = sunset(phi)
    wst = min(ws, sunset(phi - beta))
    flat = cos(phi) * cos(declination) * sin(ws) + ws * sin(phi) * sin(declination)
    tilted = cos(phi - beta) * cos(declination) * sin(wst) + wst * sin(phi - beta) * sin(
        declination
    )
    return max(0.0, tilted / flat) if flat > 1e-6 else 0.0


def on_tilted_plane(
    total: float, diffuse: float, latitude_deg: float, tilt_deg: float, day: int
) -> float:
    """Daily irradiation in the plane of the panels, in the unit of the inputs."""
    if not 0 <= diffuse <= total:
        raise InvalidInputError("The diffuse irradiation is between 0 and the total")
    beta = radians(tilt_deg)
    return (
        (total - diffuse) * beam_ratio(latitude_deg, tilt_deg, day)
        + diffuse * (1 + cos(beta)) / 2
        + total * GROUND_REFLECTION * (1 - cos(beta)) / 2
    )


def recommended_tilt(latitude_deg: float) -> int:
    """The latitude to the nearest 5°, within what is built."""
    return int(max(MINIMUM_TILT_DEG, min(MAXIMUM_TILT_DEG, 5 * round(abs(latitude_deg) / 5))))


def sunshine(city: City) -> Sunshine:
    total, diffuse = _data()[1][city.cell]
    tilt = recommended_tilt(city.latitude)
    monthly = tuple(
        on_tilted_plane(h / 100, min(d, h) / 100, city.latitude, tilt, day)
        for h, d, day in zip(total, diffuse, MEAN_DAY, strict=True)
    )
    worst = min(range(12), key=lambda m: monthly[m])
    return Sunshine(city, tilt, monthly, worst + 1, monthly[worst])


def find_cities(query: str, limit: int = 8) -> tuple[City, ...]:
    """Towns whose name starts with the text, then those that contain it as the
    start of a word; the largest first."""
    text = _plain(query)
    if len(text) < MINIMUM_QUERY:
        return ()
    exact, starts, inside = [], [], []
    for names, city in _data()[0]:
        if text in names:
            exact.append(city)
        elif any(n.startswith(text) for n in names):
            starts.append(city)
        elif any(f" {text}" in n for n in names):
            inside.append(city)
    return tuple((exact + starts + inside)[:limit])
