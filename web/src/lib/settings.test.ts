import { describe, expect, test } from "vitest";
import { countryLevelShare, decodeSettings, encodeSettings } from "./settings";

const IDS = ["income", "cost", "safety"];
const S = { weights: { income: 8, cost: 0, safety: 2 }, ideal: 18, size: 3e6, hot: 32, cold: 0, limits: { safety: 2.5 } };

describe("shareable links", () => {
  test("a link reproduces the exact settings", () => {
    expect(decodeSettings(encodeSettings(S, IDS), IDS)).toEqual(S);
  });

  test("links stay short and readable", () => {
    expect(encodeSettings(S, IDS)).toBe("w=income-8_cost-0_safety-2&t=18&limit=safety-2.5");
  });

  test("an address without settings gives null", () => {
    expect(decodeSettings("", IDS)).toBeNull();
    expect(decodeSettings("?utm_source=x", IDS)).toBeNull();
  });

  test("factors left out of a link count as zero, and unknown ones are ignored", () => {
    expect(decodeSettings("w=income-5_bogus-9", IDS)?.weights).toEqual({ income: 5, cost: 0, safety: 0 });
  });

  test("out-of-range or broken numbers are clamped or dropped", () => {
    const s = decodeSettings("w=income-99_cost-abc_safety-3.6&t=400&limit=safety-x_cost-", IDS);
    expect(s).toEqual({ weights: { income: 10, cost: 0, safety: 4 }, ideal: 40, size: 3e6, hot: 32, cold: 0, limits: {} });
    expect(decodeSettings("w=income-1&t=zzz", IDS)?.ideal).toBe(22);
  });
});

describe("countryLevelShare", () => {
  const v = (level: string) => ({ raw: 1, scaled: 1, level });
  const cities = [
    { id: "a", values: { income: v("region"), cost: v("country"), safety: v("city") } },
    { id: "b", values: { income: v("region"), cost: v("country"), safety: v("country") } },
  ];

  test("averages the weight on country-level values over the cities", () => {
    // a: cost 2/10; b: cost 2/10 + safety 4/10
    expect(countryLevelShare(cities, IDS, { income: 4, cost: 2, safety: 4 })).toBeCloseTo(0.4, 12);
  });

  test("is zero with no weights or no cities", () => {
    expect(countryLevelShare(cities, IDS, {})).toBe(0);
    expect(countryLevelShare([], IDS, { cost: 1 })).toBe(0);
  });
});

describe("comparison in the link", () => {
  test("two compared cities survive the round trip", () => {
    const s = { ...S, compare: ["tokyo-jp", "san-jose-cr"] };
    expect(encodeSettings(s, IDS)).toBe("w=income-8_cost-0_safety-2&t=18&limit=safety-2.5&vs=tokyo-jp_san-jose-cr");
    expect(decodeSettings(encodeSettings(s, IDS), IDS)).toEqual(s);
  });

  test("anything but two different, well-formed ids is ignored", () => {
    for (const vs of ["tokyo-jp", "tokyo-jp_tokyo-jp", "a_b_c", "<b>_tokyo-jp", ""])
      expect(decodeSettings(`w=income-1&vs=${encodeURIComponent(vs)}`, IDS)?.compare).toBeUndefined();
  });
});

describe("preferred city size", () => {
  test("is in the link only when it differs from the default", () => {
    const s = { ...S, size: 5e5 };
    expect(encodeSettings(s, IDS)).toBe("w=income-8_cost-0_safety-2&t=18&pop=500000&limit=safety-2.5");
    expect(decodeSettings(encodeSettings(s, IDS), IDS)).toEqual(s);
  });
  test("snaps to a size the slider offers, and ignores nonsense", () => {
    expect(decodeSettings("w=income-1&pop=600000", IDS)?.size).toBe(5e5);
    expect(decodeSettings("w=income-1&pop=-4", IDS)?.size).toBe(3e6);
    expect(decodeSettings("w=income-1&pop=x", IDS)?.size).toBe(3e6);
  });
});

describe("personal hot and cold limits", () => {
  test("are in the link only when changed", () => {
    const s = { ...S, hot: 28, cold: -6 };
    expect(encodeSettings(s, IDS)).toBe("w=income-8_cost-0_safety-2&t=18&hot=28&cold=-6&limit=safety-2.5");
    expect(decodeSettings(encodeSettings(s, IDS), IDS)).toEqual(s);
  });
  test("are clamped, and nonsense falls back to the default", () => {
    const s = decodeSettings("w=income-1&hot=99&cold=-99", IDS)!;
    expect([s.hot, s.cold]).toEqual([40, -20]);
    const t = decodeSettings("w=income-1&hot=x&cold=", IDS)!;
    expect([t.hot, t.cold]).toEqual([32, 0]);
  });
});
