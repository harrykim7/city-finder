"""Compare modelled sunshine hours (Open-Meteo/ERA5) with station normals quoted on Wikipedia."""
import json, re, sys
from concurrent.futures import ThreadPoolExecutor
from bs4 import BeautifulSoup
from common import RAW, cities, fetch

PAGES = {"vancouver-ca": "Vancouver", "toronto-ca": "Toronto", "seoul-kr": "Seoul", "tokyo-jp": "Tokyo", "singapore-sg": "Singapore",
         "london-gb": "London", "berlin-de": "Berlin", "zurich-ch": "Zurich", "lisbon-pt": "Lisbon", "istanbul-tr": "Istanbul",
         "dubai-ae": "Dubai", "tbilisi-ge": "Tbilisi", "almaty-kz": "Almaty", "karachi-pk": "Karachi", "mumbai-in": "Mumbai",
         "nairobi-ke": "Nairobi", "lagos-ng": "Lagos", "mexico-city-mx": "Mexico City", "medellin-co": "Medellín", "buenos-aires-ar": "Buenos Aires"}


def station(cid):
    try:
        t = json.loads(fetch("wikipedia_city", cid + ".json", "https://en.wikipedia.org/w/api.php", dict(
            action="parse", page=PAGES[cid], prop="text", format="json", formatversion=2, redirects=1), tries=2, timeout=40))["parse"]["text"]
    except Exception as e:
        return None
    for tr in BeautifulSoup(t, "lxml").select("tr"):
        th = tr.find("th")
        if th and "sunshine hours" in th.get_text().lower():
            nums = [x.get_text(strip=True).replace(",", "") for x in tr.find_all("td")]
            m = re.match(r"[\d.]+", nums[-1]) if nums else None
            if m:
                return float(m[0])


def main():
    cs = [c for c in cities() if (RAW / "openmeteo" / f"{c['id']}.json").exists()]
    with ThreadPoolExecutor(4) as ex:
        obs = list(ex.map(lambda c: station(c["id"]), cs))
    for c, o in zip(cs, obs):
        d = json.loads((RAW / "openmeteo" / f"{c['id']}.json").read_text())["daily"]
        s, l = d["sunshine_duration"], d["daylight_duration"]
        h = sum(x or 0 for x in s) / 36000
        days = sum((a or 0) / b >= .6 for a, b in zip(s, l)) / 10
        print(f"{c['id']:16} model {h:5.0f} h  station {o or float('nan'):6.0f} h  ratio {h / o if o else float('nan'):.2f}  sunny days {days:.0f}")


if __name__ == "__main__":
    main()
