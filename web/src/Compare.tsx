import type { SiteCity } from "./data";
import { standing } from "./Detail";
import { GROUPS } from "./factors";
import type { Ranking } from "./lib/score";
import { points } from "./points";
import { Icon } from "./ui";

export function Compare({ a, b, cities, ranking, shares, ideal, onChange }: {
  a: SiteCity; b: SiteCity; cities: SiteCity[]; ranking: Ranking; shares: Record<string, number>; ideal: number;
  onChange: (pair: string[] | undefined) => void;
}) {
  const options = [...cities].sort((x, y) => x.name.localeCompare(y.name));
  const pair = [a, b];
  const score = (c: SiteCity) => ranking.ranked.find((r) => r.id === c.id)?.score;
  return (
    <section className="detail compare" aria-labelledby="compare-title">
      <div className="detail-head">
        <h2 id="compare-title">Compare</h2>
        <button type="button" className="btn ghost end-compare" onClick={() => onChange(undefined)}><Icon name="close" />End comparison</button>
      </div>
      <table className="facts">
        <thead>
          <tr>
            <th scope="col"><span className="sr-only">Factor</span></th>
            {pair.map((c, i) => (
              <th scope="col" key={i}>
                <select aria-label={i === 0 ? "First city" : "Second city"} value={c.id}
                  onChange={(e) => onChange(i === 0 ? [e.target.value, b.id] : [a.id, e.target.value])}>
                  {options.filter((o) => o.id === c.id || !pair.includes(o)).map((o) => <option key={o.id} value={o.id}>{o.name}, {o.country}</option>)}
                </select>
                {score(c) !== undefined && <span className="big-score"><span className="sr-only">Score </span>{Math.round(score(c)! * 100)}</span>}
                <small>{standing(ranking, c.id)}</small>
              </th>
            ))}
          </tr>
        </thead>
        {GROUPS.map((g) => (
          <tbody key={g.id} className={`g-${g.id}`}>
            {g.factors.filter((f) => f.id in shares).map((f) => {
              const [x, y] = [a.values[f.id], b.values[f.id]];
              const gap = x && y ? x.scaled - y.scaled : 0;
              return (
                <tr key={f.id} className={shares[f.id] ? undefined : "unused"}>
                  <th scope="row"><span className="key" aria-hidden="true" />{f.label}</th>
                  {pair.map((c, i) => {
                    const v = c.values[f.id];
                    const wins = i === 0 ? gap > 0 : gap < 0;
                    return (
                      <td key={i} className={wins ? "wins" : undefined}>
                        {v ? (
                          <>
                            {v.level === "assumed" ? "Main everyday language" : f.show(v.raw, ideal)}
                            <span className="meter" aria-hidden="true"><span style={{ width: `${v.scaled * 100}%` }} /></span>
                            <small>{points(c, shares, f.id).toFixed(1)} points{wins && <span className="better"><Icon name="check" />Better</span>}</small>
                          </>
                        ) : "No data"}
                      </td>
                    );
                  })}
                </tr>
              );
            })}
          </tbody>
        ))}
      </table>
    </section>
  );
}
