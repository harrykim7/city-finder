/** Pure scoring functions (plan, section 3). No UI and no data loading. */

/** `raw` is in real units. `scaled` is 0–1, where higher is always better. */
export type FactorValue = { raw: number; scaled: number };
export type City = { id: string; values: Record<string, FactorValue | null> };
export type Factor = { id: string; lowerIsBetter?: boolean };
export type Weights = Record<string, number>;
/** A hard limit in real units. A value equal to the limit passes. */
export type Dealbreaker = { factorId: string; min?: number; max?: number };

export type Ranked = { id: string; score: number };
export type RuledOut = { id: string; reasons: (Dealbreaker & { raw: number })[] };
export type NotEnoughData = { id: string; missing: string[] };
export type Ranking = { ranked: Ranked[]; ruledOut: RuledOut[]; notEnoughData: NotEnoughData[] };
/** Share of draws, 0–1, in which each city comes first or in the top five. */
export type Stability = Record<string, { first: number; topFive: number }>;

const MAX_MISSING_SHARE = 0.25;
const TOLERANCE = 1e-9; // absorbs floating-point noise in comparisons
const BIN_WIDTH = 2; // °C, set by the pipeline
const NEAR = 6; // °C either side of the ideal

/** Log (optional), clip to the 5th–95th percentile, rescale to 0–1, flip if lower is better. */
export function scaleValues(
  raw: (number | null)[],
  { lowerIsBetter = false, logOffset }: { lowerIsBetter?: boolean; logOffset?: number } = {},
): (number | null)[] {
  const xs = raw.map((v) => (v === null || logOffset === undefined ? v : Math.log(v + logOffset)));
  const sorted = xs.filter((v) => v !== null).sort((a, b) => a - b);
  const lo = percentile(sorted, 0.05);
  const hi = percentile(sorted, 0.95);
  return xs.map((v) => {
    if (v === null) return null;
    if (hi === lo) return 0.5;
    const s = (Math.min(Math.max(v, lo), hi) - lo) / (hi - lo);
    return lowerIsBetter ? 1 - s : s;
  });
}

/** Linear interpolation, the same as numpy's default. */
function percentile(sorted: number[], p: number): number {
  const at = p * (sorted.length - 1);
  const below = sorted[Math.floor(at)] ?? 0;
  const above = sorted[Math.ceil(at)] ?? 0;
  return below + (above - below) * (at - Math.floor(at));
}

/** Days a year within 6 °C of the ideal. Bin keys are lower edges; cut bins count in proportion. */
export function daysNear(bins: Record<string, number>, ideal: number): number {
  let days = 0;
  for (const [key, count] of Object.entries(bins)) {
    const from = Number(key);
    const overlap = Math.min(from + BIN_WIDTH, ideal + NEAR) - Math.max(from, ideal - NEAR);
    days += count * (Math.max(0, overlap) / BIN_WIDTH);
  }
  return days;
}

/** Days a year whose hottest part feels like `limit` °C or more. A bin cut by the limit counts in proportion. */
export function daysAbove(bins: Record<string, number>, limit: number): number {
  return Object.entries(bins).reduce((n, [from, count]) =>
    n + count * Math.min(1, Math.max(0, (Number(from) + BIN_WIDTH - limit) / BIN_WIDTH)), 0);
}

/** Days a year that feel colder than `limit` °C even at their warmest. */
export function daysBelow(bins: Record<string, number>, limit: number): number {
  return Object.values(bins).reduce((n, count) => n + count, 0) - daysAbove(bins, limit);
}

/** 1 for a city of the preferred size, falling to 0 at ten times bigger or smaller. */
export function sizeMatch(people: number, preferred: number): number {
  return Math.max(0, 1 - Math.abs(Math.log10(people / preferred)));
}

/** Each weight as a share of the total, 0–1. */
export function weightShares(factors: Factor[], weights: Weights): Record<string, number> {
  const ws = weightList(factors, weights);
  const total = sum(ws);
  return Object.fromEntries(factors.map((f, i) => [f.id, total === 0 ? 0 : ws[i]! / total]));
}

