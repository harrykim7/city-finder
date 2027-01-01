"""Open-Meteo ERA5 archive. Ten years of daily data per city, ~261 API calls each.
Free limits: 600/min, 5,000/hour, 10,000/day, so about 38 cities a day.
climate_bulk.py gets the same data without that limit: run it first and this only adds up the results."""
import json
import sys
import time

import requests

from common import RAW, UA, cities, row, write_tidy

Y0, Y1 = 2016, 2025
SUNNY = 0.8  # share of daylight. 0.6 was the plan; 0.8 tracks station data better (docs/DATA_AUDIT.md)
URL = "https://archive-api.open-meteo.com/v1/archive"


def bins(temps, years, width=2):
    out = {}
    for t in temps:
        b = int(t // width) * width
        out[b] = out.get(b, 0) + 1
    return {str(k): round(v / years, 2) for k, v in sorted(out.items())}


PER_DAY = 38  # cities: 10,000 calls a day at about 261 calls a city. The server does not enforce it, so count here.


def within_limit(times, now):
    """True if one more city keeps every window of 1 to 14 days inside the free allowance."""
    return all(sum(now - t < days * 86400 for t in times) < PER_DAY * days for days in range(1, 15))


class DailyLimit(Exception):
    pass


def saved(c):
    """The downloaded file, from the API if there is one, otherwise from the bulk data."""
    return next((p for d in ("openmeteo", "openmeteo_bulk") if (p := RAW / d / f"{c['id']}.json").exists()), None)


def summary(cid, d):
    """The two yearly counts and the temperature histogram, from one city's daily series."""
    ny = Y1 - Y0 + 1
    t = [x for x in d["apparent_temperature_max"] if x is not None]
    s = [(a, b) for a, b in zip(d["sunshine_duration"], d["daylight_duration"]) if a is not None and b]
    if min(len(t), len(s)) < 0.98 * len(d["time"]):
        raise RuntimeError(f"{cid}: too many missing days")
    return dict(temperature=sum(abs(x - 22) <= 6 for x in t) / ny, sunny=sum(a / b >= SUNNY for a, b in s) / ny, bins=bins(t, ny))


def download(c):
    """One city. Waits out the minute and hour limits; the day limit ends the run (rerun tomorrow, finished cities are kept)."""
    if saved(c):
        return saved(c).read_bytes()
    path = RAW / "openmeteo" / f"{c['id']}.json"
    done = [p.stat().st_mtime for folder in ("openmeteo", "openmeteo_alt") for p in (RAW / folder).glob("*.json")]
    if not within_limit(done, time.time()):
        raise DailyLimit("Free daily allowance used up. Run this again tomorrow; finished cities are kept.")
    for _ in range(80):
        r = requests.get(URL, params=dict(
            latitude=c["lat"], longitude=c["lon"], start_date=f"{Y0}-01-01", end_date=f"{Y1}-12-31", timezone="auto",
            models="era5", daily="apparent_temperature_max,sunshine_duration,daylight_duration"), headers=UA, timeout=120)
        if r.status_code == 200 and b'"daily"' in r.content:
            path.write_bytes(r.content)
            time.sleep(28)
            return r.content
        reason = r.text[:200]
        if "daily" in reason.lower() and r.status_code == 429:
            raise DailyLimit(reason)
        time.sleep(300 if "ourly" in reason else 61)
    raise RuntimeError(f"{c['id']}: {reason}")


def main():
    rows, stopped = [], "--cached" in sys.argv  # --cached: only use what is already downloaded
    for c in cities():
        if stopped and not saved(c):
            rows += [row(c["id"], f, None, None, "city", "openmeteo_era5", "waiting for the daily limit") for f in ("temperature", "sunny")]
            continue
        try:
            raw = download(c)
        except DailyLimit as e:
            print(e, flush=True)
            stopped = True
            rows += [row(c["id"], f, None, None, "city", "openmeteo_era5", "waiting for the daily limit") for f in ("temperature", "sunny")]
            continue
        got, yr = summary(c["id"], json.loads(raw)["daily"]), f"{Y0}-{Y1}"
        rows.append(row(c["id"], "temperature", round(got["temperature"], 1), yr, "city", "openmeteo_era5",
                        "days within 6C of 22C; bins=" + json.dumps(got["bins"])))
        rows.append(row(c["id"], "sunny", round(got["sunny"], 1), yr, "city", "openmeteo_era5"))
        print(c["id"], got["temperature"], got["sunny"], flush=True)
    write_tidy("climate", rows)


if __name__ == "__main__":
    main()
