import type { SiteCity, SiteValue, Source } from "./data";
import { LEVEL_TEXT } from "./factors";
import type { Ranking, Stability } from "./lib/score";
import { mostPoints, points } from "./points";
import { groupPoints } from "./Strip";

export function standing(ranking: Ranking, id: string): string {
  const i = ranking.ranked.findIndex((r) => r.id === id);
  return i < 0 ? "Not ranked with these settings" : `Number ${i + 1} of ${ranking.ranked.length}`;
}

/** Opens inside the ranking, so it doesn't repeat the city's name, place or score. */
export function Detail({ city, shares, ideal, sources, stable, onCompare }: {
  city: SiteCity; shares: Record<string, number>; ideal: number; sources: Record<string, Source>;
  stable: Stability[string] | undefined; onCompare: () => void;
}) {
  return (
    <section className="detail" aria-label={`${city.name} in detail`}>
      <div className="detail-head">
        <p>{stable ? `In the top five in ${Math.round(stable.topFive * 100)}% of nearby weights.` : "Bars show how the city does. Points show what that adds to its score."}</p>
        <button type="button" className="btn" onClick={onCompare}>Compare {city.name}</button>
      </div>
      <div className="facts">
        {groupPoints(city, shares).map((g) => (
          <section key={g.id} className={`g-${g.id}`}>
            <h3>{g.label} <span>{g.points.toFixed(1)}</span></h3>
            <dl>
              {g.factors.filter((f) => f.id in shares).map((f) => {
                const v = city.values[f.id];
                return (
                  <div key={f.id} className={shares[f.id] ? "fact" : "fact unused"}>
                    <dt>{f.label}</dt>
                    {v ? (
                      <dd>
                        <p><strong>{v.level === "assumed" ? "Main everyday language" : f.show(v.raw, ideal)}</strong>
                          <span>{points(city, shares, f.id).toFixed(1)} <small>of {mostPoints(city, shares, f.id).toFixed(1)}</small></span></p>
                        <span className="meter" aria-hidden="true"><span style={{ width: `${v.scaled * 100}%` }} /></span>
                        <small>{v.detail && <>{v.detail[0]!.toUpperCase() + v.detail.slice(1)}. </>}<SourceNote value={v} sources={sources} /></small>
                      </dd>
                    ) : <dd><small>No data. Left out of this city’s score.</small></dd>}
                  </div>
                );
              })}
            </dl>
          </section>
        ))}
      </div>
    </section>
  );
}

function SourceNote({ value, sources }: { value: SiteValue; sources: Record<string, Source> }) {
  const used = value.source_id.split("+").flatMap((s) => sources[s] ?? []);
  return (
    <>
      <span className={`level level-${value.level}`}>{LEVEL_TEXT[value.level]}</span>, {value.year},{" "}
      {used.map((s, i) => <span key={s.url + s.name}>{i > 0 && ", "}<a href={s.url} target="_blank" rel="noreferrer">{s.name}</a></span>)}
    </>
  );
}
