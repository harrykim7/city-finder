import { expect, test } from "vitest";
import type { SiteCity } from "./data";
import { mostPoints, points } from "./points";

const v = (scaled: number) => ({ raw: 1, scaled, year: "2025", level: "city" as const, source_id: "x" });
const city = (values: SiteCity["values"]) => ({ id: "a", name: "A", country: "B", lat: 0, lon: 0, temperature_bins: {}, values });
const shares = { a: 0.5, b: 0.3, c: 0.2 };

test("a missing factor hands its share to the others", () => {
  const c = city({ a: v(1), b: v(0.5), c: null });
  expect(mostPoints(c, shares, "a")).toBeCloseTo(62.5);
  expect(points(c, shares, "a")).toBeCloseTo(62.5);
  expect(points(c, shares, "b")).toBeCloseTo(18.75);
  expect(points(c, shares, "c")).toBe(0);
});
test("the most points a city can get always add up to 100", () => {
  const c = city({ a: v(0), b: null, c: v(0.1) });
  expect(mostPoints(c, shares, "a") + mostPoints(c, shares, "b") + mostPoints(c, shares, "c")).toBeCloseTo(100);
});
