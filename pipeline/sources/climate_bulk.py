"""The same ERA5 series as climate.py, read from Open-Meteo's open data on AWS (CC BY 4.0) instead of its API.

The API's free allowance is about 38 cities a day. The bulk files have no such limit: https://github.com/open-meteo/open-data
Each file covers the world, but one place needs only a few kilobytes. The daily values are derived here with the formulas in
Open-Meteo's source code; tests/test_climate_bulk.py compares them with the API for the cities that have both.
"""
import csv
import datetime as dt
import json
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from zoneinfo import ZoneInfo

import numpy as np
import requests
from omfiles import OmFileReader

from common import RAW, UA, cities

Y0, Y1 = 2016, 2025
BUCKET = "https://openmeteo.s3.amazonaws.com/data/"
ERA5 = BUCKET + "copernicus_era5/"
OUT = RAW / "openmeteo_bulk"
VARS = ["temperature_2m", "dew_point_2m", "wind_u_component_10m", "wind_v_component_10m", "shortwave_radiation", "direct_radiation"]
HOUR, CHUNK = 3600, 504  # hours in one chunk file
LAST_YEAR_FILE = 2021  # later data is in chunk files
START = int(dt.datetime(Y0 - 1, 12, 31, tzinfo=dt.UTC).timestamp())  # a day either side, for time zones
END = int(dt.datetime(Y1 + 1, 1, 2, tzinfo=dt.UTC).timestamp())
ASKED = dt.datetime(2026, 12, 31, 12, tzinfo=dt.UTC)  # the API uses one UTC offset for all years: the one on the day of the request
RAD = np.pi / 180


class Web:
    """The two calls omfiles makes on an fsspec file system, with retries."""
    local = threading.local()

    def session(self):
        if not hasattr(self.local, "s"):
            self.local.s = requests.Session()
            self.local.s.headers.update(UA)
        return self.local.s

    def _try(self, call):
        for n in range(5):
            try:
                r = call()
                r.raise_for_status()
                return r
            except requests.RequestException:
                if n == 4:
                    raise
                threading.Event().wait(2**n)

    def size(self, path):
        return int(self._try(lambda: self.session().head(path, timeout=30)).headers["content-length"])

    def cat_file(self, path, start=None, end=None, **_):
        got = self._try(lambda: self.session().get(path, headers={"Range": f"bytes={start}-{end - 1}"}, timeout=60)).content
        if len(got) != end - start:
            raise OSError(f"{path}: asked for {end - start} bytes, got {len(got)}")
        return got


def reader(url):
    return OmFileReader.from_fsspec(Web(), url)


# Formulas: Open-Meteo's Meteorology.swift and Helper/Solar

def apparent(t, dew, wind, shortwave):
    rh = np.clip(100 * np.exp(17.625 * dew / (243.04 + dew)) / np.exp(17.625 * t / (243.04 + t)), 0, 100)
    e = rh / 100 * 6.105 * np.exp(17.27 * t / (237.7 + t))
    w = wind * 0.75
    q = np.maximum(0, 0.1 * (shortwave - 550))
    return t + 0.348 * e - 0.7 * w + 0.7 * q / (w + 10) - 4.25


def sun(ts):
    """Declination (radians), equation of time (hours) and distance (AU). NOAA's formulas."""
    c = (np.asarray(ts, dtype=float) / 86400 + 2440587.5 - 2451545) / 36525
    L = (280.46646 + c * (36000.76983 + c * 0.0003032)) * RAD
    M = (357.52911 + c * (35999.05029 - 0.0001537 * c)) * RAD
    ecc = 0.016708634 - c * 0.000042037
    C = (1.914602 - c * 0.004817) * np.sin(M) + 0.019993 * np.sin(2 * M) + 0.000289 * np.sin(3 * M)
    om = (125.04 - 1934.136 * c) * RAD
    lam = L + (C - 0.00569 - 0.00478 * np.sin(om)) * RAD
    eps = (23.439291 - 0.0130042 * c + 0.00256 * np.cos(om)) * RAD
    y = np.tan(eps / 2) ** 2
    eqt = (y * np.sin(2 * L) - 2 * ecc * np.sin(M) + 4 * ecc * y * np.sin(M) * np.cos(2 * L)
           - 0.5 * y**2 * np.sin(4 * L) - 1.25 * ecc**2 * np.sin(2 * M))
    dist = 1.000001018 * (1 - ecc**2) / (1 + ecc * np.cos(M + C * RAD))
    return np.arcsin(np.sin(eps) * np.sin(lam)), eqt / RAD * 4 / 60, dist


