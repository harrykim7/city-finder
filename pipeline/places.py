"""Work out ids by location instead of by hand: income region (point in polygon) and ITDP urban centre
(nearest Atlas point). Every result is written to matches.csv so it can be reviewed."""
import csv
import math

import geopandas as gpd
from shapely.geometry import Point

from common import RAW, ROOT, cities

# Centres that fall just inside a neighbouring region, corrected by hand. "" means use the national figure.
REGION = {"cairo-eg": "560101", "new-york-us": "2020133", "damascus-sy": "1840101",
          "brazzaville-cg": ""}  # the table has only the rural region around Brazzaville
OUT = ROOT / "pipeline" / "matches.csv"


def km(lat1, lon1, lat2, lon2):
    return math.hypot(lat1 - lat2, (lon1 - lon2) * math.cos(math.radians(lat1))) * 111.2


def main():
    adm = gpd.read_file(RAW / "aalto" / "adm1.gpkg")
    atlas = gpd.read_file(RAW / "itdp" / "locations.gpkg")
    pts = list(zip(atlas["hdc"], atlas["name"], atlas.geometry.y, atlas.geometry.x))
    rows = []
    for c in cities():
        own = adm[adm["iso3"] == c["iso3"]]
        reg = {}
        if len(own):
            d = own.geometry.distance(Point(c["lon"], c["lat"]))
            r = own.loc[d.idxmin()]
            reg = dict(adm_id=str(int(r["admID"])), adm_km=round(d.min() * 111, 1))
        if c["id"] in REGION:
            reg = dict(adm_id=REGION[c["id"]], adm_km="")
        near = sorted((km(c["lat"], c["lon"], la, lo), h, n) for h, n, la, lo in pts)[:2]
        rows.append(dict(city_id=c["id"], adm_id=reg.get("adm_id", ""), adm_km=reg.get("adm_km", ""),
                         hdc=near[0][1], hdc_name=near[0][2], hdc_km=round(near[0][0], 1),
                         hdc_next=near[1][2], hdc_next_km=round(near[1][0], 1)))
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, rows[0])
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} cities matched")


if __name__ == "__main__":
    main()
