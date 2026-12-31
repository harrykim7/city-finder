import { describe, expect, test } from "vitest";
import {
  daysNear, rankCities, scaleValues, stability, weightShares,
  type City, type Factor, sizeMatch, daysAbove, daysBelow } from "./score";

/** Build a city from scaled values; raw equals scaled unless given. */
function city(id: string, scaled: Record<string, number | null>, raw: Record<string, number> = {}): City {
  const values: City["values"] = {};
  for (const [k, s] of Object.entries(scaled)) values[k] = s === null ? null : { raw: raw[k] ?? s, scaled: s };
  return { id, values };
}
const ids = (r: { id: string }[]) => r.map((c) => c.id);

const XY: Factor[] = [{ id: "x" }, { id: "y" }];
const A = city("a", { x: 1, y: 0 });
const B = city("b", { x: 0.5, y: 0.6 });

describe("rankCities", () => {
  test("scores are the weighted average of scaled values", () => {
    const { ranked } = rankCities([B, A], XY, { x: 10, y: 5 });
    expect(ids(ranked)).toEqual(["a", "b"]);
    expect(ranked[0]?.score).toBeCloseTo(0.667, 3);
    expect(ranked[1]?.score).toBeCloseTo(0.533, 3);
  });

  test("a city missing 33% of the weight goes to not enough data", () => {
    const r = rankCities([A, city("b", { x: 0.5, y: null })], XY, { x: 10, y: 5 });
    expect(ids(r.ranked)).toEqual(["a"]);
    expect(r.notEnoughData).toEqual([{ id: "b", missing: ["y"] }]);
  });

  test("a city missing exactly 25% is ranked on the factors it has", () => {
    const r = rankCities([city("b", { x: 0.5, y: null })], XY, { x: 9, y: 3 });
    expect(r.ranked).toEqual([{ id: "b", score: 0.5 }]);
  });

  test("a value absent from the data counts as missing", () => {
    expect(ids(rankCities([city("b", { x: 1 })], XY, { x: 1, y: 1 }).notEnoughData)).toEqual(["b"]);
  });

  test("a missing factor with zero weight does not matter", () => {
    expect(ids(rankCities([city("b", { x: 1, y: null })], XY, { x: 1, y: 0 }).ranked)).toEqual(["b"]);
  });

  test("all weights zero returns no ranking and no error", () => {
    expect(rankCities([A, B], XY, { x: 0, y: 0 })).toEqual({ ranked: [], ruledOut: [], notEnoughData: [] });
  });

  test("doubling every weight changes nothing", () => {
    const one = rankCities([A, B], XY, { x: 3, y: 4 });
    expect(ids(one.ranked)).toEqual(["b", "a"]);
    expect(rankCities([A, B], XY, { x: 6, y: 8 })).toEqual(one);
  });

  test.each([Number.NaN, Infinity, -1])("rejects a weight of %s", (w) => {
    expect(() => rankCities([A], XY, { x: w, y: 1 })).toThrow(RangeError);
  });
});

describe("dealbreakers", () => {
  const F: Factor[] = [{ id: "fun" }, { id: "homicide", lowerIsBetter: true }];
  const risky = city("risky", { fun: 1, homicide: 1 }, { homicide: 27.8 });
  const calm = city("calm", { fun: 0, homicide: 0 }, { homicide: 5 });
  const unknown = city("unknown", { fun: 0.5, homicide: null });

  test("failing one removes the city whatever its score, with the reason", () => {
    const r = rankCities([risky, calm], F, { fun: 10, homicide: 1 }, [{ factorId: "homicide", max: 5 }]);
    expect(ids(r.ranked)).toEqual(["calm"]);
    expect(r.ruledOut).toEqual([{ id: "risky", reasons: [{ factorId: "homicide", max: 5, raw: 27.8 }] }]);
  });

  test("a minimum works the same way", () => {
    const r = rankCities([risky, calm], F, { fun: 1 }, [{ factorId: "fun", min: 0.5 }]);
    expect(ids(r.ranked)).toEqual(["risky"]);
    expect(ids(r.ruledOut)).toEqual(["calm"]);
  });

  test("no value for the factor means not enough data, even at zero weight", () => {
    const r = rankCities([unknown], F, { fun: 10, homicide: 0 }, [{ factorId: "homicide", max: 5 }]);
    expect(r).toEqual({ ranked: [], ruledOut: [], notEnoughData: [{ id: "unknown", missing: ["homicide"] }] });
  });

  test("a known failure wins over missing data", () => {
    const r = rankCities([unknown], F, { fun: 1, homicide: 1 }, [{ factorId: "homicide", max: 5 }, { factorId: "fun", min: 0.9 }]);
    expect(ids(r.ruledOut)).toEqual(["unknown"]);
    expect(r.notEnoughData).toEqual([]);
  });
});

describe("cost slider alone", () => {
  test("ranks the cheapest city first, even when clipping ties the cheapest few", () => {
    const prices = Array.from({ length: 100 }, (_, i) => 100 - i); // cheapest is the last one
    const scaled = scaleValues(prices, { lowerIsBetter: true });
    const cities = prices.map((p, i): City => ({ id: `c${p}`, values: { cost: { raw: p, scaled: scaled[i]! } } }));
    const { ranked } = rankCities(cities, [{ id: "cost", lowerIsBetter: true }], { cost: 10 });
    expect(ids(ranked.slice(0, 3))).toEqual(["c1", "c2", "c3"]);
    expect(ranked.at(-1)?.id).toBe("c100");
  });
});

