/** Map projection and presets. No UI. */

/** Matches the outline in world.ts: plain longitude and latitude, from 84° N to 58° S. */
export const MAP = { width: 360, height: 142 } as const;
export const project = (lat: number, lon: number) => ({ x: lon + 180, y: 84 - lat });

export type Preset = { label: string; other: number; weights: Record<string, number> };

/** Balanced doubles extreme days, because that one factor covers both heat and cold.
 * `other` is the weight of every factor the preset doesn't name. */
export const PRESETS: Preset[] = [
  { label: "Balanced", other: 5, weights: { extremes: 10 } },
  { label: "Career", other: 2, weights: { income: 10, internet: 7, flights: 7, english: 6, country: 5 } },
  { label: "Night owl", other: 2, weights: { nightlife: 10, lively: 8, transit: 7, walk: 6, safety: 5, flights: 4 } },
  { label: "Quiet", other: 2, weights: { safety: 10, country: 8, air: 7, walk: 5, sunny: 4, nightlife: 0, lively: 0, flights: 0 } },
  { label: "Outdoors", other: 2, weights: { mountains: 10, beaches: 8, temperature: 7, extremes: 7, sunny: 7, air: 7, walk: 4, nightlife: 1 } },
];

export const presetWeights = (p: Preset, ids: string[]) =>
  Object.fromEntries(ids.map((id) => [id, p.weights[id] ?? p.other]));
