# Phase 1 data audit: 20 cities

Run on 31 December 2026. Values are in `data/raw/tidy/` (git-ignored). Rebuild the tables below with `audit.py`.

## Decisions, 31 December 2026

Harry accepted the four proposals below. The page now has 13 sliders, one of them waiting for data:

- Public transport uses rapid transport only.
- Healthcare and stability are one factor, the average of the two 0–100 scores.
- A sunny day needs sun for 80% of daylight. The sunny values and correlations below still use 60%.
- Clean air shows "data coming soon" until GHS-UCDB is back.

## Coverage

| Factor | Cities | Level | Year | Source | Licence, as found at the source | Verdict |
|---|---|---|---|---|---|---|
| Income | 20 | 18 region, 2 country | 2025 (regional ratio 2023) | World Bank `NY.GNP.PCAP.CD` × Aalto ratio | WB: CC BY 4.0 per plan, not re-confirmed. Aalto: CC BY 4.0, confirmed | Use |
| Cost of living | 20 | country | 2025; Argentina 2021 | World Bank `PA.NUS.PRVT.PLI` | As above | Use; flag Argentina as old |
| Safety | 20 | **8 city, 12 country** | 2019–2023 | UNODC city table; OWID/UNODC national | **Problem, see below** | Use if permission is settled |
| Stability | 20 | country | 2025 | World Bank `GOV_WGI_PV_SC` | As above | Merge |
| Healthcare | 20 | country | 2023 | WHO via OWID | WHO terms allow reuse with credit but limit alterations | Merge |
| Temperature | 20 | city | 2016–2025 | Open-Meteo ERA5 | CC BY 4.0, non-commercial free tier, confirmed | Use |
| Sunny days | 20 | city | 2016–2025 | Open-Meteo ERA5 | As above | **Biased, change the threshold** |
| Clean air | 20 | city | 2025 | **Stand-in:** CAMS via Open-Meteo | As above | **Not usable; wait for GHS-UCDB** |
| Public transport | **13** | city | 2025 | ITDP Atlas | ODbL, confirmed | **Fails; use rapid transport only** |
| Walkability | 20 | city | 2025 | ITDP Atlas | ODbL, confirmed | Use |
| Nightlife | 20 | city | Dec 2026 | OpenStreetMap | ODbL, confirmed | Use with caution |
| Internet | 20 | city | 2026 Q3 | Ookla | CC BY-NC-SA 4.0, confirmed | Use |
| Flights | 20 | city | Dec 2026 | Wikipedia | CC BY-SA per plan, not re-confirmed | Use |
| English | 20 | 16 city, 4 assumed | 2026 | EF EPI 2026 | All rights reserved | Needs permission, as planned |

## Problems that need a decision

### 1. Public transport: 13 of 20, and several of the 13 are wrong

"People Near Frequent Transport" is missing for Seoul, Tbilisi, Almaty, Karachi, Mumbai, Lagos and Medellín.
Where it exists it depends on the timetable files ITDP could find. It says 0% for Zurich and Mexico City, and about 0.1–0.2% for London, Tokyo and Istanbul.
London was 16% in 2023 and 0.1% in 2025, which is a data gap and not a real change.

"People Near Rapid Transport" covers all 20. It leaves out most ordinary commuter rail, so Tokyo (18%) lands below Medellín (35%).

**Proposal:** use rapid transport only, label it "Metro, tram and rapid bus", and state the limit.

### 2. Sunny days are inflated

Open-Meteo's sunshine hours run 1.3 to 1.9 times the station normals quoted on Wikipedia (18 cities compared; none found for Singapore and Dubai).
At the planned 60% threshold London gets 209 "sunny days" a year, and Medellín gets 315.

| Measure | Rank correlation with station sunshine hours |
|---|---|
| Days with sunshine ≥ 60% of daylight (plan) | 0.71 |
| Days with sunshine ≥ 80% of daylight | 0.86 |
| Average clear sky, 2025 only | 0.68 |

**Proposal:** use 80%, and describe the result as a relative measure. Medellín and Lagos would still look too sunny.

### 3. Clean air has no usable source today

The GHS-UCDB site says it is unavailable until 4 January. The CAMS stand-in was only used to complete the audit.
It puts Zurich (20.8) above Lagos (20.4) and Istanbul (17.7), which is not credible.

**Proposal:** fetch GHS-UCDB after 4 January and rerun the audit. Do not ship CAMS.

### 4. UNODC licence

