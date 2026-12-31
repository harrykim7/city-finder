"""Distinct nonstop passenger destinations from Wikipedia airport pages.
Scheduled and seasonal routes count; charter, cargo, not-yet-started and suspended routes do not."""
import csv, json, re, unicodedata
from concurrent.futures import ThreadPoolExecutor
from hashlib import md5

from bs4 import BeautifulSoup

from common import RAW, ROOT, cities, fetch, row, write_tidy

API = "https://en.wikipedia.org/w/api.php"
# Airports Wikipedia labels with their own town, though they serve the bigger city.
ALIAS = {"Newark": "New York", "Dallas/Fort Worth": "Dallas"}

STATUS = re.compile(r"\(([^()]*(?:begin|start|resum|suspend|end|terminat|launch)[^()]*)\)", re.I)
LABEL = re.compile(r"^(seasonal ch[ae]rter|charter|seasonal|cargo)\s*:?$", re.I)


def destinations(html):
    """Destination label -> linked article, from the passenger tables of one airport page."""
    soup = BeautifulSoup(html, "lxml")
    for t in soup.select("sup, style, .mw-editsection, .hatnote"):
        t.decompose()
    out = {}
    for table in soup.select("table"):
        head = [th.get_text(" ", strip=True).lower() for th in table.select("tr")[0].find_all("th")] if table.select("tr") else []
        if not any(h.startswith("airline") for h in head) or not any(h.startswith("destination") for h in head):
            continue
        heads = [h.get_text(" ", strip=True).lower() for h in table.find_all_previous(["h2", "h3", "h4"], limit=2)]
        if "cargo" in heads[0] or (heads[0].startswith("other") and "cargo" in heads[-1]):
            continue
        for tr in table.select("tr")[1:]:
            tds = tr.find_all("td")
            if len(tds) < 2:
                continue
            for a in tds[1].select("a[title]"):
                a.append(f"\x01{a['title'].replace(',', chr(2))}\x01")
            text = tds[1].get_text("", strip=False).replace("\xa0", " ")
            mode = "scheduled"
            for part in re.split(r"(Seasonal ch[ae]rter:|Seasonal:|Charter:|Cargo:)", text, flags=re.I):
                if LABEL.match(part.strip()):
                    mode = part.strip(" :").lower()
                    continue
                if "charter" in mode or "cherter" in mode or "cargo" in mode:
                    continue
                part = STATUS.sub(lambda m: "" if re.match(r"\s*(ends?|terminat)", m[1], re.I) else "\x00", part)
                for item in part.split(","):
                    link = re.search("\x01(.*?)\x01", item)
                    item = re.sub("\x01.*?\x01", "", item)
                    item = re.sub(r"\s+", " ", item.replace("\n", " ")).strip(" .;")
                    if item and "\x00" not in item:
                        out[item] = link[1].replace(chr(2), ",") if link else out.get(item)
    return out


def city_of(label):
    """'London–Heathrow' -> 'London'. Qualifiers such as 'San José (CR)' are kept."""
    s = re.split(r"\s*[–—]\s*", label)[0].strip()
    return "".join(ch for ch in unicodedata.normalize("NFKD", s) if not unicodedata.combining(ch))


def count_cities(links, redirects):
    """Distinct cities among the labels. Labels that lead to the same airport article are one city."""
    by_article, names = {}, set()
    for label, title in sorted(links.items()):
        name = ALIAS.get(city_of(label), city_of(label))
        if title:
            name = by_article.setdefault(redirects.get(title, title), name)
        names.add(name)
    return names


def resolve(titles):
    """Follow Wikipedia redirects, 50 titles at a time."""
    store = RAW / "wikipedia_redirects" / "map.json"
    out = json.loads(store.read_text()) if store.exists() else {}
    new = sorted(set(titles) - set(out))
    for n in range(0, len(new), 50):
        chunk = "|".join(new[n:n + 50])
        q = json.loads(fetch("wikipedia_redirects", md5(chunk.encode()).hexdigest() + ".json", API, dict(
            action="query", titles=chunk, redirects=1, format="json", formatversion=2), ok=lambda b: b'"query"' in b, pause=0.5))["query"]
        step = {r["from"]: r["to"] for r in q.get("normalized", []) + q.get("redirects", [])}
        for title in new[n:n + 50]:
            end = title
            while end in step and step[end] != end:
                end = step[end]
            out[title] = end
        store.write_text(json.dumps(out, ensure_ascii=False))
    return out


def page(code, title):
    d = json.loads(fetch("wikipedia", f"{code}.json", API, dict(
        action="parse", page=title, prop="text|revid", format="json", formatversion=2, redirects=1),
        ok=lambda b: b'"parse"' in b, pause=1))["parse"]
    if not re.search(rf"\b{code}\b", d["text"]):
        raise RuntimeError(f"{code}: the article {d['title']} does not mention this airport code")
    return d["revid"], destinations(d["text"])


def main():
    with open(ROOT / "pipeline" / "airports.csv", encoding="utf-8") as f:
        titles = {r["code"]: r["wikipedia"] for r in csv.DictReader(f)}
    codes = sorted({a for c in cities() for a in c["airports"]})
    with ThreadPoolExecutor(3) as pool:
        pages = dict(zip(codes, pool.map(lambda a: page(a, titles[a]), codes)))
    empty = [a for a in codes if not pages[a][1]]
    redirects = resolve({t for _, links in pages.values() for t in links.values() if t})
    rows = []
    for c in cities():
        links, per = {}, []
        for a in c["airports"]:
            rev, dest = pages[a]
            per.append(f"{a} {len(count_cities(dest, redirects))} (rev {rev})")
            links |= dest
        seen = count_cities(links, redirects)
        rows.append(row(c["id"], "flights", len(seen), 2026, "city", "wikipedia_airports", "; ".join(per)))
    write_tidy("flights", rows)
    if empty:
        raise RuntimeError(f"zero destinations parsed, treat as a parser failure: {empty}")


if __name__ == "__main__":
    main()
