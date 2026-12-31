# City Finder: build plan

Working title. Hand this file to Claude Code as the brief. Work through the phases in order and **stop at each checkpoint** to report before going on.

## 1. What we are building

A free website that ranks about 200 world cities as places to live and work. The visitor sets how much each of 14 factors matters with sliders, and the ranking updates instantly.

It has four things that a plain slider ranking lacks:

1. **Dealbreakers.** Any factor can have a hard limit. Without this, great nightlife can cancel out terrible safety.
2. **Your weather, not "good" weather.** The visitor sets an ideal temperature, and the site counts the days near it.
3. **A stability check on the winner.** The site nudges the weights at random and shows how often each city still comes first.
4. **Visible data quality.** Every value shows its year, its source, and whether it describes the city, the region or the whole country.

**Not in v1:** accounts, a database, live data, visas, ads, AI-written city descriptions.

**Assumption:** the site is non-commercial. Ookla's licence and Open-Meteo's free tier both require this. Adding ads later means replacing or relicensing those sources.

## 2. Factors and data

### Money

| Slider | Measure | Source | Level | Known weakness |
|---|---|---|---|---|
| Income | Income per person in US dollars at market exchange rates | World Bank `NY.GNP.PCAP.CD`, multiplied by the region-to-country income ratio from the Aalto subnational GNI dataset (DOI 10.5281/zenodo.14056855, CC BY 4.0) | Region | Averages everyone, not a newcomer's salary |
| Cost of living | Price level of household spending | World Bank `PA.NUS.PRVT.PLI` (CC BY 4.0) | Country | Misses the gap between an expensive city and the rest of its country |

**Do not use PPP income here.** PPP already adjusts for prices, so pairing it with a cost slider would count prices twice.

### Safety and services

| Slider | Measure | Source | Level | Known weakness |
|---|---|---|---|---|
| Safety | Homicides per 100,000 | UNODC city table; national rate as fallback | City or country | Says nothing about theft or harassment; noisy at low rates |
| Stability | Political Stability score, 0–100 | World Bank `GOV_WGI_PV_SC` (CC BY 4.0) | Country | Every city in a country ties |
| Healthcare | Universal health coverage service index, 0–100 | WHO via Our World in Data | Country | Measures coverage of essential services, not waiting times, cost, or a foreigner's access |

### Climate

| Slider | Measure | Source | Level | Known weakness |
|---|---|---|---|---|
| Temperature | Days per year near the visitor's ideal | Open-Meteo historical API (ERA5, CC BY 4.0) | City | Coarse grid; coasts and hills blur |
| Sunny days | Days per year with sunshine for at least 60% of daylight | Open-Meteo `sunshine_duration` and `daylight_duration` | City | Modelled from radiation, not observed |
| Clean air | Annual PM2.5 | GHS Urban Centre Database R2024A (CC BY 4.0) | City | Modelled, not measured at street level |

### City life

| Slider | Measure | Source | Level | Known weakness |
|---|---|---|---|---|
| Public transport | Average of People Near Frequent Transport and People Near Rapid Transport | ITDP Atlas of Sustainable City Transport | City | Smaller cities may be missing |
| Walkability | Average of People Near Services, People Near Car-Free Places, and Block Density | ITDP Atlas | City | Ignores pavement quality, hills and heat |
| Nightlife | Bars, pubs and nightclubs within 10 km of the centre | OpenStreetMap via Overpass (ODbL) | City | Mapping is uneven across countries |

Rescale each ITDP component to 0–1 before averaging, because their units differ.

### Connections

| Slider | Measure | Source | Level | Known weakness |
|---|---|---|---|---|
| Internet | Median fixed and mobile speed within 10 km | Ookla open data (CC BY-NC-SA 4.0) | City | Speed only, not price or outages |
| Flights | Distinct nonstop passenger destinations from all the city's airports | Wikipedia airport destination lists (CC BY-SA), with airport locations from OurAirports | City | Edited by volunteers; ignores price and frequency |
| English | EF English Proficiency Index 2026 | EF: city score where published, otherwise country | City or country | Test takers chose to take it, so not representative |

### Rules for the awkward ones

- **English:** the EF index does not score countries where English is the main first language. List every country in our set that is missing from the report. Give a full score only to those where English is the main everyday language, and tag the value "assumed". Leave the rest missing. Montreal needs its own decision; flag it.
- **Flights:** write out the airport list for each city by hand and have it reviewed. A fixed radius fails: Narita is much further out than Haneda, and London has several airports. Count a destination city once even if several airports serve it. **Do not use the OpenFlights route table**; it is frozen at June 2014.
- **Flights parser:** a page that returns zero destinations is a parsing failure, not a city without flights. Fail the build.
- **Public transport and walkability:** if ITDP lacks a city, leave it missing. Do not fill the gap with a different measure, because the numbers would not be comparable.

### Permissions

Harry sends these before launch. Building can start without them.

