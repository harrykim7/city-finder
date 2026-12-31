import type { SiteCity } from "./data";

/** The most points a factor could add for this city. Factors without data hand their share to the rest. */
export function mostPoints(city: SiteCity, shares: Record<string, number>, id: string): number {
  const used = Object.entries(shares).reduce((n, [k, s]) => n + (city.values[k] ? s : 0), 0);
  return city.values[id] && used > 0 ? (100 * (shares[id] ?? 0)) / used : 0;
}

/** Points each factor adds to the score. They sum to the score out of 100. */
export function points(city: SiteCity, shares: Record<string, number>, id: string): number {
  return mostPoints(city, shares, id) * (city.values[id]?.scaled ?? 0);
}
