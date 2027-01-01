"""The bulk route must give what Open-Meteo's own API gives. Needs the raw data."""
import json

import numpy as np
import pytest

from common import RAW, cities
from sources.climate_bulk import apparent, daily, sunshine, terrain_cell

API, BULK = RAW / "openmeteo", RAW / "openmeteo_bulk"


def test_apparent_temperature_falls_with_wind_and_rises_with_humidity():
    calm, windy, humid = (float(apparent(30.0, d, w, 0.0)) for d, w in ((15.0, 1.0), (15.0, 8.0), (25.0, 1.0)))
    assert windy < calm < humid


def test_sunshine_is_a_full_hour_at_clear_noon_and_zero_at_night():
    noon = np.array([1750507200])  # 21 June 2025, 12:00 UTC
    assert sunshine(np.array([700.0]), noon, 40.0, 0.0)[0] == pytest.approx(3600)
    assert sunshine(np.array([0.0]), noon, 40.0, 0.0)[0] == 0
    assert sunshine(np.array([20.0]), noon, 40.0, 0.0)[0] == 0  # overcast


def test_a_missing_hour_makes_the_day_missing_not_zero():
    x = np.ones(48)
    x[5] = np.nan
    got = daily(x, np.sum)
    assert np.isnan(got[0]) and got[1] == 24


def test_the_grid_cell_moves_off_the_sea_to_the_nearest_land():
    h = np.full((3, 3), -999.0)
    h[1, 2] = 12.0
    lats, lons = np.array([-0.25, 0, 0.25]), np.array([-0.25, 0, 0.25])
    assert terrain_cell(h, lats, lons, 0.0, 0.05, 10.0) == (1, 2)


def test_bulk_scores_match_the_api_for_every_city_that_has_both():
    from sources.climate import summary
    both = [c["id"] for c in cities() if (API / f"{c['id']}.json").exists() and (BULK / f"{c['id']}.json").exists()]
    assert len(both) >= 50
    for cid in both:
        a, b = (summary(cid, json.loads((d / f"{cid}.json").read_bytes())["daily"]) for d in (API, BULK))
        assert abs(a["temperature"] - b["temperature"]) <= 1, cid  # days a year
        assert abs(a["sunny"] - b["sunny"]) <= 1, cid
