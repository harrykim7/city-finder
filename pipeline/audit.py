"""Phase 1 audit: coverage per factor and correlations between scaled factors."""
import json, sys
import numpy as np
import pandas as pd
from common import TIDY, cities

LOG = {"income", "nightlife", "flights", "internet", "pm25"}
FLIP = {"cost", "homicide", "pm25"}
ORDER = ["income", "cost", "homicide", "stability", "healthcare", "temperature", "sunny", "pm25",
         "transport", "walkability", "nightlife", "internet", "flights", "english"]


def percentile_scale(values, flip=False):
    a = np.array([np.nan if v is None else v for v in values], float)
    lo, hi = np.nanpercentile(a, [5, 95])
    s = (np.clip(a, lo, hi) - lo) / (hi - lo)
    s = 1 - s if flip else s
    return [None if np.isnan(x) else float(x) for x in s]


def load():
    df = pd.concat([pd.read_csv(p) for p in sorted(TIDY.glob("*.csv"))])
    return df, df.pivot(index="city_id", columns="factor", values="value").loc[[c["id"] for c in cities()]]


def scaled(raw):
    def s(col, flip=False):
        return percentile_scale([None if pd.isna(v) else v for v in col], flip)
    out = pd.DataFrame(index=raw.index)
    r = raw.copy()
    r["homicide"] = np.log(r["homicide"] + 0.5)
    for f in LOG:
        r[f] = np.log(r[f])
    parts = {k: pd.Series(s(raw[k]), index=raw.index, dtype=float) for k in ("pnft", "pnrt", "pns", "pncf", "blockdensity")}
    out["transport"] = (parts["pnft"] + parts["pnrt"]) / 2   # missing if either part is missing
    out["walkability"] = (parts["pns"] + parts["pncf"] + parts["blockdensity"]) / 3
    for f in ORDER:
        if f not in out:
            out[f] = pd.Series(s(r[f], f in FLIP), index=raw.index, dtype=float)
    out["transport_rapid_only"] = parts["pnrt"]
    return out[ORDER + ["transport_rapid_only"]]


def main():
    df, raw = load()
    sc = scaled(raw)
    pd.set_option("display.width", 250, "display.max_columns", 40)
    print("COVERAGE\n", sc.notna().sum().to_string())
    print("\nLEVELS\n", df[df.value.notna()].groupby(["factor", "level"]).size().to_string())
    print("\nYEARS\n", df[df.value.notna()].groupby("factor").year.agg(lambda y: ", ".join(sorted(set(map(str, y))))).to_string())
    for name, m in (("PEARSON", sc.corr()), ("SPEARMAN", sc.corr("spearman"))):
        pairs = [(a, b, m.loc[a, b]) for i, a in enumerate(m) for b in list(m)[i + 1:] if abs(m.loc[a, b]) >= 0.7]
        print(f"\n{name} |r|>=0.7"); [print(f"  {a:12} {b:22} {v:+.2f}  n={sc[[a, b]].dropna().shape[0]}") for a, b, v in sorted(pairs, key=lambda p: -abs(p[2]))]
    print("\nMATRIX\n", sc.corr().round(2).to_string())
    print("\nRAW\n", raw.round(2).to_string())


if __name__ == "__main__":
    main()
