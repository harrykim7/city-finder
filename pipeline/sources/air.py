"""PM2.5. STAND-IN: CAMS global model via Open-Meteo, because GHS-UCDB is offline until 4 Jan 2027.
Not the planned source; replace when GHS-UCDB is back."""
import json
from common import cities, fetch, row, write_tidy

URL = "https://air-quality-api.open-meteo.com/v1/air-quality"


def main():
    rows = []
    for c in cities():
        d = json.loads(fetch("cams", f"{c['id']}.json", URL, dict(
            latitude=c["lat"], longitude=c["lon"], start_date="2025-01-01", end_date="2025-12-31",
            hourly="pm2_5", domains="cams_global", timezone="UTC"), ok=lambda b: b'"pm2_5"' in b, pause=3))
        v = [x for x in d["hourly"]["pm2_5"] if x is not None]
        if len(v) < 0.95 * 8760:
            raise RuntimeError(f"{c['id']}: only {len(v)} hours")
        rows.append(row(c["id"], "pm25", round(sum(v) / len(v), 1), 2025, "city", "cams_openmeteo_standin"))
    write_tidy("air", rows)


if __name__ == "__main__":
    main()
