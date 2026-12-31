import { useMemo } from "react";
import type { SiteCity } from "./data";
import { daysAbove, daysBelow, daysNear, rankCities, scaleValues, sizeMatch, weightShares, type Dealbreaker, type Factor } from "./lib/score";
import type { Settings } from "./lib/settings";

/** Everything the screens need to know about the cities under one set of settings. */
export function useRanking(all: SiteCity[], factors: Factor[], { weights, ideal, size, hot, cold, limits }: Settings) {
  const cities = useMemo(() => withSize(withWeather(all, ideal, hot, cold), size), [all, ideal, size, hot, cold]);
  const shares = useMemo(() => weightShares(factors, weights), [factors, weights]);
  const dealbreakers = useMemo(() => factors.flatMap((f): Dealbreaker[] => {
    const limit = limits[f.id];
    return limit === undefined ? [] : [{ factorId: f.id, [f.lowerIsBetter ? "max" : "min"]: limit }];
  }), [factors, limits]);
  const ranking = useMemo(() => rankCities(cities, factors, weights, dealbreakers), [cities, factors, weights, dealbreakers]);
  return { cities, shares, dealbreakers, ranking };
}

/** Score each city's size by how close it is to the visitor's choice. */
function withSize(cities: SiteCity[], preferred: number): SiteCity[] {
  return cities.map((c) => {
    const v = c.values.size;
    return v ? { ...c, values: { ...c.values, size: { ...v, scaled: sizeMatch(v.raw, preferred) } } } : c;
  });
}

/** Recount and rescale the weather factors for the visitor's own ideal and limits. */
function withWeather(cities: SiteCity[], ideal: number, hot: number, cold: number): SiteCity[] {
  const recount = (list: SiteCity[], id: string, days: (bins: Record<string, number>) => number, lowerIsBetter: boolean) => {
    const raw = list.map((c) => (c.values[id] ? days(c.temperature_bins) : null));
    const scaled = scaleValues(raw, { lowerIsBetter });
    return list.map((c, i) => {
      const v = c.values[id];
      return v ? { ...c, values: { ...c.values, [id]: { ...v, raw: raw[i]!, scaled: scaled[i]! } } } : c;
    });
  };
  const a = recount(cities, "temperature", (b) => daysNear(b, ideal), false);
  const b = recount(a, "extremes", (x) => daysAbove(x, hot) + daysBelow(x, cold), true);
  return b.map((c) => {
    const v = c.values.extremes;
    const [h, l] = [daysAbove(c.temperature_bins, hot), daysBelow(c.temperature_bins, cold)].map(Math.round);
    return v ? { ...c, values: { ...c.values, extremes: { ...v, detail: `${h} too hot, ${l} too cold` } } } : c;
  });
}
