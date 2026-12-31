"""Ookla open data 2026 Q3: test-weighted median of tile download speeds within 10 km.
Reads only the needed row groups of the remote Parquet files, by quadkey range."""
import json, math
import duckdb
from common import RAW, cities, row, write_tidy

BASE = "https://ookla-open-data.s3.amazonaws.com/parquet/performance/type={t}/year=2026/quarter=3/2026-07-01_performance_{t}_tiles.parquet"


def quadkey(lat, lon, z=16):
    n = 2**z
    x = int((lon + 180) / 360 * n)
    s = math.sin(math.radians(lat))
    y = int((0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * n)
    return "".join(str(((x >> i) & 1) + 2 * ((y >> i) & 1)) for i in range(z - 1, -1, -1))


def prefixes(lat, lon, km=10, z=10):
    dy, dx = km / 111.2, km / (111.2 * math.cos(math.radians(lat)))
    return sorted({quadkey(lat + a * dy / 4, lon + b * dx / 4)[:z] for a in range(-4, 5) for b in range(-4, 5)})


def wmedian(pairs):
    pairs = sorted(pairs)
    half, acc = sum(w for _, w in pairs) / 2, 0
    for v, w in pairs:
        acc += w
        if acc >= half:
            return v


def main():
    con = duckdb.connect()
    con.execute(f"SET extension_directory='{RAW}/duckdb_ext'; INSTALL httpfs; LOAD httpfs; SET threads=4;")
    rows = []
    for c in cities():
        res = {}
        for t in ("fixed", "mobile"):
            path = RAW / "ookla" / f"{c['id']}_{t}.json"
            if not path.exists():
                cond = " OR ".join(f"(quadkey >= '{p}' AND quadkey < '{p}4')" for p in prefixes(c["lat"], c["lon"]))
                data = con.execute(
                    f"SELECT tile_x, tile_y, avg_d_kbps, tests FROM read_parquet('{BASE.format(t=t)}') WHERE {cond}").fetchall()
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(data))
            near = [(d, n) for x, y, d, n in json.loads(path.read_text())
                    if math.hypot((x - c["lon"]) * math.cos(math.radians(c["lat"])), y - c["lat"]) * 111.2 <= 10]
            res[t] = (wmedian(near) / 1000 if near else None, sum(n for _, n in near))
        f, m = res["fixed"][0], res["mobile"][0]
        v = None if f is None or m is None else round(math.sqrt(f * m), 1)
        rows.append(row(c["id"], "internet", v, 2026, "city", "ookla_2026q3",
                        f"fixed {f:.0f} Mbps ({res['fixed'][1]} tests), mobile {m:.0f} Mbps ({res['mobile'][1]} tests)" if v else "missing"))
        print(rows[-1]["city_id"], v, rows[-1]["note"], flush=True)
    write_tidy("internet", rows)


if __name__ == "__main__":
    main()
