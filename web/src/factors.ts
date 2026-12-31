/** Wording and units for each factor. Directions and values come from the data file. */
export type FactorText = {
  id: string;
  label: string;
  measure: string;
  /** Words around the number in "Must be … " */
  limit: { before: string; after: string; start: number; step: number };
  show: (raw: number, ideal: number) => string;
};
export type Group = { id: string; label: string; factors: FactorText[] };

const n = (x: number, digits = 0) => x.toLocaleString("en", { maximumFractionDigits: digits });

const distance = (km: number) => (km >= 200 ? "None within 200 km" : km < 10 ? `${n(km, 1)} km away` : `${n(km)} km away`);
/** 690,000 or 3.6 million. */
export const people = (x: number) => (x < 1e6 ? n(Math.round(x / 1e4) * 1e4) : `${n(x / 1e6, x < 1e7 ? 1 : 0)} million`);

export const GROUPS: Group[] = [
  {
    id: "money", label: "Money", factors: [
      { id: "income", label: "Income", measure: "Average income per person in the region, US dollars",
        limit: { before: "at least $", after: "a year", start: 20000, step: 1000 }, show: (r) => `$${n(r)} a year` },
      { id: "cost", label: "Low cost of living", measure: "Country price level, where the US is 100",
        limit: { before: "at most", after: "(US = 100)", start: 70, step: 5 }, show: (r) => `${n(r)} (US = 100)` },
    ],
  },
  {
    id: "safety", label: "Safety and services", factors: [
      { id: "safety", label: "Safety", measure: "Homicides per 100,000 people a year. Says nothing about theft",
        limit: { before: "at most", after: "per 100,000", start: 5, step: 0.5 }, show: (r) => `${n(r, 1)} homicides per 100,000` },
      { id: "country", label: "Stable, well-served country", measure: "Average of political stability and health coverage, 0 to 100",
        limit: { before: "at least", after: "out of 100", start: 60, step: 5 }, show: (r) => `${n(r)} out of 100` },
    ],
  },
  {
    id: "climate", label: "Climate and nature", factors: [
      { id: "temperature", label: "Your temperature", measure: "Days a year within 6 °C of your ideal, by how the daytime high feels",
        limit: { before: "at least", after: "days a year", start: 100, step: 10 }, show: (r, ideal) => `${n(r)} days a year near ${ideal} °C` },
      { id: "extremes", label: "Few extreme days", measure: "Days a year that feel too hot or too cold. Counts humidity and wind chill",
        limit: { before: "at most", after: "days a year", start: 90, step: 10 }, show: (r) => `${n(r)} extreme days a year` },
      { id: "sunny", label: "Sunny days", measure: "Modelled days with sun for 80% of daylight. Runs high, so use it to compare",
        limit: { before: "at least", after: "days a year", start: 200, step: 10 }, show: (r) => `${n(r)} days a year` },
      { id: "air", label: "Clean air", measure: "Fine particles (PM2.5)",
        limit: { before: "at most", after: "µg/m³", start: 15, step: 1 }, show: (r) => `${n(r, 1)} µg/m³` },
      { id: "mountains", label: "Near mountains", measure: "Distance to ground at least 500 m higher than the centre",
        limit: { before: "within", after: "km", start: 50, step: 10 }, show: distance },
      { id: "beaches", label: "Near beaches", measure: "Distance to a beach on the sea or a very large lake",
        limit: { before: "within", after: "km", start: 30, step: 10 }, show: distance },
    ],
  },
  {
    id: "life", label: "City life", factors: [
      { id: "transit", label: "Metro, tram and rapid bus", measure: "People living near a station. Leaves out most suburban rail",
        limit: { before: "at least", after: "% of people", start: 20, step: 5 }, show: (r) => `${n(r)}% of people live near a station` },
      { id: "walk", label: "Walkability", measure: "Services nearby, car-free places and short blocks, 0 to 100",
        limit: { before: "at least", after: "out of 100", start: 50, step: 5 }, show: (r) => `${n(r)} out of 100` },
      { id: "nightlife", label: "Nightlife", measure: "Bars, pubs and clubs within 10 km. Average of two maps, which often disagree",
        limit: { before: "at least", after: "places", start: 200, step: 50 }, show: (r) => `About ${n(r)} bars, pubs and clubs` },
      { id: "lively", label: "Lively streets", measure: "People living, and places to eat, shop and go out, within 5 km of the centre. 0 to 100",
        limit: { before: "at least", after: "out of 100", start: 50, step: 5 }, show: (r) => `${n(r)} out of 100` },
      { id: "size", label: "City size", measure: "How close the city is to the size you prefer",
        limit: { before: "at least", after: "people", start: 500000, step: 100000 }, show: (r) => `${people(r)} people` },
      { id: "diversity", label: "International population", measure: "Share of the country’s residents born abroad. Leaves out ethnic and language mix",
        limit: { before: "at least", after: "% born abroad", start: 10, step: 1 }, show: (r) => `${n(r, 1)}% born abroad` },
    ],
  },
  {
    id: "connections", label: "Connections", factors: [
      { id: "internet", label: "Fast internet", measure: "Typical download speed, fixed and mobile combined",
        limit: { before: "at least", after: "Mbps", start: 100, step: 10 }, show: (r) => `${n(r)} Mbps` },
      { id: "flights", label: "Direct flights", measure: "Cities you can reach without a stop",
        limit: { before: "at least", after: "cities", start: 100, step: 10 }, show: (r) => `${n(r)} nonstop destinations` },
      { id: "english", label: "English", measure: "English test scores of local adults who chose to take one",
        limit: { before: "at least", after: "(EF score)", start: 500, step: 10 }, show: (r) => `EF score ${n(r)}` },
    ],
  },
];

export const FACTOR_TEXT = Object.fromEntries(GROUPS.flatMap((g) => g.factors.map((f) => [f.id, f])));
export const GROUP_OF = Object.fromEntries(GROUPS.flatMap((g) => g.factors.map((f) => [f.id, g.id])));
export const LEVEL_TEXT = { city: "City", region: "Region", country: "Whole country", assumed: "Assumed" } as const;
