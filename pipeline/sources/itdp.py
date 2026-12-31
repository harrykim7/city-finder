"""ITDP Atlas. Reads five city CSVs saved by hand from https://atlas.itdp.org
(pick an indicator, Download > all cities > data table) into data/raw/itdp/."""
import csv
from common import RAW, cities, matches, row, write_tidy

# An Atlas centre belongs to a city if its point is close, or is on the hand-checked list below.
MAX_KM = 25
# Cities inside a very wide or merged centre, whose point is far away or loses to a neighbour's.
OVERRIDE = {"guangzhou-cn": "10933", "shenzhen-cn": "10933", "dhaka-bd": "06090", "rio-de-janeiro-br": "07799",
            "san-francisco-us": "01461", "miami-us": "07168", "kyoto-jp": "04399"}
COLS = {"pnft": "transit_pnft_2025", "pnrt": "transit_pnrt_2025", "pns": "walk_pns_2025",
        "pncf": "walk_pncf_2025", "blockdensity": "city_blockdensity_2025"}


def main():
    rows, near = [], matches()
    hdc = {i: m["hdc"] if float(m["hdc_km"]) <= MAX_KM else None for i, m in near.items()} | OVERRIDE
    for ind, col in COLS.items():
        with open(RAW / "itdp" / f"{ind}.csv", encoding="utf-8") as f:
            tab = {r["hdc"]: r for r in csv.DictReader(f)}
        for c in cities():
            r = tab.get(hdc[c["id"]])
            v, year = None, 2025
            for y in (2025, 2024):  # Shanghai's 2025 walking figures are blank in the Atlas
                x = r and r.get(col.replace("2025", str(y)))
                if x and x != "NA":
                    v, year = round(float(x), 4), y
                    break
            rows.append(row(c["id"], ind, v, year, "city", "itdp_atlas", r["name"] if r else "not in Atlas"))
    write_tidy("itdp", rows)


if __name__ == "__main__":
    main()
