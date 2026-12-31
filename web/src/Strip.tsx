import type { SiteCity } from "./data";
import { GROUPS } from "./factors";
import { points } from "./points";

export const groupPoints = (city: SiteCity, shares: Record<string, number>) =>
  GROUPS.map((g) => ({ ...g, points: g.factors.reduce((n, f) => n + points(city, shares, f.id), 0) }));

/** The score as a bar, split by group. The numbers are in the city's details. */
export function Strip({ city, shares }: { city: SiteCity; shares: Record<string, number> }) {
  return (
    <span className="strip" aria-hidden="true">
      {groupPoints(city, shares).map((g) => g.points > 0 && <span key={g.id} className={`g-${g.id}`} style={{ width: `${g.points}%` }} />)}
    </span>
  );
}