The plan assumed no licence problem here. The UN website terms allow copying for personal, non-commercial use "without any right to resell or redistribute them or to compile or create derivative works".
I found no separate, more open licence on the UNODC data portal.

**Proposal:** add UNODC to the permission list. This affects the city table, and probably the national fallback, which is also UNODC data.

## Homicide and English levels

- **Homicide:** UNODC lists 12 of the 20 cities, but only 8 have a figure from 2018 or later: Vancouver, Toronto, Berlin, Zurich, Nairobi, Mexico City, Medellín and Buenos Aires.
  Seoul (2015), Lisbon (2013), Istanbul (2012) and Tbilisi (2016) are too old, so they use the newer national rate. The 2018 cut-off is my choice.
- The city level matters: Mexico City is 8.3 per 100,000 against 24.9 nationally.
- **Check Medellín.** The UNODC counts repeat exactly in 2013/2014 (1,848) and 2018/2019 (1,112), so some years may be copied forward.
- **English:** EF's regional web pages have city scores for all 16 cities outside Canada, the UK and Singapore. The PDF alone has far fewer.
- EF does not score Canada, the UK or Singapore. All four cities are tagged "assumed" and get a full score. **Singapore is a judgement call**, and so is Montreal later.

## Correlations

Pearson, on scaled values where higher is better. "Cost" means cheapness and "safety" means few homicides. Every pair above 0.8:

| Pair | r |
|---|---|
| Income – cost | −0.93 |
| Income – healthcare | +0.90 |
| Healthcare – internet | +0.88 |
| Income – stability | +0.88 |
| Income – internet | +0.86 |
| Stability – healthcare | +0.86 |
| Stability – internet | +0.84 |
| Safety – stability | +0.84 |
| Cost – healthcare | −0.83 |
| Cost – stability | −0.82 |

The plan's worry is confirmed: income, cost, healthcare, stability and internet mostly track national wealth.
Twenty deliberately mixed cities exaggerate this, so repeat the check at 200.

**Proposal:**

- **Merge healthcare and stability** into one "Stable, well-served country" slider. Both are country-level and track each other.
- **Keep income and cost.** They pull in opposite directions, which is a real trade-off a visitor should be able to make.
- **Keep internet and safety.** Internet is measured per city. Safety is partly city-level.

That leaves 13 sliders.

## Differences from the plan

- **UNODC link is dead.** It redirects to the portal home page. The table is now at `https://data.unodc.org/datareport/hom-victim-city`.
- **Aalto DOI** now resolves to a newer record, 16410778, with data to 2023.
- **ITDP does have a named licence:** the Atlas "About" pages state ODbL. Emailing them is now a courtesy, not a blocker. Share-alike applies to a derived database.
- **ITDP has no plain download link.** The five tables were saved through the site's Download menu, so that step is manual.
- **Income** uses the World Bank's Atlas method, a three-year smoothed exchange rate, not the spot market rate.
- **Open-Meteo** counts ten years of data as about 261 calls per city. The free limit is 10,000 a day, so 200 cities needs about 6 days.
- **Internet** combines fixed and mobile with a geometric mean of the two medians. The plan did not say how to combine them.

## Smaller cautions

- **Nightlife** reflects mapping effort. Mumbai has 27 venues and Lagos 34, against 570 in Nairobi.
- **Mumbai's centre** is at the southern tip, so much of the 10 km circle is sea and Bandra falls outside. Move it or accept it before Phase 4.
- **Dubai's centre** is set to the Burj Khalifa area.
- Coordinates were reverse-geocoded, and all 20 fall in the right city. They still need Harry's look on a map.
- **Flights** counts Newark apart from New York, and a few cities twice through spelling (Zurich/Zürich is handled; Ashgabat/Aşgabat is not). Fix before Phase 4.
- **Airport lists need Harry's review.** Hamilton (Toronto), Toluca (Mexico City) and Sharjah (Dubai) are left out.

## Raw values

