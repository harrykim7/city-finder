"""Distance to the nearest beach on the sea or a very large lake. Beaches: OpenStreetMap through Overture (ODbL).
Coastline and lakes: Natural Earth 1:10m (public domain), used only to tell sea beaches from small lake and river ones."""
import json

import numpy as np
import shapely
from shapely.geometry import shape

from common import cities, fetch, row, write_tidy
from sources.overture_extra import OUT

NE = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"
FAR = 200  # km searched
LONG = 300  # metres: leaves out scraps of sand in harbours and parks
ON_SHORE = 0.03  # degrees, about 3 km: Natural Earth's line is a simplified one
BIG_LAKE = 2.0  # square degrees, roughly 15,000 km² or more: the Great Lakes, Caspian, Victoria, Baikal


def shores():
    lines = [shape(f["geometry"]) for f in json.loads(fetch("natural_earth", "coastline.geojson", NE + "ne_10m_coastline.geojson"))["features"]]
    lakes = [(f["properties"].get("name"), shape(f["geometry"]))
             for f in json.loads(fetch("natural_earth", "lakes.geojson", NE + "ne_10m_lakes.geojson"))["features"]]
    big = [(n, g) for n, g in lakes if g.area >= BIG_LAKE]
    print("large lakes:", ", ".join(str(n) for n, _ in big))
    return lines + [g.boundary for _, g in big]


def main():
    tree, rows = shapely.STRtree(shores()), []
    for c in cities():
        found = [b for b in json.loads((OUT / "beaches" / f"{c['id']}.json").read_text()) if b[0] >= LONG]
        size, lon, lat = np.array(found, float).reshape(-1, 3).T
        km = np.hypot((lon - c["lon"]) * np.cos(np.radians((lat + c["lat"]) / 2)), lat - c["lat"]) * 111.2
        close = np.flatnonzero(km <= FAR)
        close = close[np.argsort(km[close])]
        best = None
        for i in range(0, len(close), 500):  # nearest first, so stop at the first hit
            part = close[i:i + 500]
            hit = np.unique(tree.query(shapely.points(lon[part], lat[part]), predicate="dwithin", distance=ON_SHORE)[0])
            if hit.size:
                best = part[hit.min()]
                break
        rows.append(row(c["id"], "beaches", FAR if best is None else round(float(km[best]), 1), 2026, "city", "overture_beaches",
                        "none found" if best is None else f"{size[best]:.0f} m long, at {lat[best]:.3f}, {lon[best]:.3f}"))
    write_tidy("beaches", rows)


if __name__ == "__main__":
    main()
