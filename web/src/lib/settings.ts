/** Everything a visitor can change, and its form in the page address. */
import type { City, FactorValue } from "./score";

/** `limits` holds one dealbreaker per factor: a maximum if lower is better, otherwise a minimum. */
export type Settings = {
  weights: Record<string, number>; ideal: number; size: number; hot: number; cold: number; limits: Record<string, number>; compare?: string[];
};

export const DEFAULT_IDEAL = 22;
/** °C, by how the hottest part of the day feels. */
export const DEFAULT_HOT = 32;
export const DEFAULT_COLD = 0;
export const HOT_RANGE = [26, 40] as const;
export const COLD_RANGE = [-20, 14] as const;
export const IDEAL_RANGE = [0, 40] as const;
export const MAX_WEIGHT = 10;
/** Preferred city sizes the slider offers, in people. */
export const SIZES = [2.5e5, 5e5, 1e6, 2e6, 3e6, 5e6, 1e7, 2e7, 4e7];
export const DEFAULT_SIZE = 3e6;

export function encodeSettings(s: Settings, ids: string[]): string {
  const list = (o: Record<string, number>) =>
    ids.filter((id) => o[id] !== undefined).map((id) => `${id}-${o[id]}`).join("_");
  const limits = list(s.limits);
  return `w=${list(s.weights)}&t=${s.ideal}${s.size === DEFAULT_SIZE ? "" : `&pop=${s.size}`}${s.hot === DEFAULT_HOT ? "" : `&hot=${s.hot}`}${s.cold === DEFAULT_COLD ? "" : `&cold=${s.cold}`}${limits ? `&limit=${limits}` : ""}${s.compare ? `&vs=${s.compare.join("_")}` : ""}`;
}

/** Null when the address holds no settings. Bad numbers are clamped or dropped, never thrown. */
export function decodeSettings(query: string, ids: string[]): Settings | null {
  const params = new URLSearchParams(query);
  const w = params.get("w");
  if (w === null) return null;

  const read = (text: string) => {
    const out: Record<string, number> = {};
    for (const part of text.split("_")) {
      const cut = part.indexOf("-");
      const id = part.slice(0, cut);
      const value = part.slice(cut + 1);
      if (cut > 0 && ids.includes(id) && value !== "" && Number.isFinite(Number(value))) out[id] = Number(value);
    }
    return out;
  };

  const given = read(w);
  const degrees = (key: string, fallback: number, range: readonly [number, number]) => {
    const t = params.get(key);
    return t && Number.isFinite(Number(t)) ? clamp(Math.round(Number(t)), ...range) : fallback;
  };
  const pop = Number(params.get("pop"));
  const vs = (params.get("vs") ?? "").split("_");
  const comparing = vs.length === 2 && vs[0] !== vs[1] && vs.every((id) => /^[a-z]+(-[a-z]+)+$/.test(id));
  return {
    weights: Object.fromEntries(ids.map((id) => [id, clamp(Math.round(given[id] ?? 0), 0, MAX_WEIGHT)])),
    ideal: degrees("t", DEFAULT_IDEAL, IDEAL_RANGE),
    hot: degrees("hot", DEFAULT_HOT, HOT_RANGE),
    cold: degrees("cold", DEFAULT_COLD, COLD_RANGE),
    size: pop > 0 ? SIZES.reduce((a, b) => (Math.abs(Math.log(b / pop)) < Math.abs(Math.log(a / pop)) ? b : a)) : DEFAULT_SIZE,
    limits: Object.fromEntries(Object.entries(read(params.get("limit") ?? "")).filter(([, v]) => v >= 0)),
    ...(comparing && { compare: vs }),
  };
}

type Levelled = Omit<City, "values"> & { values: Record<string, (FactorValue & { level: string }) | null> };

/** Average share of the total weight that rests on country-level values. */
export function countryLevelShare(cities: Levelled[], ids: string[], weights: Record<string, number>): number {
  const total = ids.reduce((n, id) => n + (weights[id] ?? 0), 0);
  if (total === 0 || cities.length === 0) return 0;
  let sum = 0;
  for (const c of cities) for (const id of ids) if (c.values[id]?.level === "country") sum += weights[id] ?? 0;
  return sum / total / cities.length;
}

function clamp(x: number, lo: number, hi: number): number {
  return Math.min(Math.max(x, lo), hi);
}
