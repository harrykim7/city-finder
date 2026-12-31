import { useState, type ReactNode } from "react";
import { Credits } from "./Credits";
import type { SiteCity } from "./data";
import { FACTOR_TEXT, GROUPS } from "./factors";
import type { Ranking } from "./lib/score";
import type { Settings } from "./lib/settings";
import { Strip } from "./Strip";
import { Icon, Reveal, useGlide } from "./ui";

const SHORT = 25;
const plain = (s: string) => s.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();

export function Results({ ranking, cities, shares, settings, countryShare, noWeights, query, onQuery, open, over, onOver, onOpen, detail }: {
  ranking: Ranking; cities: SiteCity[]; shares: Record<string, number>; settings: Settings; countryShare: number; noWeights: boolean;
  query: string; onQuery: (q: string) => void;
  open: string | null; over: string | null; onOver: (id: string | null) => void; onOpen: (id: string | null) => void;
  detail: (city: SiteCity) => ReactNode;
}) {
  const [all, setAll] = useState(false);
  const byId = new Map(cities.map((c) => [c.id, c]));
  const wanted = plain(query.trim());
  const matches = (id: string) => {
    const c = byId.get(id)!;
    return plain(`${c.name} ${c.country}`).includes(wanted);
  };
  const found = ranking.ranked.map((r, i) => ({ ...r, place: i + 1 })).filter((r) => matches(r.id));
  // A city opened from the map may be further down than the short list goes.
  const rows = all || wanted ? found : found.filter((r, i) => i < SHORT || r.id === open);
  const list = useGlide(rows.map((r) => r.id).join());

  if (noWeights) return <Credits />;

  const label = (id: string) => FACTOR_TEXT[id]?.label ?? id;
  const left = [
    { title: "Ruled out by your limits", cities: ranking.ruledOut.map((c) => ({ id: c.id,
      why: c.reasons.map((x) => `${label(x.factorId)}: ${FACTOR_TEXT[x.factorId]?.show(x.raw, settings.ideal)}`).join(". ") })) },
    { title: "Not enough data", cities: ranking.notEnoughData.map((c) => ({ id: c.id, why: `No value for ${c.missing.map(label).join(", ")}` })) },
  ].map((x) => ({ ...x, cities: x.cities.filter((c) => matches(c.id)) })).filter((x) => x.cities.length > 0);

  return (
    <>
      <div className="results-head">
        <h2>{ranking.ranked.length} cities ranked</h2>
        <label className="search">
          <Icon name="search" />
          <input type="search" placeholder="Find a city" aria-label="Find a city or country" value={query} onChange={(e) => onQuery(e.target.value)} />
        </label>
        <ul className="legend" aria-label="Colours in the score bars">
          {GROUPS.map((g) => <li key={g.id} className={`g-${g.id}`}><span className="key" aria-hidden="true" />{g.label}</li>)}
        </ul>
      </div>
      {countryShare > 0.4 && (
        <p className="notice">{Math.round(countryShare * 100)}% of your weight is on country-wide data, so this mostly compares countries.</p>
      )}
      {wanted && found.length === 0 && left.length === 0 && <p className="notice">No city on the site matches “{query.trim()}”.</p>}
      <ol className="ranking" ref={list}>
        {rows.map((r) => {
          const city = byId.get(r.id)!;
          const isOpen = open === r.id;
          return (
            <li key={r.id} id={`li-${r.id}`} className={isOpen ? "opened" : undefined}>
              <button type="button" id={`row-${r.id}`} className={over === r.id ? "row over" : "row"} aria-expanded={isOpen}
                onClick={() => onOpen(isOpen ? null : r.id)} onPointerEnter={() => onOver(r.id)} onPointerLeave={() => onOver(null)}>
                <span className="place">{r.place}</span>
                <span className="name">{city.name} {city.country !== city.name && <small>{city.country}</small>}</span>
                <Strip city={city} shares={shares} />
                <span className="score"><span className="sr-only">Score </span>{Math.round(r.score * 100)}</span>
              </button>
              <Reveal open={isOpen}>{isOpen && detail(city)}</Reveal>
            </li>
          );
        })}
      </ol>
      {!wanted && found.length > SHORT && (
        <button type="button" className="btn more" onClick={() => setAll(!all)}>
          {all ? `Show the first ${SHORT} only` : `Show all ${found.length} cities`}
        </button>
      )}
      {left.map((x) => (
        <details key={x.title} className="left-out" open={wanted ? true : undefined}>
          <summary>{x.title} <small>{x.cities.length}</small></summary>
          <ul>
            {x.cities.map((c) => (
              <li key={c.id}><strong>{byId.get(c.id)!.name}</strong><span>{c.why}</span></li>
            ))}
          </ul>
        </details>
      ))}
      <Credits />
    </>
  );
}
