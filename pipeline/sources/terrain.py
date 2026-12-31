"""Distance to mountains: the nearest ground at least 500 m above the city centre, from the open Terrain Tiles on AWS
(zoom 8, about 600 m a pixel at the equator)."""
import io
import math
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image

from common import cities, fetch, row, write_tidy

Z, RISE, FAR = 8, 500, 200  # zoom, metres above the centre, km searched
N = 256 * 2**Z


def pixel(lat, lon):
    return (lon + 180) / 360 * N, (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * N


def tiles(c):
    dlat = FAR / 111.2
    x0, y0 = pixel(c["lat"] + dlat, c["lon"] - dlat / math.cos(math.radians(c["lat"])))
    x1, y1 = pixel(c["lat"] - dlat, c["lon"] + dlat / math.cos(math.radians(c["lat"])))
    return range(int(x0 // 256), int(x1 // 256) + 1), range(int(y0 // 256), int(y1 // 256) + 1)


def tile(xy):
    x, y = xy
    raw = fetch("terrain", f"{Z}/{x % 2**Z}_{y}.png", f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{x % 2**Z}/{y}.png",
                ok=lambda b: b[:4] == b"\x89PNG")
    a = np.asarray(Image.open(io.BytesIO(raw)).convert("RGB"), dtype=np.float32)
    return a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768


def despike(h):
    """The tiles hold a few wrong pixels, such as a 3,000 m one in San Diego. Cap each pixel at 150 m above its second-highest
    neighbour, which leaves real peaks alone."""
    p = np.pad(h, 1, mode="edge")
    around = np.stack([p[1 + i:p.shape[0] - 1 + i, 1 + j:p.shape[1] - 1 + j] for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j])
    return np.minimum(h, np.partition(around, 6, axis=0)[6] + 150)


def nearest_rise(h, km, base):
    """(km to the nearest ground RISE metres above base, or None; height above base of the highest ground within 50 km)."""
    high = km[h >= base + RISE]
    return (float(high.min()) if high.size else None), float(h[km <= 50].max() - base)


def main():
    need = {(x, y) for c in cities() for x in tiles(c)[0] for y in tiles(c)[1]}
    print(len(need), "tiles", flush=True)
    with ThreadPoolExecutor(12) as pool:
        got = dict(zip(need, pool.map(tile, need)))
    rows = []
    for c in cities():
        xs, ys = tiles(c)
        h = np.vstack([np.hstack([got[x, y] for x in xs]) for y in ys])
        h = despike(h)
        px = (np.arange(h.shape[1]) + 0.5 + xs[0] * 256) / N * 360 - 180
        t = math.pi * (1 - 2 * (np.arange(h.shape[0]) + 0.5 + ys[0] * 256) / N)
        py = np.degrees(np.arctan(np.sinh(t)))
        lon, lat = np.meshgrid(px, py)
        km = np.hypot((lon - c["lon"]) * np.cos(np.radians((lat + c["lat"]) / 2)), lat - c["lat"]) * 111.2
        base = float(np.median(h[km <= 2]))
        d, top = nearest_rise(h, km, base)
        within = d is not None and d <= FAR
        rows.append(row(c["id"], "mountains", round(d, 1) if within else FAR, 2017, "city", "terrain_tiles",
                        f"centre at {base:.0f} m; highest ground within 50 km is {max(top, 0):.0f} m above it" + ("" if within else "; none found")))
    write_tidy("terrain", rows)


if __name__ == "__main__":
    main()
