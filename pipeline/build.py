"""Join the tidy tables, transform, validate, and write the JSON the site reads."""
import json
import sys

import pandas as pd

from audit import load, percentile_scale
from common import ROOT, cities
from sources.nightlife import KNOWN_ZERO

import numpy as np

OUT = ROOT / "web" / "public" / "data"

# id, tidy factor, log offset (None = no log), lower is better, allowed raw range
FACTORS = [dict(zip(("id", "log", "lowerIsBetter", "range"), f)) for f in (
    ("income", 0, False, (100, 300_000)), ("cost", None, True, (5, 250)),
    ("safety", 0.5, True, (0, 200)), ("country", None, False, (0, 100)),
    ("temperature", None, False, (0, 366)), ("sunny", None, False, (0, 366)),
    ("extremes", None, True, (0, 366)), ("air", 0, True, (1, 200)),
    ("transit", None, False, (0, 100)), ("walk", None, False, (0, 100)), ("nightlife", 0, False, (0, 50_000)),
    ("internet", 0, False, (1, 5_000)), ("flights", 0, False, (0, 1_000)), ("english", None, False, (200, 700)),
    ("mountains", 5, True, (0, 200)), ("beaches", 5, True, (0, 200)), ("size", 0, False, (50_000, 60_000_000)),
    ("lively", None, False, (0, 100)), ("diversity", 1, False, (0, 100)),
)]
LEVELS = {"city", "region", "country", "assumed"}
COUNTS = ("nightlife", "flights")
HOT, COLD = 32, 0  # °C, how the hottest part of the day feels. The site lets the visitor move both.
MAX_MISSING = 3
# Sources whose owners have not said yes yet. Remove one when permission arrives. `--public` builds without them.
NEEDS_PERMISSION = {"unodc_city", "ef_epi_2026"}
RETRIEVED = "2026-12-31"

SOURCES = {
    "wb_gni": ("World Bank income", "https://data.worldbank.org/indicator/NY.GNP.PCAP.CD", "CC BY 4.0"),
    "aalto_adm1": ("Aalto regional income", "https://doi.org/10.5281/zenodo.14056855", "CC BY 4.0"),
    "wb_pli": ("World Bank price level", "https://data.worldbank.org/indicator/PA.NUS.PRVT.PLI", "CC BY 4.0"),
    "unodc_city": ("UNODC city homicide", "https://data.unodc.org/datareport/hom-victim-city", "Permission to publish not settled"),
    "wb_homicide": ("UNODC via World Bank", "https://data.worldbank.org/indicator/VC.IHR.PSRC.P5", "CC BY 4.0"),
    "wb_wgi_pv": ("World Bank stability", "https://www.worldbank.org/en/publication/worldwide-governance-indicators", "CC BY 4.0"),
    "wb_uhc": ("WHO via World Bank", "https://data.worldbank.org/indicator/SH_UHC_SCI", "CC BY 4.0"),
    "openmeteo_era5": ("Open-Meteo ERA5", "https://open-meteo.com/en/docs/historical-weather-api", "CC BY 4.0"),
    "itdp_atlas": ("ITDP Atlas", "https://atlas.itdp.org", "ODbL"),
    "osm_overpass": ("OpenStreetMap", "https://www.openstreetmap.org/copyright", "ODbL"),
    "overture_places": ("Overture Maps", "https://docs.overturemaps.org/attribution/", "CDLA Permissive 2.0, Apache 2.0 and CC0"),
    "terrain_tiles": ("Terrain Tiles on AWS", "https://registry.opendata.aws/terrain-tiles/", "Open, credit the elevation sources"),
    "overture_beaches": ("OpenStreetMap via Overture", "https://docs.overturemaps.org/attribution/", "ODbL"),
    "un_wup": ("UN World Urbanization Prospects 2025", "https://population.un.org/wup/", "CC BY 3.0 IGO"),
    "worldpop": ("WorldPop", "https://www.worldpop.org/", "CC BY 4.0"),
    "wb_migrants": ("UN via World Bank", "https://data.worldbank.org/indicator/SM.POP.TOTL.ZS", "CC BY 4.0"),
    "ookla_2026q3": ("Speedtest by Ookla", "https://registry.opendata.aws/speedtest-global-performance/", "CC BY-NC-SA 4.0"),
    "wikipedia_airports": ("Wikipedia", "https://en.wikipedia.org", "CC BY-SA 4.0"),
    "ef_epi_2026": ("EF EPI 2026", "https://www.ef.com/wwen/epi/", "Permission to publish not settled"),
}


