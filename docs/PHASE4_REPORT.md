# Phase 4: 204 cities

Run on 31 December 2026. Status: every source is loaded for 204 cities. Climate covered 91 that day and all 204 from 1 January 2027.

## How the cities were chosen

- `pipeline/select_cities.py` takes the largest urban centres in each world region from the UN's World Urbanization Prospects 2025 (CC BY 3.0 IGO). The cap is 5 per country, 13 for the United States and 1 for Taiwan.
- Regional quotas: Africa 26, East Asia 18, South-East Asia 14, South Asia 12, Central and West Asia 22, Europe 38, Latin America 26, Northern America 18, Oceania 7.
- That gave 181 cities; 6 were dropped. Another 29 were added by hand and are marked `manual`.
- Five UN "centres" were skipped because they are dense countryside rather than one city: Luxor, Onitsha, Owerri, Tasikmalaya and Kasaï-Oriental.
- The UN splits spread-out cities by density, so Dallas and Atlanta did not make the list.

## Dropped

| City | Reason |
|---|---|
| Kyiv, Kharkiv | No scheduled flights during the war |
| Sanaa | No scheduled destinations listed for its airport |
| Taipei | No World Bank, WHO or EF figures for Taiwan |
| Pyongyang | No income, price, homicide, internet or English figures |
| Port Moresby | Four factors missing: safety, transit, walkability, English |

## Climate download

Open-Meteo's API allows 10,000 free calls a day and counts about 261 per city, so 38 cities a day. The first version of the script ran about 112 downloads in one day, three days' allowance, so the API was off limits until 2 January.

Open-Meteo also publishes the same ERA5 data as open bulk files on AWS (CC BY 4.0), with no daily limit. `sources/climate_bulk.py` reads the other 113 cities from there and derives the daily values with Open-Meteo's published formulas. All 91 cities that came from the API were read again this way to check it: both yearly counts agree to within a day. To add cities:

    cd pipeline && PYTHONPATH=. .venv/bin/python -m sources.climate_bulk && PYTHONPATH=. .venv/bin/python -m sources.climate && PYTHONPATH=. .venv/bin/python build.py --public

## Rules changed

- **Missing factors.** Clean air, which no city has yet, no longer counts towards the limit of three. Tallinn, Reykjavík and Ljubljana are at exactly three.
- **Zero nightlife.** Still fails the build, except for Riyadh, Jeddah, Dammam and Mecca, where alcohol venues are banned. They get the lowest score.
- **Old national figures.** Anything before 2016 is treated as missing. This removes safety for Bangkok, Hanoi, Tehran, Damascus and 9 others, and cost for Caracas and Maracaibo (2011).
- **Mumbai's centre** moved from the southern tip to OpenStreetMap's point, so the circle covers Bandra.

## Suspicious values

**Nightlife** (`check_nightlife.py`, against Overture Maps release 2026-12-16.0). Rank correlation 0.81. 28 cities move by a quarter of the list or more.

| Looks too high in OpenStreetMap | OSM | Overture | | Looks too low | OSM | Overture |
|---|---|---|---|---|---|---|
| Abidjan | 1,844 | 361 | | Monterrey | 55 | 998 |
| Dar es Salaam | 1,344 | 200 | | Guadalajara | 142 | 1,546 |
| Yaoundé | 1,296 | 129 | | Ho Chi Minh City | 211 | 1,922 |
| Lusaka | 666 | 175 | | Jakarta | 82 | 863 |
| Accra | 386 | 216 | | Miami | 123 | 1,139 |

Kinshasa and Brazzaville face each other across a river, so each 10 km circle counts part of the other city.

**Rapid transit exactly 0** in the ITDP Atlas for 52 cities. Some look wrong: Riyadh and Ho Chi Minh City (metros opened in late 2024), Liverpool (Merseyrail), La Paz (cable cars).

**Income by region.** Addis Ababa is 5.7 times the national average and Kinshasa 2.9 times. Moscow is 0.79 times and Novosibirsk 0.49, because the Russian regions in the table are huge federal districts.

**Homicide.** City and national figures differ a lot for Quito (7.1 against 45.7), São Paulo (5.7 against 19.3) and Monterrey (51.7, from 2018). San José, Costa Rica uses the national figure because the UNODC one covers a whole province at 35.8. 121 cities have only a national figure.

**Flights.** Kumasi 1, Ibadan 1, Port-au-Prince 3 (international routes suspended). These match their pages.

**Sunny days** are still high for hazy tropical cities (Lagos 260 days a year), as the Phase 1 audit found.

## Still missing

- Internet: Russia, Belarus, Iran and Syria (Ookla publishes nothing there).
- Transit and walkability: Geneva, Tallinn, Vilnius, Reykjavík, Ljubljana, Wellington (not in the ITDP Atlas).
- English: Bamako, Brazzaville, Lusaka, Macau, Tallinn, Reykjavík, Ljubljana (not in the EF report), and Montreal (needs a decision).
- Country score: Hong Kong and Macau (no WHO figure).

## Factors that overlap

Correlations of 0.8 or more between site factors: income and low cost −0.87, income and country 0.86, income and internet 0.83, country and internet 0.83. Phase 1 had ten such pairs before two factors were merged.

## Checked by eye

All centres were viewed on a map with their 10 km circles: http://localhost:5173/review/centres.html while the dev server runs. The airports are listed under each map.
