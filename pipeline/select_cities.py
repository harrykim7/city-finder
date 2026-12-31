"""Propose the city list by rule: the largest urban centres per world region (UN World
Urbanization Prospects 2025, CC BY 3.0 IGO), with a cap per country. Prints a proposal;
cities.csv holds the reviewed result."""
import json
from collections import Counter

import openpyxl

from common import RAW

QUOTA = {"Africa": 26, "East Asia": 18, "South-East Asia": 14, "South Asia": 12, "Central and West Asia": 22,
         "Europe": 38, "Latin America": 26, "Northern America": 18, "Oceania": 7}
CAP, CAPS = 5, {"USA": 13, "TWN": 1}  # Taiwan has no World Bank figures, so one candidate is enough

# The UN method joins dense countryside into one "centre" here, so the population is not that of a city.
NOT_ONE_CITY = {"Luxor", "Onitsha", "Owerri", "Tasikmalaya", "Kasaï-Oriental"}


def region(sub):
    if "Africa" in sub: return "Africa"
    if sub == "Eastern Asia": return "East Asia"
    if sub == "South-Eastern Asia": return "South-East Asia"
    if sub == "Southern Asia": return "South Asia"
    if sub in ("Central Asia", "Western Asia"): return "Central and West Asia"
    if "Europe" in sub: return "Europe"
    if sub.title() == "Northern America": return "Northern America"
    if sub in ("Caribbean", "Central America", "South America"): return "Latin America"
    return "Oceania"


def sheet(name, tab):
    ws = openpyxl.load_workbook(RAW / "un_wup" / name, read_only=True)[tab]
    rows = ws.iter_rows(values_only=True)
    head = [str(h) for h in next(rows)]
    return [dict(zip(head, r)) for r in rows]


def load_wup():
    cache = RAW / "un_wup" / "cities.json"
    if cache.exists():
        return json.loads(cache.read_text())
    sub = {r["ISO3_Code"]: r["SubRegName"] or r["GeoRegName"] for r in sheet("F00_locations.xlsx", "DB")
           if r["ISO3_Code"] and (r["SubRegName"] or r["GeoRegName"])}
    out = [dict(code=r["City_Code"], name=r["City_Name"], country=r["Location"], iso3=r["ISO3_Code"], pop=round(r["2025"]),
                lat=r["PWCent_Latitude"], lon=r["PWCent_Longitude"], region=region(sub[r["ISO3_Code"]]))
           for r in sheet("F21_cities.xlsx", "Data") if r["2025"] and r["ISO3_Code"] in sub]
    cache.write_text(json.dumps(out, ensure_ascii=False))
    return out


def by_rule(rows):
    per_country, per_region, chosen = Counter(), Counter(), []
    for r in sorted(rows, key=lambda r: -r["pop"]):
        if r["name"] in NOT_ONE_CITY:
            continue
        if per_region[r["region"]] < QUOTA[r["region"]] and per_country[r["iso3"]] < CAPS.get(r["iso3"], CAP):
            chosen.append(r)
            per_region[r["region"]] += 1
            per_country[r["iso3"]] += 1
    return chosen


if __name__ == "__main__":
    rows = by_rule(load_wup())
    for g in QUOTA:
        print(f"\n{g}: " + ", ".join(f"{r['name']} {r['iso3']} {r['pop'] / 1000:.1f}" for r in rows if r["region"] == g))
    print(len(rows))