def sunshine(direct, ts, lat, lon, samples=30):
    """Seconds of sunshine in the hour ending at each timestamp. Sunshine fades in from 60 to 180 W/m2 of direct beam."""
    decl, eqt, dist = sun(ts)
    end = (15 * ((np.asarray(ts) % 86400) / 3600 - 12 + eqt) + lon) * RAD
    back = (np.arange(samples) + 0.5) / samples * 15 * RAD
    mu = np.sin(lat * RAD) * np.sin(decl)[:, None] + np.cos(lat * RAD) * np.cos(decl)[:, None] * np.cos(end[:, None] - back)
    up = np.maximum(mu, 0)
    space = 1367.7 / dist**2
    share = up.mean(axis=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        beam = np.where(share > 0, np.minimum(np.minimum(direct / share, space), 180), 0)[:, None]
        # Low sun: cap the beam at 110% of a clear sky up to 10 degrees, and release the cap by 15.
        cap = 1.1 * space[:, None] * 0.7 ** (np.where(up > 0, up, np.nan) ** -0.678)
    lo, hi = np.sin(10 * RAD), np.sin(15 * RAD)
    f = np.clip((up - lo) / (hi - lo), 0, 1)
    f = f * f * (3 - 2 * f)
    dni = np.where(beam > cap, cap + f * (beam - cap), beam)
    out = np.where(up > 0, np.clip((dni - 60) / 120, 0, 1), 0).mean(axis=1) * HOUR
    return np.where(np.isnan(direct), np.nan, np.where(np.asarray(direct) > 0, out, 0))


def daylight(midnights, lat, lon):
    """Seconds from sunrise to sunset for each local day."""
    decl, _, _ = sun(np.asarray(midnights) + 43200)
    x = -(np.sin(0.83333 * RAD) + np.sin(lat * RAD) * np.sin(decl)) / (np.cos(lat * RAD) * np.cos(decl))
    return 2 * np.arccos(np.clip(x, -1, 1)) / RAD / 15 * HOUR


def daily(hours, how):
    return how(np.asarray(hours, dtype=float).reshape(-1, 24), axis=1)  # a missing hour makes the day missing


def terrain_cell(h, lats, lons, lat, lon, elevation):
    """Open-Meteo's choice among the nearest cell and its 8 neighbours: the closest match in height, with 30 m per km."""
    j0, i0 = int(np.abs(lats - lat).argmin()), int(np.abs(lons - lon).argmin())
    best, cell = abs(h[j0, i0] - elevation), (j0, i0)
    if best <= 100:
        return cell
    found = False
    for j in range(max(j0 - 1, 0), min(j0 + 2, len(lats))):
        for i in range(max(i0 - 1, 0), min(i0 + 2, len(lons))):
            if np.isnan(h[j, i]) or h[j, i] <= -999:
                continue
            km = 111 * np.hypot(lats[j] - lat, lons[i] - lon)
            d = abs(h[j, i] - elevation) + 30 * km
            if d < best and km < 50:
                best, cell, found = d, (j, i), True
    return cell if found and best <= 1500 else (j0, i0)


def zones():
    """Nearest GeoNames city's time zone."""
    with open(RAW / "geonames" / "cities15000.txt", encoding="utf-8") as f:
        g = [(float(r[4]), float(r[5]), r[17]) for r in csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE)]
    pos = np.array([x[:2] for x in g])
    return lambda lat, lon: g[int((((pos - (lat, lon)) * (1, np.cos(lat * RAD))) ** 2).sum(axis=1).argmin())][2]


def dem_elevation(lat, lon):
    row = int(np.floor(lat))
    px = next(p for top, p in ((-85, 120), (-80, 240), (-70, 400), (-60, 600), (-50, 800), (50, 1200), (60, 800), (70, 600), (80, 400), (85, 240), (91, 120)) if row < top)
    j, i = int(lat * 1200 + 90 * 1200) % 1200, int((lon + 180) * px)
    return float(np.ravel(reader(f"{BUCKET}copernicus_dem90/static/lat_{row}.om")[j:j + 1, i:i + 1])[0])


