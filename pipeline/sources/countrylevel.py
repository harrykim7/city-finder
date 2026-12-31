"""World Bank (income, cost, stability), Aalto regional income, WHO health coverage (World Bank copy, CC BY 4.0)."""
import csv, io, json
from common import cities, fetch, matches, row, write_tidy

MIN_YEAR = 2016  # a national figure more than ten years old says little about the place today
ZEN = "https://zenodo.org/api/records/16410778/files/"


def wb(code):
    raw = fetch("worldbank", f"{code}.json", f"https://api.worldbank.org/v2/country/all/indicator/{code}",
                dict(format="json", mrnev=1, per_page=400), ok=lambda b: b'"countryiso3code"' in b)
    meta, data = json.loads(raw)
    assert meta["pages"] == 1
    return {d["countryiso3code"]: (d["value"], d["date"]) for d in data}


def table(key):
    raw = fetch("aalto", key, ZEN + key + "/content", ok=lambda b: b"iso3" in b[:50])
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))


def main():
    gni, pli, pv, uhc = wb("NY.GNP.PCAP.CD"), wb("PA.NUS.PRVT.PLI"), wb("GOV_WGI_PV_SC"), wb("SH_UHC_SCI")
    adm1 = {r["admID"]: r for r in table("tabulated_adm1_gni_perCapita.csv")}
    adm0 = {r["iso3"]: r for r in table("tabulated_adm0_gni_perCapita.csv")}
    rows, near = [], matches()
    for c in cities():
        i, iso = c["id"], c["iso3"]
        reg = adm1.get(near[i]["adm_id"])
        if reg is None or iso not in adm0:
            reg, ratio = {"region": "NA"}, 1.0
        else:
            assert reg["iso3"] == iso
            ratio = float(reg["2023"]) / float(adm0[iso]["2023"])
        v, y = gni.get(iso, (None, None))
        rows.append(row(i, "income", None if v is None else round(v * ratio), y,
                        "country" if reg["region"] == "NA" else "region", "wb_gni+aalto_adm1",
                        "no national figure" if v is None else f"national {v:.0f} x ratio {ratio:.3f} (2023), region {reg['region']}"))
        for f, src, sid in (("cost", pli, "wb_pli"), ("stability", pv, "wb_wgi_pv"), ("healthcare", uhc, "wb_uhc")):
            v, y = src.get(iso, (None, None))
            old = v is not None and int(y) < MIN_YEAR
            rows.append(row(i, f, None if old else v, None if old else y, "country", sid, f"{v} ({y}) too old" if old else ""))
    write_tidy("countrylevel", rows)


if __name__ == "__main__":
    main()
