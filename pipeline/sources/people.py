"""City size (UN World Urbanization Prospects 2025), people near the centre (WorldPop R2025A, 1 km grid, CC BY 4.0) and the
share of the country's residents born abroad (UN via World Bank, CC BY 4.0)."""
import numpy as np
import rasterio
from rasterio.windows import from_bounds

from common import RAW, cities, fetch, row, write_tidy
from select_cities import load_wup
from sources.countrylevel import MIN_YEAR, wb

SOURCE = ("https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2025/0_Mosaicked/v1/1km_ua/constrained/"
        "global_pop_2025_CN_1km_R2025A_UA_v1.tif")
GRID = RAW / "worldpop" / "grid.tif"  # download SOURCE here first; the server does not allow reading parts of it
KM, SAME_PLACE = 5, 22  # radius counted; how far the UN's population-weighted centre may lie from ours


def near(c):
    """People living within KM of the centre. Cells cut by the circle count by where their middle lies."""
    d = KM / 111.2 + 0.02
    w = d / np.cos(np.radians(c["lat"]))
    with rasterio.open(GRID) as g:
        win = from_bounds(c["lon"] - w, c["lat"] - d, c["lon"] + w, c["lat"] + d, g.transform).round_offsets().round_lengths()
        a = g.read(1, window=win, masked=True).filled(0)
        t = g.window_transform(win)
    x = t.c + t.a * (np.arange(a.shape[1]) + 0.5)
    y = t.f + t.e * (np.arange(a.shape[0]) + 0.5)
    lon, lat = np.meshgrid(x, y)
    km = np.hypot((lon - c["lon"]) * np.cos(np.radians(c["lat"])), lat - c["lat"]) * 111.2
    return float(np.maximum(a, 0)[km <= KM].sum())


NOT_LISTED = {"kyoto-jp"}  # the UN joins it to Osaka; the nearest entry, Otsu, is another city


def urban_centre(c, wup):
    """The biggest UN urban centre in the same country whose middle is close to ours."""
    def km(r):
        return np.hypot((r["lon"] - c["lon"]) * np.cos(np.radians(c["lat"])), r["lat"] - c["lat"]) * 111.2
    if c["id"] in NOT_LISTED:
        return None
    close = [r for r in wup if r["iso3"] == c["iso3"] and km(r) <= SAME_PLACE]
    return max(close, key=lambda r: r["pop"], default=None)


def main():
    cs, wup, born = cities(), load_wup(), wb("SM.POP.TOTL.ZS")
    rows = []
    for c in cs:
        u = urban_centre(c, wup)
        rows.append(row(c["id"], "size", u and u["pop"] * 1000, u and 2025, "city", "un_wup", u["name"] if u else "no UN urban centre nearby"))
        rows.append(row(c["id"], "people_near", round(near(c)), 2025, "city", "worldpop"))
        v, y = born.get(c["iso3"], (None, None))
        old = v is not None and int(y) < MIN_YEAR
        rows.append(row(c["id"], "diversity", None if old else v, None if old else y, "country", "wb_migrants", "too old" if old else ""))
    write_tidy("people", rows)


if __name__ == "__main__":
    main()