| City | income | cost | homicide | stability | healthcare | temperature | sunny | pm25 | pnft | pnrt | pns | pncf | blockdensity | nightlife | internet | flights | english |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vancouver-ca | 57095 | 90.16 | 2.57 | 79.8 | 92 | 117 | 239 | 13.2 | 0.54 | 0.21 | 0.67 | 0.64 | 78.95 | 237 | 230 | 113 | 700 |
| toronto-ca | 55882 | 90.16 | 2.06 | 79.8 | 92 | 101 | 255 | 10.6 | 0.56 | 0.16 | 0.74 | 0.61 | 74.06 | 575 | 294 | 195 | 700 |
| seoul-kr | 40670 | 61.87 | 0.48 | 81.68 | 88 | 98.3 | 280 | 29.7 | – | 0.45 | 0.74 | 0.53 | 62.03 | 1899 | 334 | 168 | 555 |
| tokyo-jp | 43872 | 69.05 | 0.23 | 87.66 | 86 | 117 | 259 | 26.9 | 0 | 0.18 | 0.86 | 0.63 | 111 | 5275 | 188 | 158 | 482 |
| singapore-sg | 81760 | 78.31 | 0.07 | 88.99 | 88 | 0.2 | 296 | 17.4 | 0.28 | 0.66 | 0.81 | 0.93 | 68.62 | 535 | 386 | 171 | 700 |
| london-gb | 98192 | 92.37 | 1.12 | 70.68 | 88 | 118 | 209 | 9.6 | 0 | 0.38 | 0.88 | 0.75 | 60.27 | 3142 | 208 | 415 | 700 |
| berlin-de | 63145 | 81.23 | 1.28 | 69.26 | 87 | 120 | 221 | 12.6 | 0.71 | 0.61 | 0.87 | 0.84 | 93.78 | 1793 | 192 | 153 | 619 |
| zurich-ch | 129763 | 128 | 0.92 | 85.22 | 87 | 120 | 261 | 20.8 | 0 | 0.67 | 0.86 | 0.92 | 101 | 391 | 300 | 219 | 620 |
| lisbon-pt | 37086 | 64.94 | 0.72 | 77.91 | 83 | 215 | 330 | 9 | 0.44 | 0.22 | 0.86 | 0.74 | 78.92 | 546 | 314 | 152 | 616 |
| istanbul-tr | 28314 | 44.97 | 3.23 | 50.17 | 77 | 128 | 304 | 17.7 | 0 | 0.39 | 0.85 | 0.42 | 95.58 | 417 | 270 | 364 | 501 |
| dubai-ae | 56770 | 68.81 | 0.69 | 80.07 | 84 | 81.7 | 360 | 41.5 | 0.25 | 0.1 | 0.3 | 0.47 | 78.91 | 108 | 359 | 289 | 503 |
| tbilisi-ge | 11513 | 39.66 | 2.03 | 56.93 | 71 | 107 | 297 | 13.3 | – | 0.4 | 0.85 | 0.72 | 82.13 | 330 | 109 | 58 | 553 |
| almaty-kz | 17130 | 36.63 | 2.55 | 62.02 | 83 | 120 | 302 | 23.8 | – | 0.13 | 0.65 | 0.47 | 55.64 | 152 | 158 | 91 | 467 |
| karachi-pk | 1295 | 23.4 | 4.33 | 31.43 | 56 | 76.7 | 353 | 29.2 | – | 0 | 0.7 | 0.15 | 120 | 35 | 40.5 | 36 | 503 |
| mumbai-in | 3659 | 22.45 | 2.82 | 54.96 | 69 | 3.3 | 308 | 34.9 | – | 0.14 | 0.68 | 0.32 | 46.4 | 27 | 114 | 135 | 557 |
| nairobi-ke | 4072 | 34.79 | 4.28 | 46 | 57 | 300 | 334 | 15 | 0.02 | 0 | 0.65 | 0.22 | 35 | 570 | 60.7 | 79 | 589 |
| lagos-ng | 2681 | 20.95 | 15.75 | 35.14 | 47 | 0.8 | 308 | 20.4 | – | 0.02 | 0.13 | 0.04 | 35.22 | 34 | 54.1 | 51 | 588 |
| mexico-city-mx | 15242 | 58.79 | 8.31 | 54.95 | 79 | 304 | 338 | 28.5 | 0 | 0.28 | 0.56 | 0.32 | 74.6 | 406 | 104 | 116 | 433 |
| medellin-co | 8671 | 41.09 | 27.83 | 48.91 | 82 | 45.7 | 315 | 14.7 | – | 0.35 | 0.83 | 0.58 | 75.61 | 239 | 179 | 63 | 508 |
| buenos-aires-ar | 14526 | 45.25 | 2.89 | 68.45 | 80 | 173 | 301 | 8.9 | 0.74 | 0.16 | 0.82 | 0.23 | 70.45 | 589 | 236 | 94 | 593 |
