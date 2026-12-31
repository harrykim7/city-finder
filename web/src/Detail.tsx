import type { SiteCity, SiteValue, Source } from "./data";
import { GROUPS, LEVEL_TEXT } from "./factors";
import type { Ranking, Stability } from "./lib/score";
import { mostPoints, points } from "./points";
import { groupPoints, Strip } from "./Strip";

export function standing(ranking: Ranking, id: string): string {
  const i = ranking.ranked.findIndex((r) => r.id === id);
  return i < 0 ? "Not ranked with these settings" : `Number ${i + 1} of ${ranking.ranked.length}`;
}

export function Detail({ city, ranking, shares, ideal, sources, stable, onCompare }: {
  city: SiteCity; ranking: Ranking; shares: Record<string, number>; ideal: number; sources: Record<string, Source>;
  stable: Stability[string] | undefined; onCompare: () => void;
}) {
  const score = ranking.ranked.find((r) => r.id === city.id)?.score;
  return (
    <section className="detail" aria-labelledby="detail-title">
      <div className="detail-head">
        <div>
          <h2 id="detail-title">{city.name}</h2>
          <p>{city.country !== city.name && `${city.country}. `}{standing(ranking, city.id)}{stable && `. In the top five in ${Math.round(stable.topFive * 100)}% of nearby weights`}</p>
        </div>
        {score !== undefined && <p className="big-score"><span className="sr-only">Score </span>{Math.round(score * 100)}</p>}
      </div>
      <Strip city={city} shares={shares} />
      <dl className="split">
        {groupPoints(city, shares).map((g) => (
          <div key={g.id} className={`g-${g.id}`}><dt><span className="key" aria-hidden="true" />{g.label}</dt><dd>{g.points.toFixed(1)}</dd></div>
        ))}
      </dl>
      <button type="button" className="btn" onClick={onCompare}>Compare with another city</button>
      <table className="facts">
        <thead><tr><th scope="col">Factor</th><th scope="col">Value</th><th scope="col">Points</th></tr></thead>
        {GROUPS.map((g) => (
          <tbody key={g.id} className={`g-${g.id}`}>
            {g.factors.filter((f) => f.id in shares).map((f) => {
              const v = city.values[f.id];
              return (
                <tr key={f.id} className={shares[f.id] ? undefined : "unused"}>
                  <th scope="row"><span className="key" aria-hidden="true" />{f.label}</th>
                  {v ? (
                    <>
                      <td>
                        {v.level === "assumed" ? "Main everyday language" : f.show(v.raw, ideal)}
                        {v.detail && <small>{v.detail}</small>}
                        <small><SourceNote value={v} sources={sources} /></small>
                      </td>
                      <td className="points">
                        <strong>{points(city, shares, f.id).toFixed(1)}</strong> <small>of {mostPoints(city, shares, f.id).toFixed(1)}</small>
                        <span className="meter" aria-hidden="true"><span style={{ width: `${v.scaled * 100}%` }} /></span>
                      </td>
                    </>
                  ) : <td colSpan={2} className="none">No data. Left out of this city’s score</td>}
                </tr>
              );
            })}
          </tbody>
        ))}
      </table>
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
