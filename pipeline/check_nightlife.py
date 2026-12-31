"""Count bars, pubs and clubs in Overture Maps places (release 2026-12-16.0) and compare them with the OSM counts.
build.py averages the two. Run it after sources.nightlife."""
import csv

import duckdb
import numpy as np
import pandas as pd

from common import RAW, TIDY, cities, row, write_tidy

URL = "s3://overturemaps-us-west-2/release/2026-12-16.0/theme=places/type=place/*.parquet"
KINDS = ("bar", "cocktail_bar", "pub", "dance_club", "hookah_bar", "wine_bar", "gastropub", "sports_bar", "beer_bar",
         "gay_bar", "hotel_bar", "beer_garden", "irish_pub", "lounge", "dive_bar", "speakeasy", "whiskey_bar", "karaoke_bar",
         "brewery", "nightclub", "night_club", "champagne_bar", "tiki_bar", "sake_bar", "piano_bar", "rooftop_bar")
LOCAL = RAW / "overture" / "nightlife.parquet"


def download():
    """One pass over the world: keep only the bar-like places, without names or addresses."""
    if LOCAL.exists():
        return
    LOCAL.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute(f"SET extension_directory='{RAW}/duckdb_ext'; INSTALL httpfs; LOAD httpfs; SET s3_region='us-west-2'; SET threads=6;")
    con.execute(f"""COPY (SELECT taxonomy.primary AS kind, confidence, bbox.xmin AS lon, bbox.ymin AS lat
        FROM read_parquet('{URL}') WHERE taxonomy.primary IN {KINDS} AND coalesce(operating_status, 'open') = 'open')
        TO '{LOCAL}.part' (FORMAT parquet)""")
    (LOCAL.parent / (LOCAL.name + ".part")).rename(LOCAL)


def main():
    download()
    p = duckdb.sql(f"SELECT * FROM '{LOCAL}' WHERE confidence >= 0.5").df()
    osm = {r["city_id"]: int(float(r["value"])) for r in csv.DictReader(open(TIDY / "nightlife.csv", encoding="utf-8"))}
    lon, lat = p["lon"].to_numpy(), p["lat"].to_numpy()
    rows = []
    for c in cities():
        d = np.hypot((lon - c["lon"]) * np.cos(np.radians(c["lat"])), lat - c["lat"]) * 111.2
        rows.append(dict(city_id=c["id"], osm=osm[c["id"]], overture=int((d <= 10).sum())))
    t = pd.DataFrame(rows).set_index("city_id")
    t["osm_rank"], t["overture_rank"] = t["osm"].rank(ascending=False), t["overture"].rank(ascending=False)
    t["moves_up"] = t["osm_rank"] - t["overture_rank"]
    t["ratio"] = (t["overture"] / t["osm"]).round(1)
    pd.set_option("display.width", 200, "display.max_rows", 400)
    print(f"{len(t)} cities; rank correlation {t['osm_rank'].corr(t['overture_rank']):.2f}; median ratio {t['ratio'].median()}")
    big = t[t["moves_up"].abs() >= len(t) / 4].sort_values("moves_up", ascending=False)
    print(f"\n{len(big)} cities move by a quarter of the list or more (positive = OSM looks too low):\n{big.to_string()}")
    write_tidy("overture", [row(i, "nightlife_overture", int(n), 2026, "city", "overture_places", "release 2026-12-16.0, confidence 0.5 or more")
                            for i, n in t["overture"].items()])
    t.to_csv(RAW / "overture" / "compare.csv")


if __name__ == "__main__":
    main()
