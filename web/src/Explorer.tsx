import { useEffect, useMemo, useRef, useState } from "react";
import { Compare } from "./Compare";
import { Controls } from "./Controls";
import type { SiteData } from "./data";
import { Detail } from "./Detail";
import type { Factor } from "./lib/score";
import { countryLevelShare, type Settings } from "./lib/settings";
import { Results } from "./Results";
import { Icon, useMedia } from "./ui";
import { useRanking } from "./useRanking";
import { useStability } from "./useStability";
import { WorldMap } from "./WorldMap";

/**
 * Three panes on a wide screen: weights, ranking, and the map with one city's details.
 * On narrower ones the details slide over the ranking, and on phones so do the weights and the map.
 */
export function Explorer({ data, factors, settings, onChange }: {
  data: SiteData; factors: Factor[]; settings: Settings; onChange: (s: Settings) => void;
}) {
  const { cities, shares, dealbreakers, ranking } = useRanking(data.cities, factors, settings);
  const stable = useStability(cities, factors, settings.weights, dealbreakers);
  const countryShare = useMemo(() => {
    const ranked = new Set(ranking.ranked.map((r) => r.id));
    return countryLevelShare(cities.filter((c) => ranked.has(c.id)), factors.map((f) => f.id), settings.weights);
  }, [cities, factors, settings.weights, ranking]);

  const wide = useMedia("(min-width: 75rem)");
  const phone = useMedia("(max-width: 51.99rem)");
  const [selected, setSelected] = useState<string | null>(null);
  const [over, setOver] = useState<string | null>(null);
  const [sheet, setSheet] = useState<"weights" | "map" | null>(null);
  const inspector = useRef<HTMLElement>(null);

  const noWeights = Object.values(shares).every((s) => !s);
  const { compare, ...rest } = settings;
  const pair = compare?.map((id) => cities.find((c) => c.id === id));
  const setCompare = (next: string[] | undefined) => onChange(next ? { ...rest, compare: next } : rest);
  // With nothing chosen, the wide layout follows whichever city is first.
  const currentId = selected ?? (wide ? ranking.ranked[0]?.id : undefined);
  const current = cities.find((c) => c.id === currentId);
  const covering = !wide && (selected !== null || compare !== undefined);

  const pick = (id: string) => {
    if (compare && wide) {
      if (!compare.includes(id)) setCompare([compare[0]!, id]);
      return;
    }
    setSelected(id);
    setSheet(null);
    inspector.current?.scrollTo(0, 0);
  };
  const close = () => {
    const back = selected;
    if (compare) setCompare(undefined);
    setSelected(null);
    setTimeout(() => document.getElementById(`row-${back}`)?.focus());
  };

  useEffect(() => {
    if (covering) inspector.current?.focus();
  }, [covering]);
  useEffect(() => {
    if (!covering && !sheet) return;
    const key = (e: KeyboardEvent) => e.key === "Escape" && (covering ? close() : setSheet(null));
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  });

  const map = <WorldMap ranking={ranking} cities={cities} current={noWeights ? undefined : currentId} over={over} onOver={setOver} onPick={pick} />;
  return (
    <div className="explorer">
      <Controls settings={settings} shares={shares} factors={factors} onChange={onChange} open={sheet === "weights"} inert={covering} />
      <main className="pane results" inert={covering}>
        {!wide && !phone && map}
        <Results ranking={ranking} cities={cities} shares={shares} settings={settings} countryShare={countryShare} noWeights={noWeights}
          stable={stable} current={currentId} over={over} onOver={setOver} onPick={pick} />
      </main>
      {covering && <div className="scrim" onClick={close} />}
      {(wide || covering) && (
        <aside ref={inspector} className={covering ? "pane inspector covering" : "pane inspector"} tabIndex={-1} aria-label="City details">
          {wide && map}
          {covering && <button type="button" className="btn ghost close" onClick={close}><Icon name="close" />Close</button>}
          {pair?.[0] && pair[1]
            ? <Compare a={pair[0]} b={pair[1]} cities={cities} ranking={ranking} shares={shares} ideal={settings.ideal} onChange={setCompare} />
            : current && !noWeights && (
              <Detail city={current} ranking={ranking} shares={shares} ideal={settings.ideal} sources={data.sources} stable={stable?.[current.id]}
                onCompare={() => setCompare([current.id, ranking.ranked.find((r) => r.id !== current.id)?.id ?? cities.find((c) => c.id !== current.id)!.id])} />
            )}
        </aside>
      )}
      {phone && !covering && (
        <>
          {sheet === "map" && <section className="sheet map-sheet" aria-label="Map">{map}</section>}
          <div className="tabbar">
            <button type="button" aria-expanded={sheet === "weights"} aria-controls="controls" onClick={() => setSheet(sheet === "weights" ? null : "weights")}>
              <Icon name={sheet === "weights" ? "close" : "tune"} />{sheet === "weights" ? "Close weights" : "Adjust weights"}
            </button>
            <button type="button" aria-expanded={sheet === "map"} onClick={() => setSheet(sheet === "map" ? null : "map")}>
              <Icon name={sheet === "map" ? "close" : "map"} />{sheet === "map" ? "Close map" : "Map"}
            </button>
          </div>
        </>
      )}
    </div>
  );
}
