import { memo, useMemo, type PointerEvent } from "react";
import type { SiteCity } from "./data";
import type { Ranking } from "./lib/score";
import { MAP, project, rankBands } from "./lib/view";
import { LAND } from "./world";

const REACH = 12; // map units: how near the pointer must be to catch a dot

/** The ranking holds the same facts, so the map is an extra way in, not the only one. */
export function WorldMap({ ranking, cities, current, over, onOver, onPick }: {
  ranking: Ranking; cities: SiteCity[]; current: string | undefined; over: string | null;
  onOver: (id: string | null) => void; onPick?: (id: string) => void;
}) {
  const bands = rankBands(ranking.ranked.length);
  const dots = useMemo(() => {
    const place = new Map(ranking.ranked.map((r, i) => [r.id, { score: r.score, place: i + 1 }]));
    // Best cities last, so they sit on top where dots overlap.
    return cities.map((c) => ({ id: c.id, name: c.name, ...project(c.lat, c.lon), rank: place.get(c.id) }))
      .sort((a, b) => (b.rank?.place ?? 1e9) - (a.rank?.place ?? 1e9));
  }, [ranking, cities]);

  const nearest = (e: PointerEvent<SVGSVGElement>) => {
    const box = e.currentTarget.getBoundingClientRect();
    const k = MAP.width / box.width;
    const x = (e.clientX - box.left) * k, y = (e.clientY - box.top) * k;
    let best: string | null = null, least = Math.min(REACH, 18 * k);
    for (const d of dots) {
      const away = Math.hypot(d.x - x, d.y - y);
      if (d.rank && away <= least) { best = d.id; least = away; }
    }
    return best;
  };
  const shown = dots.find((d) => d.id === (over ?? current));

  return (
    <div className="map">
      <div className="map-frame">
        <svg viewBox={`0 0 ${MAP.width} ${MAP.height}`} role="img" aria-label="World map of the ranked cities. The ranking has the same information."
          className={over && onPick ? "catch" : undefined}
          onPointerMove={(e) => { const id = nearest(e); if (id !== over) onOver(id); }} onPointerLeave={() => onOver(null)}
          onClick={(e) => { const id = over ?? nearest(e as unknown as PointerEvent<SVGSVGElement>); if (id) onPick?.(id); }}>
          <Land />
          {dots.map((d) => {
            const band = d.rank && bands.find((b) => d.rank!.place <= b.last);
            return <circle key={d.id} cx={d.x} cy={d.y} r={band?.r ?? 1} className={band ? "dot" : "dot out"} style={band && { fill: band.color }} />;
          })}
          {shown && <circle cx={shown.x} cy={shown.y} r={5} className="ring" />}
        </svg>
        {shown && (
          <p className={shown.x > MAP.width * 0.68 ? "map-label left" : "map-label"} style={{ left: `${(shown.x / MAP.width) * 100}%`, top: `${(shown.y / MAP.height) * 100}%` }}>
            <strong>{shown.name}</strong> {shown.rank ? `Number ${shown.rank.place}, score ${Math.round(shown.rank.score * 100)}` : "Not ranked"}
          </p>
        )}
      </div>
      {bands.length > 0 && (
        <ul className="scale" aria-label="Rank colours">
          {bands.map((b) => <li key={b.label}><span aria-hidden="true" style={{ background: b.color, width: `${b.r * 4}px`, height: `${b.r * 4}px` }} />{b.label}</li>)}
        </ul>
      )}
    </div>
  );
}

const Land = memo(() => <path d={LAND} className="land" />);