| Who | What to ask | If the answer is no |
|---|---|---|
| ITDP (data@itdp.org) | The Atlas is described as open, but no named licence was found. Can we show values with credit? | Compute our own from OpenStreetMap |
| EF | Can we show published index scores with credit? | Drop the slider, or replace it with a simple "English is widely used" tag |
| Numbeo | Can we show city-level cost of living and rent? | Keep the country-level measure |

**Never scrape Numbeo or use a third-party scrape of it.** Its terms ban this. Build the cost slider so that a city-level source can replace the country-level one without changing the page.

### Links

- UNODC city homicide: `https://dataunodc.un.org/dp-intentional-homicide-city`
- National homicide fallback: `https://ourworldindata.org/grapher/homicide-rate-unodc.csv?v=1&csvType=full&useColumnShortNames=false`
- Healthcare: `https://ourworldindata.org/grapher/universal-health-coverage-index.csv?v=1&csvType=full&useColumnShortNames=false`
- ITDP Atlas: `https://itdp.org/publication/the-atlas-of-sustainable-city-transport`
- EF EPI 2026 report: `https://a.storyblok.com/f/285797/x/bef4f043ee/ef-epi-2026_en.pdf`
- OurAirports: `https://ourairports.com/data/`
- Open-Meteo: `https://open-meteo.com/en/docs/historical-weather-api`
- Ookla: `https://registry.opendata.aws/speedtest-global-performance/`
- GHS-UCDB: `https://human-settlement.emergency.copernicus.eu/ghs_ucdb_2024.php` (redirected to an outage page on 31 Dec 2026; retry, then look for another PM2.5 source)

Check each licence at the source and record it. If any URL, code or column differs from this plan, say so. Don't guess.

## 3. Scoring

### Turning raw values into 0–1

1. Take logs of skewed measures: income, homicide (`log(x + 0.5)`), nightlife count, flight destinations, internet speed, PM2.5.
2. Clip to the 5th and 95th percentile across cities.
3. Rescale to 0–1.
4. Flip cost of living, homicide and PM2.5 so that higher is always better.

Clipping stops one extreme city from squashing the rest together. Percentile ranks were the alternative, but they turn trivial gaps between similar cities into large ones.

### Combining

`score = sum(weight × value) / sum(weight)`, using only factors with data. Weights run 0–10. Show each as a percentage of the total.

- If missing factors carry more than 25% of the total weight, move the city to a "Not enough data" list.
- If all weights are zero, ask the visitor to move a slider. Never divide by zero.
- Dealbreakers use real units ("at most 5 homicides per 100,000"). Failing one removes the city from the ranking and adds it to a "Ruled out" list with the reason.
- If a dealbreaker is set on a factor and the city has no value, treat it as not enough data.

### Temperature

In the pipeline, count days by daily maximum apparent temperature in 2 °C bins, averaged per year over ten years. Ship the counts.

In the browser, the raw value is the number of days within 6 °C of the visitor's ideal (default 22 °C). Rescale across cities whenever the ideal changes. Display it plainly: "143 days a year near 22 °C".

Rain is left out on purpose, because sunny days already captures most of it.

### Stability check

Run 500 draws. In each, multiply every weight by a random number from 0.7 to 1.3 and re-rank. Report the share of draws where the city is first and where it is in the top five. Use a fixed seed so the same settings give the same answer. Run it after the slider is released, not while dragging.

This measures sensitivity to weights only. It does not cover data error, and the page must say so.

## 4. Choosing cities

- About 200 cities, by rule: the largest urban centres in each world region, with a cap per country so that China, India and the US don't fill the list.
- Add a short manual list of smaller cities that people move to, such as Zurich, Edinburgh, Lisbon, Wellington and Tallinn. Mark these as manual in the data.
- Key every city by ID, never by name. London, Ontario and London, UK must not collide. The same goes for San José, Costa Rica and San Jose, California.
- **Check every city-centre coordinate by eye.** Geocoders sometimes return a regional centre, which wipes out every "within 10 km" count.

## 5. Structure

```
pipeline/            Python: one module per source
  sources/*.py       fetch → tidy table: city_id, value, year, level, source
  build.py           join, transform, validate, write
  cities.csv         id, name, country, iso3, lat, lon, airports, manual flag
data/raw/            cached downloads (git-ignored)
web/public/data/     cities.json, sources.json
web/                 Vite + React + TypeScript
  src/lib/score.ts   pure scoring functions, no UI
docs/METHODS.md      formulas, licences, limits
```

The pipeline runs by hand on Harry's computer and commits its JSON output. The site only reads that JSON.

Every value in `cities.json` carries `raw`, `scaled`, `year`, `level` (`city`, `region`, `country` or `assumed`) and `source_id`. A missing value is `null`, never 0.

### Hosting: Cloudflare

