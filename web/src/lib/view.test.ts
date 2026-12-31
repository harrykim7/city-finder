import { describe, expect, test } from "vitest";
import { FACTOR_TEXT } from "../factors";
import { LAND } from "../world";
import { MAP, PRESETS, project, presetWeights, rankBands, withoutPreset } from "./view";

describe("map", () => {
  test("puts places where they belong", () => {
    expect(project(0, 0)).toEqual({ x: 180, y: 84 });
    expect(project(35.7, 139.7).x).toBeGreaterThan(project(51.5, -0.1).x); // Tokyo is right of London
    expect(project(-41.3, 174.8).y).toBeGreaterThan(project(64.1, -21.9).y); // Wellington is below Reykjavík
  });
  test("every point of the outline and the most extreme cities fit the frame", () => {
    for (const p of LAND.matchAll(/(-?[\d.]+) (-?[\d.]+)/g)) {
      expect(Number(p[1])).toBeGreaterThanOrEqual(0);
      expect(Number(p[1])).toBeLessThanOrEqual(MAP.width);
    }
    expect(project(-41.3, 174.8).y).toBeLessThan(MAP.height);
  });
});

describe("presets", () => {
  test("use only known factors and weights from 0 to 10", () => {
    for (const p of PRESETS)
      for (const [id, w] of Object.entries(p.weights)) {
        expect(FACTOR_TEXT[id]).toBeDefined();
        expect(w).toBeGreaterThanOrEqual(0);
        expect(w).toBeLessThanOrEqual(10);
      }
  });
  test("give every available factor a weight and skip unavailable ones", () => {
    for (const p of PRESETS)
      expect(Object.keys(presetWeights(p, ["income", "safety"]))).toEqual(["income", "safety"]);
  });
  test("Balanced weighs everything the same, except extreme weather, which covers both heat and cold", () => {
    const p = PRESETS.find((x) => x.label === "Balanced")!;
    const { extremes, ...rest } = presetWeights(p, Object.keys(FACTOR_TEXT));
    expect(extremes).toBe(10);
    expect(new Set(Object.values(rest))).toEqual(new Set([5]));
  });
});

describe("rankBands", () => {
  test("names each band by the places it covers", () => {
    expect(rankBands(91).map((b) => b.label)).toEqual(["Top 10", "11 to 25", "26 to 50", "51 to 91"]);
  });
  test("leaves out bands no city reaches and ends at the last place", () => {
    expect(rankBands(25).map((b) => b.label)).toEqual(["Top 10", "11 to 25"]);
    expect(rankBands(12).map((b) => b.label)).toEqual(["Top 10", "11 to 12"]);
    expect(rankBands(11).map((b) => b.label)).toEqual(["Top 10", "11"]);
    expect(rankBands(4).map((b) => b.label)).toEqual(["Top 4"]);
    expect(rankBands(0)).toEqual([]);
  });
});

describe("withoutPreset", () => {
  const ids = ["income", "extremes"];
  test("goes back to the visitor's own weights when there are any", () => {
    expect(withoutPreset("Career", ids, { income: 3, extremes: 1 })).toEqual({ income: 3, extremes: 1 });
  });
  test("otherwise goes back to Balanced, and from Balanced to equal weights", () => {
    expect(withoutPreset("Career", ids, null)).toEqual({ income: 5, extremes: 10 });
    expect(withoutPreset("Balanced", ids, null)).toEqual({ income: 5, extremes: 5 });
  });
});