def num(x):
    return None if x is None or pd.isna(x) else float(x)


def year(y):
    """pandas turns 2025 into 2025.0 in any column that has gaps."""
    return str(y).removesuffix(".0")


def mean_scaled(raw, cols):
    parts = [percentile_scale([num(v) for v in raw[c]]) for c in cols]
    return [None if any(p is None for p in ps) else 100 * sum(ps) / len(ps) for ps in zip(*parts)]


def waiting(raw):
    """Cities whose climate download is still to come: Open-Meteo's free limit allows about 38 a day."""
    return [i for i in raw.index if pd.isna(raw.loc[i, "temperature"])]


def build(df, raw, partial=False, public=False):
    """`partial` leaves out the cities still waiting for climate data. The scales always use every city that has a value.
    `public` applies the plan's fallbacks: national homicide rates instead of UNODC's city table, and no English factor."""
    places, late = cities(), set(waiting(raw))
    if late and not partial:
        raise ValueError(f"no climate data yet for {len(late)} cities: run sources.climate, or build with --partial")
    ids = [c["id"] for c in places]
    meta = {(r.city_id, r.factor): r for r in df.itertuples()}

    def entry(cid, factor, value, digits=1, **extra):
        m = meta[(cid, factor)]
        return dict(raw=round(value, digits), year=year(m.year), level=m.level, source_id=m.source_id) | extra

    walk = dict(zip(ids, mean_scaled(raw, ["pns", "pncf", "blockdensity"])))
    logs = raw.assign(p=np.log(raw["people_near"].clip(lower=1)), s=np.log(raw["places_near"].clip(lower=1)))
    # People count twice: the places map has big gaps (Beijing shows fewer than Helsinki), the population grid does not.
    lively = dict(zip(ids, mean_scaled(logs, ["p", "p", "s"])))
    table = {f["id"]: {} for f in FACTORS}
    for i in ids:
        r = {k: num(v) for k, v in raw.loc[i].items()}
        note = {f: str(meta[(i, f)].note) for f in ("internet", "flights")}
        simple = dict(income="income", cost="cost", safety="homicide", temperature="temperature", sunny="sunny",
                      internet="internet", flights="flights", english="english", mountains="mountains", beaches="beaches", size="size", diversity="diversity")
        for fid, col in simple.items():
            table[fid][i] = None if r[col] is None else entry(i, col, r[col], 2 if fid == "safety" else 1)
        if public and table["safety"][i] and table["safety"][i]["source_id"] in NEEDS_PERMISSION:
            table["safety"][i] = None if r["homicide_national"] is None else entry(i, "homicide_national", r["homicide_national"], 2)
        if public and "ef_epi_2026" in NEEDS_PERMISSION:
            table["english"][i] = None
        # The two maps err in opposite directions, by factors rather than by amounts, so average them on a log scale.
        # A checked zero in OpenStreetMap stays zero.
        osm, other = r["nightlife"], r["nightlife_overture"]
        table["nightlife"][i] = None if osm is None or other is None else entry(
            i, "nightlife", (osm * other) ** 0.5, 0, source_id="osm_overpass+overture_places",
            detail=f"OpenStreetMap {osm:,.0f}, Overture {other:,.0f}")
        for fid in ("internet", "flights"):
            if table[fid][i]:
                table[fid][i]["detail"] = note[fid].split(" (rev")[0] if ";" not in note[fid] and fid == "flights" else (
                    "; ".join(p.split(" (rev")[0] for p in note[fid].split("; ")))
        a, b = r["stability"], r["healthcare"]
        table["country"][i] = None if a is None or b is None else dict(
            raw=round((a + b) / 2, 1), year=f"{year(meta[(i, 'healthcare')].year)}, {year(meta[(i, 'stability')].year)}", level="country",
            source_id="wb_wgi_pv+wb_uhc", detail=f"political stability {a:.0f}, health coverage {b:.0f}")
        table["transit"][i] = None if r["pnrt"] is None else entry(i, "pnrt", 100 * r["pnrt"])
        table["walk"][i] = None if walk[i] is None else entry(
            i, "pns", walk[i], detail=f"near services {100 * r['pns']:.0f}%, near car-free places {100 * r['pncf']:.0f}%, "
                                      f"{r['blockdensity']:.0f} blocks per km²")
        table["extremes"][i] = None
        if i not in late:
            bins = {int(k): v for k, v in json.loads(meta[(i, "temperature")].note.split("bins=")[1]).items()}
            hot, cold = sum(v for k, v in bins.items() if k >= HOT), sum(v for k, v in bins.items() if k < COLD)
            # One factor, not two: a separate cold factor would hand full marks to every tropical city.
            table["extremes"][i] = entry(i, "temperature", hot + cold, detail=f"{hot:.0f} too hot, {cold:.0f} too cold")
        table["lively"][i] = None if lively[i] is None else entry(
            i, "people_near", lively[i], year="2025, 2026", source_id="worldpop+overture_places",
            detail=f"within 5 km: {r['people_near']:,.0f} people, {r['places_near']:,.0f} places to eat, shop or go out")
        table["air"][i] = None  # the CAMS stand-in is not good enough to show; waiting for GHS-UCDB

    for f in FACTORS:
        vals = table[f["id"]]
        # Assumed values get full marks and must not stretch the scale for measured ones.
        xs = [None if vals[i] is None or vals[i]["level"] == "assumed" else vals[i]["raw"] for i in ids]
        if f["log"] is not None:
            xs = [None if x is None else float(np.log(max(x, 1 if f["id"] in COUNTS else 0) + f["log"])) for x in xs]
        if all(x is None for x in xs):
            continue
        for i, s in zip(ids, percentile_scale(xs, f["lowerIsBetter"])):
            if vals[i] is not None:
                vals[i]["scaled"] = 1.0 if s is None else round(s, 6)

    return dict(
        retrieved=RETRIEVED,
        publishable=public or not NEEDS_PERMISSION,  # the web build refuses to run without this
        factors=[dict(id=f["id"], lowerIsBetter=f["lowerIsBetter"]) for f in FACTORS],
        cities=[dict(id=c["id"], name=c["name"], country=c["country"], iso3=c["iso3"], lat=c["lat"], lon=c["lon"],
                     manual=c["manual"] == "1",
                     temperature_bins=json.loads(meta[(c["id"], "temperature")].note.split("bins=")[1]),
                     values={f["id"]: table[f["id"]][c["id"]] for f in FACTORS}) for c in places if c["id"] not in late])


