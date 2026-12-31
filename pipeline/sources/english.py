"""EF EPI 2026 city scores from EF's regional pages; Berlin comes from the capital table in the PDF (p. 8)."""
import html, re, unicodedata
from common import cities, fetch, row, write_tidy

REGION = {
    "africa": dict(EGY="egypt", NGA="nigeria", AGO="angola", COD="democratic-republic-of-congo", TZA="tanzania", ZAF="south-africa",
                   SDN="sudan", ETH="ethiopia", CIV="ivory-coast", KEN="kenya", GHA="ghana", CMR="cameroon", UGA="uganda",
                   MAR="morocco", SOM="somalia", MDG="madagascar", SEN="senegal", RWA="rwanda"),
    "asia": dict(JPN="japan", CHN="china", KOR="south-korea", HKG="hong-kong", MNG="mongolia", IDN="indonesia", PHL="philippines",
                 THA="thailand", VNM="vietnam", MYS="malaysia", MMR="myanmar", KHM="cambodia", BGD="bangladesh", IND="india",
                 PAK="pakistan", AFG="afghanistan", UZB="uzbekistan", KAZ="kazakhstan"),
    "middle-east": dict(IRN="iran", SAU="saudi-arabia", JOR="jordan", IRQ="iraq", ARE="united-arab-emirates", SYR="syria",
                        KWT="kuwait", YEM="yemen", ISR="israel", QAT="qatar", LBN="lebanon"),
    "europe": dict(TUR="turkey", AZE="azerbaijan", RUS="russia", FRA="france", ESP="spain", DEU="germany", GRC="greece", ITA="italy",
                   UKR="ukraine", AUT="austria", BLR="belarus", PRT="portugal", ROU="romania", POL="poland", HUN="hungary",
                   SWE="sweden", BEL="belgium", NLD="netherlands", DNK="denmark", CZE="czech-republic", CHE="switzerland",
                   LVA="latvia", LTU="lithuania", FIN="finland", NOR="norway", HRV="croatia", SRB="serbia", BGR="bulgaria",
                   GEO="georgia", ARM="armenia"),
    "latin-america": dict(BRA="brazil", MEX="mexico", ARG="argentina", COL="colombia", PER="peru", CHL="chile",
                          DOM="dominican-republic", ECU="ecuador", GTM="guatemala", VEN="venezuela", CRI="costa-rica", BOL="bolivia",
                          HTI="haiti", URY="uruguay", PAN="panama"),
}
PAGE = {iso: f"{region}/{slug}" for region, d in REGION.items() for iso, slug in d.items()}
PDF_CAPITALS = {"berlin-de": 619}
# Not scored by EF, and English is the main everyday language. Singapore is a judgement call for Harry.
ASSUMED = {"CAN", "GBR", "SGP", "USA", "AUS", "NZL", "IRL"}
# English is not the everyday language here although the country is on the list above. Left missing.
NOT_ASSUMED = {"montreal-ca"}
# Names EF spells differently.
EF_NAME = {"yerevan-am": "Erevan", "hanoi-vn": "Hà Nội", "ho-chi-minh-city-vn": "Thành Phố Hồ Chí Minh", "cebu-ph": "Cebu City",
           "santa-cruz-de-la-sierra-bo": "Santa Cruz", "port-au-prince-ht": "Port au Prince"}


def text(raw):
    t = re.sub(r"<(script|style).*?</\1>", "", raw.decode("utf-8", "replace"), flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))


def fold(s):
    s = unicodedata.normalize("NFKD", s.replace("\u200b", "").replace("ı", "i"))
    return "".join(ch for ch in s if not unicodedata.combining(ch)).lower()


def find_city(geo, name):
    m = re.search(rf"(?:^cities|\d{{3}}) {re.escape(fold(name))} (\d{{3}})\b", fold(geo))
    return int(m[1]) if m else None


def main():
    rows = []
    for c in cities():
        i, iso = c["id"], c["iso3"]
        if i in NOT_ASSUMED or (iso not in ASSUMED and iso not in PAGE):
            why = "needs its own decision" if i in NOT_ASSUMED else "country not in the EF report"
            rows.append(row(i, "english", None, None, "", "ef_epi_2026", why))
            continue
        if iso in ASSUMED:
            rows.append(row(i, "english", 700, 2026, "assumed", "ef_epi_2026", "not scored by EF; 700 is a placeholder for a full score"))
            continue
        t = text(fetch("ef", PAGE[iso].replace("/", "_") + ".html", f"https://www.ef.com/wwen/epi/regions/{PAGE[iso]}/",
                       ok=lambda b: b"Global average score" in b))
        nat = int(re.search(r"score : (\d+)", t)[1])
        geo = ""
        if "Geographic Scores" in t and "Cities" in t[t.index("Geographic Scores"):]:
            geo = t[t.index("Cities", t.index("Geographic Scores")):t.index("Test your English", t.index("Geographic Scores"))]
        score = PDF_CAPITALS.get(i) or find_city(geo, EF_NAME.get(i, c["name"]))
        if score:
            rows.append(row(i, "english", score, 2026, "city", "ef_epi_2026", ("PDF p.8; " if i in PDF_CAPITALS else "") + f"national {nat}"))
        else:
            rows.append(row(i, "english", nat, 2026, "country", "ef_epi_2026",
                            "no city score found" + ("; the page's city list is cut short" if "Load more" in geo else "")))
    write_tidy("english", rows)


if __name__ == "__main__":
    main()