- Deploy as a **Worker with static assets**, using the Cloudflare Vite plugin. Cloudflare's docs send new static sites to Workers rather than Pages.
- Use the `cf` command-line tool, which the docs recommend for new projects.
- Assets only: **no Worker script, no D1, no KV.** Scoring runs in the browser. Requests for static files are free and unlimited, so traffic should not cost anything.
- Set not-found handling to `single-page-application` only if the site uses client-side routes. Settings kept in the query string don't need it.
- Keep every file under 25 MiB, the per-file limit. `cities.json` should be far smaller.
- Connect the GitHub repo to Workers Builds so that a push to `main` deploys. The data pipeline must not run in that build.
- Start on the free `workers.dev` address. A custom domain can come later.
- Harry signs in to Cloudflare himself. Ask him before the first public deploy.

## 6. The page

Fourteen sliders at once is too many to face cold, so start with a quick pick: "Tap what matters most." Tapped factors start at 8 and the rest at 2. The visitor then fine-tunes. Sliders sit in five collapsible groups.

```
┌ What matters to you ─────┬ Your best match ─────────────────┐
│ Presets: Career · Night  │  1  <City>            score 78   │
│ owl · Quiet · Balanced   │  First in 61% of nearby weights  │
│                          │  ▇▇▇▇ income  ▇▇▇ transport ...  │
│ ▾ Money              24% │                                  │
│   Income    ──●────  14% │  2  <City>   74                  │
│   Cost      ─●─────  10% │  3  <City>   73                  │
│ ▾ Safety & services  28% │  ...                             │
│   Safety    ─────●─  16% │                                  │
│   [x] at most 5 /100k    │  Ruled out (31) · Not enough     │
│ ▾ Climate            20% │  data (6)                        │
│   Temperature ─●───   9% ├──────────────────────────────────┤
│     ideal 22 °C ──●──    │  map, dots coloured by score     │
│ ▸ City life          18% │                                  │
│ ▸ Connections        10% │                                  │
│ [Copy link]              │                                  │
└──────────────────────────┴──────────────────────────────────┘
```

- Clicking a city shows what built its score, with raw values, years and data-level tags.
- Two cities can be compared side by side.
- All settings live in the URL, so a ranking can be shared as a link.
- When over 40% of the total weight sits on country-level data, show a note: "Much of this ranking compares countries, not cities."
- On a phone, sliders sit in a drawer and results stay visible.
- Sliders work by keyboard and have labels. Colour is never the only signal.

## 7. Phases

### Phase 1: data audit, 20 cities

Use a deliberately awkward mix: Vancouver, Toronto, Seoul, Tokyo, Singapore, London, Berlin, Zurich, Lisbon, Istanbul, Dubai, Tbilisi, Almaty, Karachi, Mumbai, Nairobi, Lagos, Mexico City, Medellín, Buenos Aires.

Fetch every source for these cities. Write `docs/DATA_AUDIT.md` with coverage, year, level and licence per factor, plus the correlations between factors.

Cache every response and make fetching resumable. Check how Open-Meteo counts long date ranges against its daily limit, and spread requests over several days if needed.

**Checkpoint. Stop and report:**
- Any factor covering fewer than 15 of the 20 cities. Propose dropping or replacing it.
- How many cities have a real city-level homicide figure and a city-level English score.
- Any pair of factors correlated above 0.8 in either direction. Watch income, cost, healthcare, stability and internet: if they all track national wealth, five sliders are really one. Propose merging or dropping.

### Phase 2: scoring library

Write `score.ts` test-first. Required cases:

- Weights 10 and 5. City A has values 1 and 0; city B has 0.5 and 0.6. Expect A = 0.667 and B = 0.533.
- Same weights, but B's second value is missing. That is 33% of the weight, so B goes to "Not enough data".
- All weights zero returns no ranking and no error.
- Doubling every weight changes nothing.
- A failed dealbreaker removes the city whatever its score.
- With only the cost slider on, the cheapest city ranks first.
- The same seed gives the same stability result.

### Phase 3: the page, 20 cities

Quick pick, grouped sliders, ranking, breakdown, dealbreakers, ideal temperature and shareable links. Leave out the map for now. Run it locally.

**Checkpoint. Stop and show Harry.** Before he looks, he writes down his own order for ten cities he knows first-hand, on nightlife, transport, walkability and safety. Large mismatches usually mean bad data. Investigate them before touching any weights.

### Phase 4: about 200 cities

Expand the list. Validation must fail the build on duplicate IDs, out-of-range values, a zero nightlife or flight count, or a city with more than three missing factors. Cross-check nightlife against a second places dataset, such as Overture, and list cities whose rank moves a lot.

**Checkpoint. Stop and report** the cities dropped and the suspicious values.

### Phase 5: finish and launch

Map, comparison view, presets, stability check, methods page, source credits and phone layout. Credit every source in section 2. Confirm the permissions in section 2 are settled, or apply the fallback. Then deploy to Cloudflare.

**Done when** a dragged slider updates the ranking with no visible lag, a shared link reproduces the exact ranking, every number on screen can be traced to a source and year, all tests pass, and the live `workers.dev` address works on a phone.

## 8. Later ideas

- **Reverse mode:** pick a city and see what you would have to value for it to come first. Some cities can never win, which is interesting in itself.
- Visa difficulty by passport.
- Salary by occupation instead of average income.
- City-level cost of living and rent, once there is permission or an open source.
