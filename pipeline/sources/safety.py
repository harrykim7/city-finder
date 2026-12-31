"""UNODC city homicide rates, with the national rate as fallback.
The national rates are UNODC's too, taken from the World Bank's copy because that one is openly licensed (CC BY 4.0)."""
import csv, io
from common import cities, fetch, row, write_tidy
from sources.countrylevel import MIN_YEAR as MIN_NATIONAL, wb

URL = "https://data.unodc.org/datareport/hom-victim-city"
# city id -> (country, city) as UNODC writes them, for every city in the set with a figure from 2018 or later.
# Left out on purpose: "Provincia San Jose" (Costa Rica), 35.8 against a national 12.6, for a whole province.
CITY = {
    "vancouver-ca": ("Canada", "Vancouver, British Columbia"),
    "toronto-ca": ("Canada", "Toronto, Ontario"),
    "montreal-ca": ("Canada", "Montréal, Quebec"),
    "seoul-kr": ("Republic of Korea", "Seoul"),
    "berlin-de": ("Germany", "Berlin"),
    "hamburg-de": ("Germany", "Hamburg"),
    "munich-de": ("Germany", "Munich"),
    "zurich-ch": ("Switzerland", "Zurich"),
    "geneva-ch": ("Switzerland", "Geneva"),
    "lisbon-pt": ("Portugal", "Lisbon"),
    "istanbul-tr": ("Türkiye", "Istanbul"),
    "tbilisi-ge": ("Georgia", "Tbilisi"),
    "nairobi-ke": ("Kenya", "Nairobi"),
    "mexico-city-mx": ("Mexico", "Mexico City"),
    "monterrey-mx": ("Mexico", "Monterrey"),
    "medellin-co": ("Colombia", "Medellín"),
    "cali-co": ("Colombia", "Cali"),
    "buenos-aires-ar": ("Argentina", "Buenos Aires"),
    "yerevan-am": ("Armenia", "Yerevan"),
    "vienna-at": ("Austria", "Vienna"),
    "baku-az": ("Azerbaijan", "Baku"),
    "la-paz-bo": ("Bolivia (Plurinational State of)", "La Paz"),
    "santa-cruz-de-la-sierra-bo": ("Bolivia (Plurinational State of)", "Santa Cruz"),
    "rio-de-janeiro-br": ("Brazil", "Rio de Janeiro"),
    "sao-paulo-br": ("Brazil", "São Paulo"),
    "sofia-bg": ("Bulgaria", "Sofia"),
    "santiago-cl": ("Chile", "Santiago"),
    "zagreb-hr": ("Croatia", "Zagreb"),
    "prague-cz": ("Czechia", "Prague"),
    "copenhagen-dk": ("Denmark", "Copenhagen"),
    "santo-domingo-do": ("Dominican Republic", "Distrito Nacional"),
    "guayaquil-ec": ("Ecuador", "Guayaquil"),
    "quito-ec": ("Ecuador", "Quito"),
    "helsinki-fi": ("Finland", "Helsinki"),
    "lyon-fr": ("France", "Lyon"),
    "paris-fr": ("France", "Paris"),
    "athens-gr": ("Greece", "Athens"),
    "guatemala-city-gt": ("Guatemala", "Guatemala City"),
    "budapest-hu": ("Hungary", "Budapest"),
    "reykjavik-is": ("Iceland", "Reykjavik"),
    "milan-it": ("Italy", "Milan"),
    "naples-it": ("Italy", "Naples"),
    "rome-it": ("Italy", "Rome"),
    "amman-jo": ("Jordan", "Amman"),
    "riga-lv": ("Latvia", "Riga"),
    "vilnius-lt": ("Lithuania", "Vilnius"),
    "ulaanbaatar-mn": ("Mongolia", "Ulaanbaatar"),
    "casablanca-ma": ("Morocco", "Cassablanca"),
    "amsterdam-nl": ("Netherlands (Kingdom of the)", "Amsterdam"),
    "oslo-no": ("Norway", "Oslo"),
    "panama-city-pa": ("Panama", "Provincia de Panamá"),
    "lima-pe": ("Peru", "Lima"),
    "krakow-pl": ("Poland", "Cracow"),
    "warsaw-pl": ("Poland", "Warsaw"),
    "moscow-ru": ("Russian Federation", "Moscow"),
    "saint-petersburg-ru": ("Russian Federation", "Saint Petersburg"),
    "belgrade-rs": ("Serbia", "Belgrade"),
    "ljubljana-si": ("Slovenia", "Ljubljana"),
    "barcelona-es": ("Spain", "Barcelona"),
    "madrid-es": ("Spain", "Madrid"),
    "valencia-es": ("Spain", "Valencia"),
    "chicago-us": ("United States of America", "Chicago"),
    "los-angeles-us": ("United States of America", "Los Angeles"),
    "new-york-us": ("United States of America", "New York"),
    "montevideo-uy": ("Uruguay", "Montevideo"),
    "tashkent-uz": ("Uzbekistan", "Tashkent"),
}
MIN_YEAR = 2018  # an older city figure is worse than a fresh national one


def main():
    raw = fetch("unodc", "city_rate.csv", URL, {"submitted": 1, "unitofmeasurement[0]": "Rate per 100,000 of city population",
                "year_start": 2005, "year_end": 2023, "download": "csv"}, ok=lambda b: b"City" in b[:40])
    tab = {(r["Country"], r["City"].strip()): r for r in csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))}
    nat = wb("VC.IHR.PSRC.P5")
    rows = []
    for c in cities():
        name, best = CITY.get(c["id"]), None
        if name:
            ys = [(int(k), float(v)) for k, v in tab[name].items() if k.isdigit() and v]
            best = max(ys) if ys else None
        n = nat.get(c["iso3"])
        note = f"national {n[0]:.2f} ({n[1]})" if n else "no national figure"
        if n and int(n[1]) < MIN_NATIONAL:
            n, note = None, note + ", too old"
        rows.append(row(c["id"], "homicide_national", n and n[0], n and n[1], "country", "wb_homicide"))
        if best and best[0] >= MIN_YEAR:
            rows.append(row(c["id"], "homicide", best[1], best[0], "city", "unodc_city", note))
        else:
            if best:
                note = f"city figure {best[1]} ({best[0]}) too old"
            rows.append(row(c["id"], "homicide", n and n[0], n and n[1], "country", "wb_homicide", note))
    write_tidy("safety", rows)


if __name__ == "__main__":
    main()
