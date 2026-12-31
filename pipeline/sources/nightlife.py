"""OSM bars, pubs and nightclubs within 10 km of the centre, via Overpass (counts only)."""
import json
from hashlib import md5

from common import RAW, cities, fetch, row, write_tidy

# Two public servers with the same OpenStreetMap data. Either can be busy, so take turns.
URLS = ("https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter")
KINDS = ("bar", "pub", "nightclub")
BATCH = 6  # fewer, larger requests

# Checked by hand: alcohol venues are banned in Saudi Arabia, so zero is the real answer, not a failed download.
KNOWN_ZERO = {"riyadh-sa", "jeddah-sa", "dammam-sa", "mecca-sa"}


def counts(batch):
    q = "[out:json][timeout:170];" + "".join(
        f'nwr["amenity"="{k}"](around:10000,{c["lat"]},{c["lon"]});out count;' for c in batch for k in KINDS)
    # An Overpass timeout still returns HTTP 200 with a "remark", so check for it.
    key, body = md5(q.encode()).hexdigest() + ".json", None
    for attempt in range(20):
        try:
            body = fetch("overpass", key, URLS[attempt % 2], {"data": q}, tries=2, timeout=200, pause=3, longest=10,
                         ok=lambda b: b'"remark"' not in b and b.count(b'"count"') == len(KINDS) * len(batch))
            break
        except RuntimeError as e:
            print("busy:", str(e)[-120:], flush=True)
    if body is None:
        raise RuntimeError("both Overpass servers kept failing, try later")
    d = json.loads(body)
    n = [int(e["tags"]["total"]) for e in d["elements"]]
    return d["osm3s"]["timestamp_osm_base"][:4], [n[i:i + 3] for i in range(0, len(n), 3)]


def main():
    rows, places = [], cities()
    store = RAW / "overpass" / "by_point.json"  # "lat,lon" -> counts, so changing the city list refetches nothing else
    known = json.loads(store.read_text()) if store.exists() else {}
    new = [c for c in places if f"{c['lat']},{c['lon']}" not in known]
    for i in range(0, len(new), BATCH):
        year, per_city = counts(new[i:i + BATCH])
        known |= {f"{c['lat']},{c['lon']}": dict(year=year, n=n) for c, n in zip(new[i:i + BATCH], per_city)}
        store.write_text(json.dumps(known))
    for c in places:
        k = known[f"{c['lat']},{c['lon']}"]
        rows.append(row(c["id"], "nightlife", sum(k["n"]), k["year"], "city", "osm_overpass",
                        "bar/pub/nightclub=" + "/".join(map(str, k["n"]))))
    write_tidy("nightlife", rows)
    zero = [r["city_id"] for r in rows if r["value"] == 0 and r["city_id"] not in KNOWN_ZERO]
    if zero:
        raise RuntimeError(f"zero nightlife count: {zero}")


if __name__ == "__main__":
    main()
