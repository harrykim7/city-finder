import "@fontsource-variable/instrument-sans/wdth.css";
import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { Credits } from "./Credits";
import { loadData, type SiteData } from "./data";
import { GROUPS, LEVEL_TEXT } from "./factors";
import { LIMITS } from "./limits";
import "./styles.css";
import { Header } from "./ui";

const CONTENTS = ["How a score is made", "Your temperature", "Your city size", "How firm the winner is", "Which cities are included", "Every factor", "Every source and licence"];
const anchor = (title: string) => title.toLowerCase().replaceAll(" ", "-");

function Methods() {
  const [data, setData] = useState<SiteData | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => { loadData().then(setData, () => setFailed(true)); }, []);
  return (
    <>
      <Header><a className="btn" href="/">Rank cities</a></Header>
      <div className="methods">
      <nav className="contents" aria-label="On this page">
        {CONTENTS.map((t) => <a key={t} href={`#${anchor(t)}`}>{t}</a>)}
      </nav>
      <main>
        <h1>Methods and sources</h1>
        <p>City Finder ranks cities by the weights you choose. It has no opinion of its own about which city is best. This page explains the sums, lists every source, and says what the numbers can’t tell you.</p>

        <h2 id="how-a-score-is-made">How a score is made</h2>
        <ul>
          <li>Each factor is turned into a value from 0 to 1, where higher is always better. The bottom 5% of cities get 0 and the top 5% get 1, so one extreme city can’t squash the rest together.</li>
          <li>Income, homicides, nightlife, flights, internet speed, fine particles, distances and the share born abroad are put on a log scale first. For example, going from 10 bars to 20 counts as much as going from 1,000 to 2,000.</li>
          <li>The score is the average of those values, weighted by your sliders, out of 100. A score compares cities with each other. It is not a mark out of 100 for the city.</li>
          <li>If a city has no value for a factor, that factor is left out of its score. If the gaps carry more than 25% of your weight, the city moves to “Not enough data”.</li>
          <li>A “must be” limit removes a city whatever its score. A city with no value for that factor can’t be checked, so it also moves to “Not enough data”.</li>
        </ul>

        <h2 id="your-temperature">Your temperature</h2>
        <p>We count the days in 2016 to 2025 by how warm the hottest part of the day felt, then show how many a year fall within 6 °C of the ideal you set.</p>
        <p>That alone treats a mildly warm day and a dangerous one the same, so “Few extreme days” counts the days that feel 32 °C or hotter, or stay below 0 °C. You can move both limits. “Feels like” includes humidity and wind. The Balanced preset gives this factor double weight, because it covers both heat and cold.</p>
        <p>We don’t score by Köppen climate type. It sorts places by monthly temperature and rain, not by humidity or comfort, so it puts sticky Hong Kong in the same main group as London.</p>

        <h2 id="your-city-size">Your city size</h2>
        <p>A city of the size you prefer gets full marks. One ten times bigger or smaller gets none, and the rest fall in between.</p>

        <h2 id="how-firm-the-winner-is">How firm the winner is</h2>
        <p>The site multiplies each of your weights by a random number from 0.7 to 1.3 and ranks the cities again, 500 times. “First in 61% of nearby weights” means the city still came first in 61% of those tries. This tests your weights only. It does not test for errors in the data.</p>

        <h2 id="which-cities-are-included">Which cities are included</h2>
        <p>The largest urban centres in each world region by the UN’s World Urbanization Prospects 2025 (CC BY 3.0 IGO), with a limit of five per country, or 13 for the United States. We added 29 smaller cities that people often move to. Kyiv, Kharkiv and Sanaa are left out because they have no scheduled flights. Taipei, Pyongyang and Port Moresby are left out because too many of their figures don’t exist.</p>
        {data && <p>{data.cities.length} cities are on the site today.</p>}

        <h2 id="every-factor">Every factor</h2>
        {failed && <p role="alert">The source list didn’t load. Reload the page to try again.</p>}
        {data && <FactorTable data={data} />}

        <h2 id="every-source-and-licence">Every source and licence</h2>
        {data && <SourceTable data={data} />}
        <p>The adjustments are ours, not the publishers’: scaling, averaging and joining regional figures to national ones. Each column of the data keeps its own source’s licence, so check that licence before you reuse it. City Finder is non-commercial, because some of these licences require it.</p>
        <p>Internet speeds: Speedtest® by Ookla® Global Fixed and Mobile Network Performance Maps, analysed by us for the third quarter of 2026. Map outline: Natural Earth.</p>
      </main>
      </div>
      <div className="methods-credits"><Credits /></div>
    </>
  );
}

function FactorTable({ data }: { data: SiteData }) {
  return (
    <div className="scroll">
      <table>
        <thead><tr><th scope="col">Factor</th><th scope="col">What it measures</th><th scope="col">Data used</th><th scope="col">What to watch for</th></tr></thead>
        <tbody>
          {GROUPS.flatMap((g) => g.factors.map((f) => {
            const vs = data.cities.flatMap((c) => c.values[f.id] ?? []);
            const years = vs.flatMap((v) => v.year.match(/\d{4}/g) ?? []).sort();
            const levels = (Object.keys(LEVEL_TEXT) as (keyof typeof LEVEL_TEXT)[])
              .map((l) => [LEVEL_TEXT[l], vs.filter((v) => v.level === l).length] as const).filter(([, n]) => n > 0);
            const sources = [...new Set(vs.flatMap((v) => v.source_id.split("+")))];
            return (
              <tr key={f.id}>
                <th scope="row">{f.label}</th>
                <td>{f.measure}</td>
                <td>{vs.length === 0 ? "None yet" : <>
                  {sources.map((s) => data.sources[s]?.name).join(", ")}
                  <small> {years[0] === years.at(-1) ? years[0] : `${years[0]} to ${years.at(-1)}`}. {levels.map(([l, n]) => `${l}: ${n}`).join(", ")}</small>
                </>}</td>
                <td>{LIMITS[f.id]}</td>
              </tr>
            );
          }))}
        </tbody>
      </table>
    </div>
  );
}

function SourceTable({ data }: { data: SiteData }) {
  return (
    <div className="scroll">
      <table>
        <thead><tr><th scope="col">Source</th><th scope="col">Licence</th></tr></thead>
        <tbody>
          {Object.entries(data.sources).map(([id, s]) => (
            <tr key={id}><th scope="row"><a href={s.url}>{s.name}</a></th><td>{s.licence}</td></tr>
          ))}
        </tbody>
      </table>
      <p>All data was collected on or shortly before {new Date(`${data.retrieved}T00:00`).toLocaleDateString("en-GB", { dateStyle: "long" })}.</p>
    </div>
  );
}

createRoot(document.getElementById("root")!).render(<StrictMode><Methods /></StrictMode>);