export function rankCities(
  cities: City[],
  factors: Factor[],
  weights: Weights,
  dealbreakers: Dealbreaker[] = [],
): Ranking {
  const ws = weightList(factors, weights);
  const total = sum(ws);
  const result: Ranking = { ranked: [], ruledOut: [], notEnoughData: [] };
  if (total === 0) return result;

  const eligible: City[] = [];
  for (const city of cities) {
    const reasons: RuledOut["reasons"] = [];
    const missing = new Set<string>();
    let unknownLimit = false;
    for (const d of dealbreakers) {
      const v = city.values[d.factorId];
      if (!v) {
        unknownLimit = true;
        missing.add(d.factorId);
      } else if ((d.max !== undefined && v.raw > d.max) || (d.min !== undefined && v.raw < d.min)) {
        reasons.push({ ...d, raw: v.raw });
      }
    }
    let missingWeight = 0;
    factors.forEach((f, i) => {
      if (ws[i]! > 0 && !city.values[f.id]) {
        missingWeight += ws[i]!;
        missing.add(f.id);
      }
    });

    if (reasons.length > 0) result.ruledOut.push({ id: city.id, reasons });
    else if (unknownLimit || missingWeight / total > MAX_MISSING_SHARE + TOLERANCE)
      result.notEnoughData.push({ id: city.id, missing: [...missing] });
    else eligible.push(city);
  }
  result.ranked = order(eligible, factors, ws);
  return result;
}

/**
 * How often each ranked city stays first, or in the top five, when every weight is multiplied by
 * a random number from 0.7 to 1.3. The set of ranked cities stays fixed; only their order varies.
 * Measures sensitivity to weights only, not data error.
 */
export function stability(
  cities: City[],
  factors: Factor[],
  weights: Weights,
  dealbreakers: Dealbreaker[] = [],
  seed = 1,
  draws = 500,
): Stability {
  const inRanking = new Set(rankCities(cities, factors, weights, dealbreakers).ranked.map((r) => r.id));
  const eligible = cities.filter((c) => inRanking.has(c.id));
  if (eligible.length === 0) return {};

  const ws = weightList(factors, weights);
  const random = seededRandom(seed);
  const counts = new Map(eligible.map((c) => [c.id, { first: 0, topFive: 0 }]));
  for (let n = 0; n < draws; n++) {
    const nudged = ws.map((w) => w * (0.7 + 0.6 * random()));
    order(eligible, factors, nudged).slice(0, 5).forEach((r, place) => {
      const c = counts.get(r.id)!;
      if (place === 0) c.first++;
      c.topFive++;
    });
  }
  return Object.fromEntries(
    [...counts].map(([id, c]) => [id, { first: c.first / draws, topFive: c.topFive / draws }]),
  );
}

/**
 * Score and sort. Clipping can give several extreme cities the same score, so ties go to the
 * better raw value on the heaviest factor, then the next heaviest, then the ID.
 */
function order(cities: City[], factors: Factor[], ws: number[]): Ranked[] {
  const used = factors.map((f, i) => ({ ...f, w: ws[i]! })).filter((f) => f.w > 0).sort((a, b) => b.w - a.w);
  return cities
    .map((city) => {
      let points = 0;
      let weight = 0;
      for (const f of used) {
        const v = city.values[f.id];
        if (!v) continue;
        points += f.w * v.scaled;
        weight += f.w;
      }
      const score = points / weight;
      return { city, score, key: Math.round(score / TOLERANCE) };
    })
    .sort((a, b) => {
      if (a.key !== b.key) return b.key - a.key;
      for (const f of used) {
        const x = a.city.values[f.id];
        const y = b.city.values[f.id];
        if (x && y && x.raw !== y.raw) return f.lowerIsBetter ? x.raw - y.raw : y.raw - x.raw;
      }
      return a.city.id < b.city.id ? -1 : 1;
    })
    .map(({ city, score }) => ({ id: city.id, score }));
}

function weightList(factors: Factor[], weights: Weights): number[] {
  return factors.map((f) => {
    const w = weights[f.id] ?? 0;
    if (!Number.isFinite(w) || w < 0) throw new RangeError(`Weight for ${f.id} must be 0 or more, got ${w}`);
    return w;
  });
}

function sum(xs: number[]): number {
  return xs.reduce((a, b) => a + b, 0);
}

/** mulberry32: small, fast and repeatable. */
function seededRandom(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), a | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
