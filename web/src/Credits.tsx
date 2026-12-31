/** Credits that the data licences ask for. Shown on every page. */
export function Credits() {
  return (
    <footer className="credits">
      <p>
        Bars, pubs and clubs: © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> and{" "}
        <a href="https://docs.overturemaps.org/attribution/">Overture Maps Foundation</a>. Weather:{" "}
        <a href="https://open-meteo.com/">Open-Meteo.com</a>. Flights: <a href="https://en.wikipedia.org/">Wikipedia</a> contributors.
        Internet: Speedtest® by Ookla®. Transport and walking: <a href="https://atlas.itdp.org">ITDP</a>.
        Beaches: OpenStreetMap contributors. Mountains: <a href="https://registry.opendata.aws/terrain-tiles/">Terrain Tiles</a> from USGS, NOAA and others.
        Population: <a href="https://population.un.org/wup/">United Nations</a> and <a href="https://www.worldpop.org/">WorldPop</a>.
        Income, prices, stability, health, migration and national homicide rates: <a href="https://data.worldbank.org/">World Bank</a>.
      </p>
      <p><a href="/methods.html">Every source, licence and known limit</a></p>
    </footer>
  );
}
