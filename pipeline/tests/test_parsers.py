import math

import pytest

from audit import percentile_scale
from sources.climate import bins, within_limit
from sources.english import find_city
from sources.flights import city_of, count_cities, destinations
from sources.ookla import quadkey, wmedian

HTML = """<h2>Airlines and destinations</h2><h3>Passenger</h3>
<table><tr><th>Airlines</th><th>Destinations</th></tr>
<tr><td>A</td><td><a>London–Heathrow</a>,<sup>[1]</sup> <a>London–Gatwick</a>, <a>San José (CR)</a>, <a>San Jose (CA)</a>
<b>Seasonal:</b> <a>Nice</a> <b>Seasonal charter:</b> <a>Banjul</a></td></tr>
<tr><td>B</td><td><a>Oslo</a> (begins 29 March 2027), <a>Riga</a> (ends 1 May 2027), <a>Kyiv</a> (suspended)</td></tr></table>
<h3>Cargo</h3><table><tr><th>Airlines</th><th>Destinations</th></tr><tr><td>C</td><td><a>Leipzig/Halle</a></td></tr></table>"""


def test_destinations_skip_cargo_charter_future_and_suspended():
    assert set(destinations(HTML)) == {"London–Heathrow", "London–Gatwick", "San José (CR)", "San Jose (CA)", "Nice", "Riga"}


def test_city_counted_once_and_same_names_do_not_collide():
    assert {city_of(x) for x in destinations(HTML)} == {"London", "San Jose (CR)", "San Jose (CA)", "Nice", "Riga"}


def test_page_without_tables_gives_nothing():
    assert not destinations("<p>moved</p>")


def test_spelling_variants_of_one_airport_count_once():
    # "Ashgabat" and "Aşgabat" link to the same article, one of them through a redirect.
    links = {"Ashgabat": "Ashgabat International Airport", "Aşgabat": "Asgabat Airport", "Oslo": "Oslo Airport"}
    assert len(count_cities(links, {"Asgabat Airport": "Ashgabat International Airport"})) == 2


def test_newark_is_new_york():
    links = {"Newark": "Newark Liberty International Airport", "New York–JFK": "John F. Kennedy International Airport"}
    assert count_cities(links, {}) == {"New York"}


def test_destinations_keep_the_article_each_label_links_to():
    page = """<h3>Passenger</h3><table><tr><th>Airlines</th><th>Destinations</th></tr>
    <tr><td>A</td><td><a title="Oslo Airport, Gardermoen">Oslo</a>, Riga</td></tr></table>"""
    assert destinations(page) == {"Oslo": "Oslo Airport, Gardermoen", "Riga": None}


def test_ef_city_must_match_the_whole_name():
    geo = "Cities New Santiago 501 Santiago de Queretaro 466 Bogotá 512 San Jose del Monte 590"
    assert find_city(geo, "Bogota") == 512
    assert find_city(geo, "San Jose") is None
    assert find_city(geo, "Santiago") is None


def test_temperature_bins_handle_negatives():
    assert bins([-1, 0, 1.9, 2, 22, 23.9], 1) == {"-2": 1, "0": 2, "2": 1, "22": 2}


def test_weighted_median():
    assert wmedian([(10, 1), (20, 1), (100, 5)]) == 100


def test_quadkey_matches_bing_reference():
    assert quadkey(0.1, 0.1, 1) == "1" and quadkey(-0.1, 0.1, 1) == "3" and quadkey(0.1, -0.1, 1) == "0"


def test_scaling_flips_and_clips():
    s = percentile_scale([1.0, 2.0, 3.0, None], flip=True)
    assert s[0] == pytest.approx(1) and s[2] == pytest.approx(0) and s[3] is None
    assert not any(isinstance(x, float) and math.isnan(x) for x in s if x is not None)


DAY = 86400


def test_climate_downloads_stop_at_the_free_daily_limit():
    now = 100 * DAY
    assert within_limit([now - 60] * 37, now)
    assert not within_limit([now - 60] * 38, now)


def test_climate_overuse_is_paid_back_before_starting_again():
    now = 100 * DAY
    assert not within_limit([now - 1.5 * DAY] * 100, now)  # 100 cities is more than two days' allowance
    assert within_limit([now - 2.5 * DAY] * 100, now)
