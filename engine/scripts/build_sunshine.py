"""Rebuild data/sunshine/cities.json from its open sources.

* NASA POWER v10, SYN1deg climatology 2001-2020 (CC BY 4.0), public bucket:
  mean global and diffuse irradiance on a horizontal plane, cells of 1°;
* GeoNames, towns above 15 000 inhabitants (CC BY 4.0), as packaged by geonamescache;
* Natural Earth, 1:10m populated places (public domain): French, English and
  Spanish names, and the smaller towns of thinly populated regions.

Needs two packages that the engine itself does not:
    pip install numcodecs geonamescache && python engine/scripts/build_sunshine.py
"""

import json
import math
import urllib.request
from pathlib import Path

import geonamescache
import numpy as np
from numcodecs import Blosc

POWER = (
    "https://nasa-power.s3.us-west-2.amazonaws.com/syn1deg/spatial/"
    "power_syn1deg_climatology_spatial_lst.zarr"
)
PLACES = (
    "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"
    "ne_10m_populated_places.geojson"
)
OUTPUT = Path(__file__).parents[1] / "src/elec_engine/data/sunshine/cities.json"
# Natural Earth gives these no ISO code.
COUNTRY = {"Somaliland": "SO", "Kosovo": "XK", "Northern Cyprus": "CY"}


def fetch(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=120) as answer:
        content: bytes = answer.read()
    return content


def month(variable: str, index: int) -> np.ndarray:
    """One month in hundredths of kWh/m² a day, [latitude, longitude] from -90, -180."""
    meta = json.loads(fetch(f"{POWER}/{variable}/.zarray"))
    scale = meta["filters"][0]
    if meta["chunks"] != [1, 180, 360] or json.loads(fetch(f"{POWER}/{variable}/.zattrs"))[
        "units"
    ] not in ("W m-2",):
        raise SystemExit(f"{variable}: unexpected layout")
    raw = np.frombuffer(Blosc().decode(fetch(f"{POWER}/{variable}/{index}.0.0")), scale["astype"])
    watts = raw.reshape(180, 360) / scale["scale"] + scale["offset"]
    return np.rint(watts * 24 / 1000 * 100).astype(int)


def main() -> None:
    total = [month("ALLSKY_SFC_SW_DWN", m) for m in range(12)]
    diffuse = [month("ALLSKY_SFC_SW_DIFF", m) for m in range(12)]
    towns: dict[str, tuple[list[str], str, float, float, int]] = {}
    known = geonamescache.GeonamesCache(min_city_population=15000).get_cities()
    for key, g in known.items():
        towns[key] = ([g["name"]], g["countrycode"], g["latitude"], g["longitude"], g["population"])
    # Names already placed, by cell of 1°: Natural Earth identifiers can be out of date.
    placed = {(math.floor(t[2]), math.floor(t[3]), t[0][0]) for t in towns.values()}
    for feature in json.loads(fetch(PLACES))["features"]:
        p = feature["properties"]
        names = [p["NAME_FR"], p["NAME_EN"], p["NAME_ES"]]
        key = str(int(p["GEONAMESID"] or -1))
        lat, lon = p["LATITUDE"], p["LONGITUDE"]
        if key in towns:
            local = towns[key][0][0]
            towns[key] = ([*names, *([] if local in names else [local])], *towns[key][1:])
        elif not any(
            (math.floor(lat) + i, math.floor(lon) + j, n) in placed
            for i in (-1, 0, 1)
            for j in (-1, 0, 1)
            for n in {*names, p["NAME"]}
        ):
            country = COUNTRY.get(p["ADM0NAME"]) or p["ISO_A2"]
            towns[f"ne{p['NE_ID']}"] = (names, country, lat, lon, p["POP_MAX"])

    cells: dict[str, list[list[int]]] = {}
    cities = []
    for names, country, lat, lon, population in towns.values():
        row, column = min(math.floor(lat) + 90, 179), min(math.floor(lon) + 180, 359)
        key = f"{row},{column}"
        cells[key] = [[int(g[row, column]) for g in grid] for grid in (total, diffuse)]
        # One name when the three languages agree.
        short = names[:1] if len(set(names)) == 1 else names
        cities.append([short, country, round(lat, 2), round(lon, 2), key, population])
    cities.sort(key=lambda c: -c[-1])  # the largest first, then no population kept
    rows = ",\n".join(json.dumps(c[:-1], ensure_ascii=False, separators=(",", ":")) for c in cities)
    grid = ",\n".join(f'"{k}":{json.dumps(v, separators=(",", ":"))}' for k, v in cells.items())
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(f'{{"cells":{{\n{grid}\n}},\n"cities":[\n{rows}\n]}}\n', encoding="utf-8")


if __name__ == "__main__":
    main()
