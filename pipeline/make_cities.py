"""Write cities.csv from city_list.txt: ids, display names and centres.
Centre = OpenStreetMap's place point (Nominatim). FIXED holds the ones moved by hand after comparing with
GeoNames and the UN population centre and looking at each on a map."""
import csv
import json
import re

from common import RAW, ROOT, fetch

DISPLAY = {"Yaounde": "Yaoundé", "Sao Paulo": "São Paulo", "Bogota": "Bogotá", "Medellin": "Medellín", "San Jose": "San José",
           "Malaga": "Málaga", "Krakow": "Kraków", "Reykjavik": "Reykjavík"}
FIXED = {
    # The 20 centres reviewed in Phase 1.
    "vancouver-ca": (49.2827, -123.1207), "toronto-ca": (43.6532, -79.3832), "seoul-kr": (37.5665, 126.9780),
    "tokyo-jp": (35.6812, 139.7671), "singapore-sg": (1.2868, 103.8545), "london-gb": (51.5074, -0.1278),
    "berlin-de": (52.5200, 13.4050), "zurich-ch": (47.3769, 8.5417), "lisbon-pt": (38.7139, -9.1394),
    "istanbul-tr": (41.0369, 28.9850), "dubai-ae": (25.1972, 55.2744), "tbilisi-ge": (41.6934, 44.8015),
    "almaty-kz": (43.2380, 76.9450), "karachi-pk": (24.8607, 67.0011), "nairobi-ke": (-1.2864, 36.8172),
    "lagos-ng": (6.4541, 3.3947), "mexico-city-mx": (19.4326, -99.1332), "medellin-co": (6.2502, -75.5683),
    "buenos-aires-ar": (-34.6037, -58.3816),
    # OSM's point is the middle of a wide municipality, not the centre people mean.
    "rio-de-janeiro-br": (-22.9064, -43.1822), "birmingham-gb": (52.4814, -1.8998), "manchester-gb": (53.4810, -2.2374),
    "liverpool-gb": (53.4106, -2.9779), "fortaleza-br": (-3.7275, -38.5275), "bogota-co": (4.6097, -74.0818),
    "malaga-es": (36.7202, -4.4203), "kigali-rw": (-1.9500, 30.0588), "novosibirsk-ru": (55.0302, 82.9204),
    "ho-chi-minh-city-vn": (10.7769, 106.7009), "panama-city-pa": (8.9936, -79.5197),
}


def slug(name):
    return re.sub(r"[^a-z]+", "-", name.lower()).strip("-")


def main():
    iso2 = json.loads((RAW / "un_wup" / "iso2.json").read_text())
    rows = []
    for line in open(ROOT / "pipeline" / "city_list.txt", encoding="utf-8"):
        if line.startswith("#") or not line.strip():
            continue
        name, country, iso3, airports, *manual = line.rstrip("\n").split("|")
        cid = f"{slug(name)}-{iso2[iso3].lower()}"
        if cid not in FIXED:
            key = f"{iso3}_{name}.json".replace(" ", "_")
            q = json.loads(fetch("nominatim_search", key, "https://nominatim.openstreetmap.org/search", dict(
                city=name, country=country, format="json", limit=3, **{"accept-language": "en"}), pause=1.1))
            q = q or json.loads(fetch("nominatim_search", key.replace(".json", "_q.json"), "https://nominatim.openstreetmap.org/search", dict(
                q=f"{name}, {country}", format="json", limit=3, **{"accept-language": "en"}), pause=1.1))
            lat, lon = round(float(q[0]["lat"]), 4), round(float(q[0]["lon"]), 4)
        else:
            lat, lon = FIXED[cid]
        rows.append([cid, DISPLAY.get(name, name), country, iso3, lat, lon, airports, manual[0] if manual else 0])
    assert len({r[0] for r in rows}) == len(rows)
    with open(ROOT / "pipeline" / "cities.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow("id name country iso3 lat lon airports manual".split())
        w.writerows(rows)
    print(len(rows), "cities")


if __name__ == "__main__":
    main()
