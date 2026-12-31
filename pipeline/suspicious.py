"""Print the values a person should look at before trusting the ranking."""
import re

import pandas as pd

from audit import load
from build import waiting


def main():
    df, raw = load()
    note = df.set_index(["city_id", "factor"]).note
    show = lambda title, s: print(f"\n{title} ({len(s)})\n  " + ", ".join(f"{k} {v:g}" for k, v in s.items()))
    n = raw["nightlife"]
    show("Nightlife under 30 mapped places", n[n < 30].sort_values())
    f = raw["flights"]
    show("Flights: fewer than 10 destinations", f[f < 10].sort_values())
    r = pd.Series({c: float(m[1]) for c in raw.index if (m := re.search(r"ratio ([\d.]+)", str(note[(c, "income")])))})
    show("Income: region more than 2.4x the national average", r[r > 2.4].sort_values(ascending=False))
    show("Income: capital or big city region under 0.8x", r[r < 0.8].sort_values())
    h = df[(df.factor == "homicide") & (df.level == "city")].copy()
    h["national"] = h.note.str.extract(r"national ([\d.]+)")[0].astype(float)
    h["x"] = h.value / h.national
    print(f"\nHomicide: city figure at least 2x or at most 0.5x the national one\n{h[(h.x >= 2) | (h.x <= 0.5)][['city_id', 'value', 'year', 'national']].sort_values('value').to_string(index=False)}")
    s = raw["sunny"].dropna()
    show("Sunny days: top 12", s.sort_values(ascending=False).head(12))
    show("Sunny days: bottom 6", s.sort_values().head(6))
    show("Internet: slowest 6", raw["internet"].sort_values().head(6))
    t = raw["pnrt"]
    print(f"\nRapid transit exactly 0: {', '.join(t[t == 0].index)}")
    for k in ("homicide", "cost", "healthcare", "stability", "english", "internet", "pnrt", "pns", "income"):
        print(f"No {k}: {', '.join(raw.index[raw[k].isna()])}")
    print(f"\nWaiting for climate: {len(waiting(raw))}")


if __name__ == "__main__":
    main()