def validate(doc):
    errors, seen = [], set()
    not_loaded = {f["id"] for f in FACTORS if all(c["values"][f["id"]] is None for c in doc["cities"])}
    for c in doc["cities"]:
        if c["id"] in seen:
            errors.append(f"{c['id']}: duplicate id")
        seen.add(c["id"])
        for f in FACTORS:
            v, where = c["values"][f["id"]], f"{c['id']}/{f['id']}"
            if v is None:
                continue
            lo, hi = f["range"]
            if f["id"] in COUNTS and v["raw"] == 0 and not (f["id"] == "nightlife" and c["id"] in KNOWN_ZERO):
                errors.append(f"{where}: zero count, treat as a fetch or parser failure")
            if not lo <= v["raw"] <= hi:
                errors.append(f"{where}: raw {v['raw']} out of range")
            if not 0 <= v["scaled"] <= 1:
                errors.append(f"{where}: scaled {v['scaled']} not in 0-1")
            if v["level"] not in LEVELS:
                errors.append(f"{where}: unknown level {v['level']}")
            if not set(v["source_id"].split("+")) <= set(SOURCES):
                errors.append(f"{where}: unknown source {v['source_id']}")
        # A factor nobody has yet (clean air) is not a gap in this city's data.
        gone = [k for k, v in c["values"].items() if v is None and k not in not_loaded]
        if len(gone) > MAX_MISSING:
            errors.append(f"{c['id']}: {len(gone)} missing factors {gone}")
    if errors:
        raise ValueError("\n".join(errors))
    return sorted(not_loaded)


def main():
    df, raw = load()
    partial, public = "--partial" in sys.argv, "--public" in sys.argv
    late = waiting(raw)
    doc = build(df, raw, partial, public)
    empty = validate(doc)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "cities.json").write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (OUT / "sources.json").write_text(json.dumps(
        {k: dict(name=n, url=u, licence=l) for k, (n, u, l) in SOURCES.items() if not (public and k in NEEDS_PERMISSION)}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"wrote {len(doc['cities'])} cities; factors with no data yet: {empty or 'none'}")
    if late:
        print(f"{len(late)} cities left out until their climate data arrives: {' '.join(late)}")


if __name__ == "__main__":
    main()
