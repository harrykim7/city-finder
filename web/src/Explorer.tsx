import { useEffect, useMemo, useState } from "react";
import { Compare } from "./Compare";
import { Controls } from "./Controls";
import type { SiteData } from "./data";
import { Detail } from "./Detail";
import { Hero } from "./Hero";
import type { Factor } from "./lib/score";
import { countryLevelShare, type Settings } from "./lib/settings";
import { Results } from "./Results";
import { glideTo, Icon, Reveal, useMedia } from "./ui";
import { useRanking } from "./useRanking";
import { useStability } from "./useStability";

/** Weights beside one page of results. Details open inside the ranking. On phones the weights are a sheet. */
export function Explorer({ data, factors, settings, onChange }: {
  data: SiteData; factors: Factor[]; settings: Settings; onChange: (s: Settings) => void;
}) {
  const { cities, shares, dealbreakers, ranking } = useRanking(data.cities, factors, settings);
  const stable = useStability(cities, factors, settings.weights, dealbreakers);
  const countryShare = useMemo(() => {
    const ranked = new Set(ranking.ranked.map((r) => r.id));
    return countryLevelShare(cities.filter((c) => ranked.has(c.id)), factors.map((f) => f.id), settings.weights);
  }, [cities, factors, settings.weights, ranking]);

  const phone = useMedia("(max-width: 51.99rem)");
  const [open, setOpen] = useState<string | null>(null);
  const [over, setOver] = useState<string | null>(null);
  const [sheet, setSheet] = useState(false);
  const [hidden, setHidden] = useState(false);
  const [query, setQuery] = useState("");
  useEffect(() => {
    if (!sheet) return;
    const key = (e: KeyboardEvent) => e.key === "Escape" && setSheet(false);
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, [sheet]);

  const noWeights = Object.values(shares).every((s) => !s);
  const { compare, ...rest } = settings;
  const pair = compare?.map((id) => cities.find((c) => c.id === id));
  const setCompare = (next: string[] | undefined) => onChange(next ? { ...rest, compare: next } : rest);
  const openCity = (id: string | null) => {
    setOpen(id);
    if (id) return glideTo(`li-${id}`, `row-${id}`);
    // Folding away a city the visitor has scrolled into would otherwise drop them somewhere further down.
    const row = open && document.getElementById(`li-${open}`);
    if (row && row.getBoundingClientRect().top < 0) glideTo(row.id);
  };
  /** From the map or the top card, where a search may be hiding the row. */
  const jump = (id: string) => {
    setQuery("");
    setSheet(false);
    openCity(id);
  };
  const startCompare = (id: string) => {
    setCompare([id, ranking.ranked.find((r) => r.id !== id)?.id ?? cities.find((c) => c.id !== id)!.id]);
    glideTo("compare", "compare-title");
  };

  return (
    <div className={hidden && !phone ? "explorer wide" : "explorer"}>
      <Controls settings={settings} shares={shares} factors={factors} onChange={onChange} open={sheet}
        collapsed={hidden && !phone} onToggle={() => (phone ? setSheet(false) : setHidden(!hidden))} />
      <main className="results">
        <Hero ranking={ranking} cities={cities} noWeights={noWeights} stable={stable} over={over} onOver={setOver} onOpen={jump} onCompare={startCompare} />
        <div id="compare">
          <Reveal open={!!(pair?.[0] && pair[1])}>
            {pair?.[0] && pair[1] && (
              <Compare a={pair[0]} b={pair[1]} cities={cities} ranking={ranking} shares={shares} ideal={settings.ideal} onChange={setCompare} />
            )}
          </Reveal>
        </div>
        <Results ranking={ranking} cities={cities} shares={shares} settings={settings} countryShare={countryShare} noWeights={noWeights}
          open={open} over={over} onOver={setOver} onOpen={openCity} query={query} onQuery={setQuery}
          detail={(city) => (
            <Detail city={city} shares={shares} ideal={settings.ideal} sources={data.sources} stable={stable?.[city.id]} onCompare={() => startCompare(city.id)} />
          )} />
      </main>
      {phone && (
        <button type="button" className="tabbar" aria-expanded={sheet} aria-controls="controls" onClick={() => setSheet(!sheet)}>
          <Icon name={sheet ? "close" : "tune"} />{sheet ? "Close weights" : "Adjust weights"}
        </button>
      )}
    </div>
  );
}
