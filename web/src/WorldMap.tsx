import { memo, useMemo, type PointerEvent } from "react";
import type { SiteCity } from "./data";
import type { Ranking } from "./lib/score";
import { MAP, project } from "./lib/view";
import { LAND } from "./world";

// One hue, dim to bright against the dark sea.
const LOW = [62, 122, 136], HIGH = [205, 255, 244];
const shade = (t: number) => `rgb(${LOW.map((a, i) => Math.round(a + (HIGH[i]! - a) * t)).join(" ")})`;
const REACH = 12; // map units: how near the pointer must be to catch a dot

/** The ranking holds the same facts, so the map is an extra way in, not the only one. */
export function WorldMap({ ranking, cities, current, over, onOver, onPick }: {
  ranking: Ranking; cities: SiteCity[]; current: string | undefined; over: string | null;
  onOver: (id: string | null) => void; onPick?: (id: string) => void;
}) {
  const scores = ranking.ranked.map((r) => r.score);
  const max = scores[0] ?? 1, min = scores.at(-1) ?? 0;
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
          {dots.map((d) => (
            <circle key={d.id} cx={d.x} cy={d.y} r={d.rank ? 2.4 : 1} className={d.rank ? "dot" : "dot out"}
              style={d.rank && { fill: shade(max === min ? 1 : (d.rank.score - min) / (max - min)) }} />
          ))}
          {shown && <circle cx={shown.x} cy={shown.y} r={4.6} className="ring" />}
        </svg>
        {shown && (
          <p className={shown.x > MAP.width * 0.68 ? "map-label left" : "map-label"} style={{ left: `${(shown.x / MAP.width) * 100}%`, top: `${(shown.y / MAP.height) * 100}%` }}>
            <strong>{shown.rank ? Math.round(shown.rank.score * 100) : "Not ranked"}</strong> {shown.name}
          </p>
        )}
      </div>
      <p className="scale">
        Score {Math.round(min * 100)}
        <span aria-hidden="true" style={{ background: `linear-gradient(to right, ${shade(0)}, ${shade(1)})` }} />
        {Math.round(max * 100)}
      </p>
    </div>
  );
}

const Land = memo(() => <path d={LAND} className="land" />);