describe("scaleValues", () => {
  test("clips to the 5th and 95th percentiles, interpolating like numpy", () => {
    // numpy.percentile([0,1,2,3,10], [5,95]) == [0.2, 8.6]
    const s = scaleValues([0, 1, 2, 3, 10]);
    expect(s[0]).toBe(0);
    expect(s[1]).toBeCloseTo(0.8 / 8.4, 12);
    expect(s[4]).toBe(1);
  });

  test("flips when lower is better", () => {
    expect(scaleValues([1, 2, 3], { lowerIsBetter: true })).toEqual([1, expect.closeTo(0.5, 12), 0]);
  });

  test("takes logs after adding the offset", () => {
    const s = scaleValues([0.5, 9.5, 99.5], { logOffset: 0.5 }); // 1, 10, 100
    expect(s[1]).toBeCloseTo(0.5, 12);
  });

  test("keeps missing values missing and out of the percentiles", () => {
    expect(scaleValues([1, null, 2, 3])).toEqual([0, null, expect.closeTo(0.5, 12), 1]);
  });

  test("identical values all land in the middle", () => {
    expect(scaleValues([7, 7, null])).toEqual([0.5, 0.5, null]);
  });
});

describe("daysNear", () => {
  const bins = { "-2": 5, "14": 10, "16": 20, "26": 40, "28": 80 }; // keys are the lower edge of 2 °C bins

  test("counts bins within 6 °C of the ideal", () => {
    expect(daysNear(bins, 22)).toBe(60); // 16 to 28 °C
  });

  test("takes a proportional part of a bin the range cuts through", () => {
    expect(daysNear(bins, 23)).toBe(20 / 2 + 40 + 80 / 2); // 17 to 29 °C
  });

  test("handles bins below zero", () => {
    expect(daysNear(bins, 0)).toBe(5);
  });
});

describe("weightShares", () => {
  test("gives each weight as a share of the total", () => {
    expect(weightShares(XY, { x: 6, y: 2 })).toEqual({ x: 0.75, y: 0.25 });
  });

  test("is all zeros when every weight is zero", () => {
    expect(weightShares(XY, { x: 0 })).toEqual({ x: 0, y: 0 });
  });
});

describe("stability", () => {
  const close = [city("p", { x: 1, y: 0 }), city("q", { x: 0, y: 0.95 }), city("r", { x: 0.1, y: 0.1 })];
  const w = { x: 5, y: 5 };

  test("the same seed gives the same result, and another seed differs", () => {
    const one = stability(close, XY, w, [], 7);
    expect(stability(close, XY, w, [], 7)).toEqual(one);
    expect(stability(close, XY, w, [], 8)).not.toEqual(one);
  });

  test("the order in which weights are listed does not matter", () => {
    expect(stability(close, XY, { y: 5, x: 5 }, [], 7)).toEqual(stability(close, XY, { x: 5, y: 5 }, [], 7));
    expect(Object.keys(stability(close, XY, w)).sort()).toEqual(["p", "q", "r"]);
  });

  test("a close race is split and first-place shares add up to 1", () => {
    const s = stability(close, XY, w);
    // p wins when wx > 0.95 wy; with both multipliers uniform on 0.7–1.3 that is 58% of the time.
    expect(s.p!.first).toBeGreaterThan(0.5);
    expect(s.p!.first).toBeLessThan(0.66);
    expect(s.p!.first + s.q!.first + s.r!.first).toBeCloseTo(1, 12);
    expect(s.r).toEqual({ first: 0, topFive: 1 });
  });

  test("top five holds five cities per draw", () => {
    const many = Array.from({ length: 8 }, (_, i) => city(`c${i}`, { x: i / 8, y: i / 8 }));
    const s = stability(many, XY, w);
    expect(s.c7).toEqual({ first: 1, topFive: 1 });
    expect(s.c3).toEqual({ first: 0, topFive: 1 });
    expect(s.c2).toEqual({ first: 0, topFive: 0 });
  });

  test("covers only cities in the ranking", () => {
    const s = stability([...close, city("gone", { x: 1, y: null })], XY, w, [{ factorId: "x", max: 0.5 }]);
    expect(Object.keys(s).sort()).toEqual(["q", "r"]);
  });

  test("is empty when all weights are zero", () => {
    expect(stability(close, XY, { x: 0, y: 0 })).toEqual({});
  });
});

describe("sizeMatch", () => {
  test("is 1 at the preferred size and 0 at ten times bigger or smaller", () => {
    expect(sizeMatch(2e6, 2e6)).toBe(1);
    expect(sizeMatch(20e6, 2e6)).toBeCloseTo(0);
    expect(sizeMatch(0.2e6, 2e6)).toBeCloseTo(0);
    expect(sizeMatch(40e6, 2e6)).toBe(0);
  });
  test("treats twice as big and half as big the same", () => {
    expect(sizeMatch(4e6, 2e6)).toBeCloseTo(sizeMatch(1e6, 2e6));
    expect(sizeMatch(4e6, 2e6)).toBeCloseTo(0.699, 3);
  });
});

describe("hot and cold days", () => {
  const bins = { "-4": 10, "-2": 20, "0": 30, "30": 40, "32": 50, "34": 60 };
  test("count whole bins above and below a limit", () => {
    expect(daysAbove(bins, 32)).toBe(110);
    expect(daysBelow(bins, 0)).toBe(30);
  });
  test("a bin cut by the limit counts in proportion", () => {
    expect(daysAbove(bins, 33)).toBe(85);
    expect(daysBelow(bins, -1)).toBe(20);
  });
  test("are zero when nothing is that hot or cold", () => {
    expect(daysAbove(bins, 40)).toBe(0);
    expect(daysBelow(bins, -10)).toBe(0);
  });
});
