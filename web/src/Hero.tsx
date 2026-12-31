import type { SiteCity } from "./data";
import type { Ranking, Stability } from "./lib/score";
import { WorldMap } from "./WorldMap";

/** The answer, on the map. */
export function Hero({ ranking, cities, noWeights, stable, over, onOver, onOpen, onCompare }: {
  ranking: Ranking; cities: SiteCity[]; noWeights: boolean; stable: Stability | null; over: string | null;
  onOver: (id: string | null) => void; onOpen: (id: string) => void; onCompare: (id: string) => void;
}) {
  const first = noWeights ? undefined : ranking.ranked[0];
  const city = cities.find((c) => c.id === first?.id);
  const share = first && stable?.[first.id]?.first;
  return (
    <section className="hero" aria-labelledby="hero-title">
      <div className="hero-text">
        {first && city ? (
          <>
            <p>Your best match</p>
            <h1 id="hero-title" className={city.name.length > 11 ? "long" : undefined}>{city.name}</h1>
            <p className="hero-score"><strong><span className="sr-only">Score </span>{Math.round(first.score * 100)}</strong>
              <span>{city.country !== city.name && <>{city.country}<br /></>}{share === undefined ? "Checking how firm this is…" : `First in ${Math.round(share * 100)}% of nearby weights`}</span></p>
            <div className="hero-do">
              <button type="button" className="btn bright" onClick={() => onOpen(city.id)}>See why</button>
              <button type="button" className="btn dark" onClick={() => onCompare(city.id)}>Compare</button>
            </div>
          </>
        ) : (
          <>
            <h1 id="hero-title" className="long">No match yet</h1>
            <p>{noWeights ? "Every slider is at zero. Move one to rank the cities." : "No city passes every limit you set. Loosen or remove one."}</p>
          </>
        )}
      </div>
      <WorldMap ranking={ranking} cities={cities} current={city?.id} over={over} onOver={onOver} onPick={onOpen} />
    </section>
  );
}