def files():
    """(name, first timestamp, hours) for every file that covers the period."""
    out = []
    for y in range(Y0 - 1, LAST_YEAR_FILE + 1):
        a, b = (int(dt.datetime(x, 1, 1, tzinfo=dt.UTC).timestamp()) for x in (y, y + 1))
        out.append((f"year_{y}", a, (b - a) // HOUR))
    first = int(dt.datetime(LAST_YEAR_FILE + 1, 1, 1, tzinfo=dt.UTC).timestamp()) // (CHUNK * HOUR)
    out += [(f"chunk_{n}", n * CHUNK * HOUR, CHUNK) for n in range(first, (END - 1) // (CHUNK * HOUR) + 1)]
    return out


def main():
    everything = "--all" in sys.argv  # also read the cities the API already gave, to compare the two
    todo = [c for c in cities() if not (OUT / f"{c['id']}.json").exists()
            and (everything or not (RAW / "openmeteo" / f"{c['id']}.json").exists())]
    if not todo:
        return print("nothing to download")
    OUT.mkdir(exist_ok=True)
    zone = zones()
    with ThreadPoolExecutor(16) as pool:
        height = list(pool.map(lambda c: dem_elevation(c["lat"], c["lon"]), todo))
    surface = np.asarray(reader(ERA5 + "static/HSURF.om")[:, :])
    lats, lons = np.arange(721) * 0.25 - 90, np.arange(1440) * 0.25 - 180
    cells = [terrain_cell(surface, lats, lons, c["lat"], c["lon"], z) for c, z in zip(todo, height)]

    n = (END - START) // HOUR
    data = {v: np.full((len(todo), n), np.nan, dtype="float32") for v in VARS}

    def read(var, name, t0, hours):
        r = reader(f"{ERA5}{var}/{name}.om")
        if r.shape != (721, 1440, hours):
            raise ValueError(f"{var}/{name}: unexpected shape {r.shape}")
        a, b = max(START, t0), min(END, t0 + hours * HOUR)
        lo, hi, at = (a - t0) // HOUR, (b - t0) // HOUR, (a - START) // HOUR
        for k, (j, i) in enumerate(cells):
            got = np.asarray(r[j:j + 1, i:i + 1, lo:hi]).ravel()
            # Year and chunk files overlap around New Year 2022. Never let a gap overwrite a value.
            part = data[var][k, at:at + len(got)]
            np.copyto(part, got, where=~np.isnan(got))

    with ThreadPoolExecutor(48) as pool:
        jobs = [pool.submit(read, v, *f) for v in VARS for f in files()]
        for k, j in enumerate(as_completed(jobs), 1):
            j.result()
            if k % 50 == 0:
                print(f"{k}/{len(jobs)} files", flush=True)

    days = [(dt.date(Y0, 1, 1) + dt.timedelta(d)).isoformat() for d in range((dt.date(Y1 + 1, 1, 1) - dt.date(Y0, 1, 1)).days)]
    for k, (c, z, (j, i)) in enumerate(zip(todo, height, cells)):
        tz = zone(c["lat"], c["lon"])
        offset = int(ASKED.astimezone(ZoneInfo(tz)).utcoffset().total_seconds())
        # Like the API: whole hours only, dropping the half hour of India and others.
        begin = int(dt.datetime(Y0, 1, 1, tzinfo=dt.UTC).timestamp()) - int(offset / HOUR) * HOUR
        s = slice((begin - START) // HOUR, (begin - START) // HOUR + 24 * len(days))
        t, dew, u, v, sw, direct = (data[x][k, s].astype(float) for x in VARS)
        lapse = 0.0065 * ((surface[j, i] if surface[j, i] > -999 else 0) - z)  # -999 marks the sea
        ts = begin + np.arange(24 * len(days)) * HOUR
        feel = daily(apparent(t + lapse, dew + lapse, np.hypot(u, v), sw), np.max)
        lit = daily(sunshine(direct, ts, lats[j], lons[i]), np.sum)
        light = daylight(ts[::24], c["lat"], c["lon"])
        nums = lambda x, n=2: [None if np.isnan(q) else round(float(q), n) for q in x]
        (OUT / f"{c['id']}.json").write_text(json.dumps(dict(
            latitude=lats[j], longitude=lons[i], utc_offset_seconds=offset, timezone=tz, elevation=z, source="openmeteo_s3_era5",
            daily=dict(time=days, apparent_temperature_max=nums(feel, 1), sunshine_duration=nums(lit), daylight_duration=nums(light)))))
    print(f"{len(todo)} cities saved")


if __name__ == "__main__":
    main()
