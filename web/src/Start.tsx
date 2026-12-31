import { useMemo, useState } from "react";
import { Credits } from "./Credits";
import type { SiteData } from "./data";
import { GROUPS } from "./factors";
import type { Factor } from "./lib/score";
import { DEFAULT_COLD, DEFAULT_HOT, DEFAULT_IDEAL, DEFAULT_SIZE, type Settings } from "./lib/settings";
import { PRESETS, presetWeights } from "./lib/view";
import { useGlide } from "./ui";
import { useRanking } from "./useRanking";
import { WorldMap } from "./WorldMap";

/** The first screen already ranks: every choice moves the map and the top five. */
export function Start({ data, factors, onStart }: { data: SiteData; factors: Factor[]; onStart: (s: Settings) => void }) {
  const [picked, setPicked] = useState<ReadonlySet<string>>(new Set());
  const [over, setOver] = useState<string | null>(null);
  const settings = useMemo((): Settings => {
    const ids = factors.map((f) => f.id);
    const weights = picked.size === 0 ? presetWeights(PRESETS[0]!, ids) : Object.fromEntries(ids.map((id) => [id, picked.has(id) ? 8 : 2]));
    return { weights, ideal: DEFAULT_IDEAL, size: DEFAULT_SIZE, hot: DEFAULT_HOT, cold: DEFAULT_COLD, limits: {} };
  }, [factors, picked]);
  const { cities, ranking } = useRanking(data.cities, factors, settings);
  const top = ranking.ranked.slice(0, 5).map((r) => ({ ...r, city: cities.find((c) => c.id === r.id)! }));
  const list = useGlide(top.map((r) => r.id).join());
  const toggle = (id: string) => setPicked((before) => {
    const next = new Set(before);
    if (!next.delete(id)) next.add(id);
    return next;
  });

  return (
    <div className="start">
      <main className="start-pick">
        <h1>Where should you live?</h1>
        <p className="lede">Pick what matters most. Your best match updates as you choose.</p>
        {GROUPS.map((g) => (
          <section key={g.id} className={`pick-group g-${g.id}`} aria-labelledby={`pick-${g.id}`}>
            <h2 id={`pick-${g.id}`}><span className="key" aria-hidden="true" />{g.label}</h2>
            <div className="chips">
              {g.factors.map((f) => {
                const missing = !factors.some((x) => x.id === f.id);
                return (
                  <button key={f.id} type="button" className="chip" aria-pressed={picked.has(f.id)} disabled={missing} onClick={() => toggle(f.id)}>
                    {f.label}{missing && ", coming soon"}
                  </button>
                );
              })}
            </div>
          </section>
        ))}
        <div className="start-go">
          <p className="start-lead">Best match so far <strong>{top[0]?.city.name}</strong></p>
          <button type="button" className="btn primary" onClick={() => onStart(settings)}>See all {data.cities.length} cities ranked</button>
          {picked.size > 0 && <button type="button" className="btn ghost clear" onClick={() => setPicked(new Set())}>Clear {picked.size}</button>}
        </div>
        <Credits />
      </main>
      <aside className="start-live" aria-label="Live result">
        <WorldMap ranking={ranking} cities={cities} current={top[0]?.id} over={over} onOver={setOver} />
        <div className="top-five">
          <h2>{picked.size === 0 ? "Top five with balanced weights" : "Top five for your picks"}</h2>
          <ol ref={list}>
            {top.map((r, i) => (
              <li key={r.id} id={`top-${r.id}`} onPointerEnter={() => setOver(r.id)} onPointerLeave={() => setOver(null)}>
                <span className="place">{i + 1}</span>
                <span className="name">{r.city.name} {r.city.country !== r.city.name && <small>{r.city.country}</small>}</span>
                <span className="score">{Math.round(r.score * 100)}</span>
              </li>
            ))}
          </ol>
        </div>
      </aside>
    </div>
  );
}
