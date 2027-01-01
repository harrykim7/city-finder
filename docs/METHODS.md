# Methods

The visitor's version is `web/methods.html`. This one adds what a maintainer needs.

## Scoring

1. Take logs of skewed values: income, nightlife, flights, internet, PM2.5, distances, share born abroad, and homicide as `log(x + 0.5)`.
2. Clip to the 5th and 95th percentile across all cities that have a value, then rescale to 0–1.
3. Flip cost, homicide and PM2.5, so higher is always better.
4. `score = sum(weight × value) / sum(weight)` over the factors that have data.

- Missing factors carrying more than 25% of the weight move a city to "Not enough data". So does a limit on a factor with no value.
- Failing a limit moves a city to "Ruled out". A value equal to the limit passes.
- Ties go to the better raw value on the heaviest factor, then the next heaviest.
- Both temperature factors are recounted and rescaled in the browser each time the ideal or a limit changes. City size is scored there too: 1 at the preferred population, falling to 0 at ten times bigger or smaller. Everything else is scaled in `pipeline/build.py`.
- Stability check: 500 draws, each weight × a random number from 0.7 to 1.3, fixed seed. It tests weights, not data error.

## Factors

| Factor | Value | Source |
|---|---|---|
| Income | GNI per person (Atlas method) × regional ratio | World Bank `NY.GNP.PCAP.CD`; Aalto subnational GNI |
| Low cost of living | Price level of household spending, US = 100 | World Bank `PA.NUS.PRVT.PLI` |
| Safety | Homicides per 100,000: city figure from 2018 or later, otherwise national | UNODC city table; World Bank `VC.IHR.PSRC.P5` |
| Stable, well-served country | Average of political stability and health coverage | World Bank `GOV_WGI_PV_SC` and `SH_UHC_SCI` |
| Your temperature | Days a year within 6 °C of the ideal, by daily maximum apparent temperature, 2016–2025 | Open-Meteo (ERA5), through its API or its open data on AWS |
| Few extreme days | Days a year whose maximum apparent temperature is 32 °C or more, or below 0 °C (visitor can set 26 to 40 and −20 to 14). One factor, because a separate cold factor gives every tropical city full marks. Balanced doubles its weight | Open-Meteo (ERA5) |
| Sunny days | Days with sunshine for 80% of daylight, 2016–2025 | Open-Meteo (ERA5) |
| Clean air | PM2.5, not loaded yet | GHS-UCDB |
| Metro, tram and rapid bus | People Near Rapid Transport | ITDP Atlas |
| Walkability | Average of People Near Services, People Near Car-Free Places and Block Density, each scaled 0–1 | ITDP Atlas |
| Nightlife | `sqrt(OpenStreetMap count × Overture count)` within 10 km | OpenStreetMap; Overture places 2026-12-16.0 |
| Fast internet | Geometric mean of fixed and mobile median download speed | Ookla 2026 Q3 |
| Direct flights | Distinct nonstop destination cities from the airports in `city_list.txt` | Wikipedia |
| English | City score, otherwise country score; full marks where English is the main everyday language | EF EPI 2026 |
| Near mountains | km to the nearest ground at least 500 m above the centre, cut off at 200 | Terrain Tiles on AWS, zoom 8 |
| Near beaches | km to the nearest beach at least 300 m long on the sea or a lake of about 15,000 km² or more, cut off at 200 | OpenStreetMap through Overture 2026-12-16.0; Natural Earth coastline |
| City size | Population of the whole urban centre, 2025 | UN World Urbanization Prospects 2025 |
| Lively streets | People living within 5 km (two thirds) and places to eat, shop or go out within 5 km (one third), each on a log scale and scaled 0–1 | WorldPop R2025A 1 km grid; Overture places 2026-12-16.0 |
| International population | Share of the country's residents born abroad, 2024 | World Bank `SM.POP.TOTL.ZS` (UN data) |

Distances use a log scale: `log(km + 5)`.

National figures from before 2016 count as missing. Licences are in `SOURCES` in `pipeline/build.py` and are shown on the site.

## Changes since Phase 4

- Nightlife averages two datasets on a log scale. A checked zero in OpenStreetMap (four Saudi cities) stays zero.
- National homicide and health coverage now come from the World Bank's CC BY 4.0 copies. The health figures match the old source for every city. The homicide figures match except for Russia and Romania, where the World Bank's copy is one to three years older.

## Building

    cd pipeline
    PYTHONPATH=. .venv/bin/python build.py            # full build, fails if any city lacks climate data
    PYTHONPATH=. .venv/bin/python build.py --partial  # leaves those cities out
    PYTHONPATH=. .venv/bin/python build.py --public   # leaves out sources that still need permission

Combine `--partial --public` if needed. **Anything put online must be built with `--public`** until UNODC and EF agree. The web build checks this and stops if the data is not publishable.

## Going online

Static files only, on Cloudflare Workers. From `web/`:

    npx cf deploy --dry-run   # checks everything, publishes nothing
    npx cf auth login         # Harry signs in
    npx cf deploy             # publishes
