import type { City, Factor, FactorValue } from "./lib/score";

export type Level = "city" | "region" | "country" | "assumed";
export type SiteValue = FactorValue & { year: string; level: Level; source_id: string; detail?: string };
export type SiteCity = City & {
  name: string;
  country: string;
  lat: number;
  lon: number;
  temperature_bins: Record<string, number>;
  values: Record<string, SiteValue | null>;
};
export type Source = { name: string; url: string; licence: string };
export type SiteData = { cities: SiteCity[]; factors: Factor[]; retrieved: string; sources: Record<string, Source> };

export async function loadData(): Promise<SiteData> {
  const get = async (file: string) => {
    const r = await fetch(`${import.meta.env.BASE_URL}data/${file}`);
    if (!r.ok) throw new Error(`${file}: HTTP ${r.status}`);
    return r.json();
  };
  const [main, sources] = await Promise.all([get("cities.json"), get("sources.json")]);
  return { cities: main.cities, factors: main.factors, retrieved: main.retrieved, sources };
}
