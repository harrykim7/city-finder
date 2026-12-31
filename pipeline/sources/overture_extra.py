"""Overture Maps release 2026-12-16.0, one small query per city so that it can resume: beaches (base theme, from
OpenStreetMap, ODbL) and places to eat, shop and go out."""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from math import cos, radians

import duckdb

from common import RAW, cities

REL = "s3://overturemaps-us-west-2/release/2026-12-16.0"
STREETS_KM, BEACH_KM = 5, 200
OUT = RAW / "overture"


def box(c, km):
    d = km / 111.2
    w = d / cos(radians(c["lat"]))
    return f"bbox.xmin BETWEEN {c['lon'] - w} AND {c['lon'] + w} AND bbox.ymin BETWEEN {c['lat'] - d} AND {c['lat'] + d}"


def streets_sql(c):
    return f"""SELECT taxonomy.hierarchy[1], count(*) FROM read_parquet('{REL}/theme=places/type=place/*.parquet')
        WHERE {box(c, STREETS_KM)} AND confidence >= 0.5 AND coalesce(operating_status, 'open') = 'open'
          AND taxonomy.hierarchy[1] IN ('food_and_drink', 'shopping', 'arts_and_entertainment')
          AND sqrt(pow((bbox.xmin - {c['lon']}) * cos(radians({c['lat']})), 2) + pow(bbox.ymin - {c['lat']}, 2)) * 111.2 <= {STREETS_KM}
        GROUP BY 1"""


def beaches_sql(c):
    """Longest side in metres, middle longitude and latitude."""
    return f"""SELECT round(111200 * greatest((bbox.xmax - bbox.xmin) * cos(radians(bbox.ymin)), bbox.ymax - bbox.ymin)),
          round((bbox.xmin + bbox.xmax) / 2, 4), round((bbox.ymin + bbox.ymax) / 2, 4)
        FROM read_parquet('{REL}/theme=base/type=land/*.parquet') WHERE {box(c, BEACH_KM)} AND class = 'beach'"""


def run(name):
    sql = {"streets": streets_sql, "beaches": beaches_sql}[name]
    folder = OUT / name
    folder.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute(f"SET extension_directory='{RAW}/duckdb_ext'; INSTALL httpfs; LOAD httpfs; SET s3_region='us-west-2'; SET threads=8;")

    def one(c):
        path = folder / f"{c['id']}.json"
        if not path.exists():
            data = con.cursor().execute(sql(c)).fetchall()
            path.write_text(json.dumps(data))
    todo = [c for c in cities() if not (folder / f"{c['id']}.json").exists()]
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(one, todo))
    print(name, "done")


if __name__ == "__main__":
    run(sys.argv[1])
