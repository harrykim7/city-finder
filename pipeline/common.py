"""Shared helpers: cached, resumable downloads and the tidy output format."""
import csv, json, pathlib, time
import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
TIDY = RAW / "tidy"
UA = {"User-Agent": "city-finder-audit/0.1"}
FIELDS = ["city_id", "factor", "value", "year", "level", "source_id", "note"]


def cities():
    with open(ROOT / "pipeline" / "cities.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["lat"], r["lon"] = float(r["lat"]), float(r["lon"])
        r["airports"] = r["airports"].split()
    return rows


def matches():
    """Region and ITDP ids found by location (places.py)."""
    with open(ROOT / "pipeline" / "matches.csv", encoding="utf-8") as f:
        return {r["city_id"]: r for r in csv.DictReader(f)}


def fetch(source, key, url, params=None, ok=None, tries=5, timeout=90, pause=0, longest=400):
    """GET with an on-disk cache. Only responses that pass `ok` are cached."""
    path = RAW / source / key
    if path.exists():
        return path.read_bytes()
    path.parent.mkdir(parents=True, exist_ok=True)
    err = None
    for n in range(tries):
        try:
            r = requests.get(url, params=params, headers=UA, timeout=timeout)
            if r.status_code == 200 and (ok is None or ok(r.content)):
                tmp = path.with_name(path.name + ".part")
                tmp.write_bytes(r.content)
                tmp.rename(path)
                time.sleep(pause)
                return r.content
            err = f"HTTP {r.status_code}: {r.content[:200]!r}"
            wait = 61 if r.status_code == 429 else 3 * 2**n
        except requests.RequestException as e:
            err, wait = repr(e), 3 * 2**n
        time.sleep(min(wait, longest))
    raise RuntimeError(f"{source}/{key} failed after {tries} tries: {err}")


def write_tidy(name, rows):
    TIDY.mkdir(parents=True, exist_ok=True)
    with open(TIDY / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows({k: r.get(k) for k in FIELDS} for r in rows)
    print(f"{name}: {sum(r['value'] is not None for r in rows)}/{len(rows)} values")


def row(city_id, factor, value, year, level, source_id, note=""):
    return dict(city_id=city_id, factor=factor, value=value, year=year,
                level=level, source_id=source_id, note=note)
