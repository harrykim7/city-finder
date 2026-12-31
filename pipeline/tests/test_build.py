import copy

import pytest

from audit import load
from build import FACTORS, NEEDS_PERMISSION, build, validate, waiting


@pytest.fixture(scope="module")
def doc():
    return build(*load(), partial=True)


def get(doc, cid):
    return next(c for c in doc["cities"] if c["id"] == cid)["values"]


def test_every_city_has_every_factor_and_the_required_fields(doc):
    assert len(doc["cities"]) >= 20
    for c in doc["cities"]:
        assert set(c["values"]) == {f["id"] for f in FACTORS}
        for v in c["values"].values():
            assert v is None or {"raw", "scaled", "year", "level", "source_id"} <= set(v)


def test_years_read_as_years(doc):
    years = {y for c in doc["cities"] for v in c["values"].values() if v for y in v["year"].replace(", ", "-").split("-")}
    assert all(len(y) == 4 and y.isdigit() for y in years), years


def test_clean_air_is_missing_not_zero_until_ghs_returns(doc):
    assert all(c["values"]["air"] is None for c in doc["cities"])


def test_healthcare_and_stability_are_merged_as_their_average(doc):
    v = get(doc, "tokyo-jp")["country"]
    assert v["raw"] == pytest.approx((87.6616954 + 86) / 2, abs=0.05)
    assert v["level"] == "country"


def test_transit_uses_rapid_transport_only(doc):
    assert get(doc, "tokyo-jp")["transit"]["raw"] == pytest.approx(18.4, abs=0.1)


def test_cheaper_and_safer_score_higher(doc):
    cost, safety = ({c["id"]: c["values"][f] for c in doc["cities"] if c["values"][f]} for f in ("cost", "safety"))
    assert cost["cairo-eg"]["raw"] < cost["zurich-ch"]["raw"] and cost["cairo-eg"]["scaled"] > cost["zurich-ch"]["scaled"]
    assert safety["tokyo-jp"]["raw"] < safety["medellin-co"]["raw"] and safety["tokyo-jp"]["scaled"] > safety["medellin-co"]["scaled"]


def test_assumed_english_gets_full_score_without_moving_the_scale(doc):
    v = get(doc, "london-gb")["english"]
    assert (v["scaled"], v["level"]) == (1, "assumed")
    published = [c["values"]["english"] for c in doc["cities"] if c["values"]["english"] and c["values"]["english"]["level"] != "assumed"]
    assert max(v["scaled"] for v in published) == 1  # the top published score still reaches the top


def test_temperature_ships_bins(doc):
    c = next(c for c in doc["cities"] if c["id"] == "tokyo-jp")
    assert sum(c["temperature_bins"].values()) == pytest.approx(365.3, abs=1)


def test_cities_waiting_for_climate_are_left_out_only_when_asked():
    df, raw = load()
    raw = raw.copy()
    raw.loc["tokyo-jp", "temperature"] = float("nan")
    assert "tokyo-jp" in waiting(raw)
    assert "tokyo-jp" not in {c["id"] for c in build(df, raw, partial=True)["cities"]}
    with pytest.raises(ValueError, match="no climate data yet"):
        build(df, raw)


def test_a_checked_zero_scores_lowest_instead_of_failing():
    df, raw = load()
    raw = raw.copy()
    raw.loc["riyadh-sa", ["nightlife", "temperature"]] = 0, 100
    d = build(df, raw, partial=True)
    v = next(c for c in d["cities"] if c["id"] == "riyadh-sa")["values"]["nightlife"]
    assert (v["raw"], v["scaled"]) == (0, 0)
    validate(d)


def test_nightlife_is_the_geometric_mean_of_the_two_maps():
    df, raw = load()
    raw = raw.copy()
    raw.loc["tokyo-jp", ["nightlife", "nightlife_overture"]] = 100, 900
    v = get(build(df, raw, partial=True), "tokyo-jp")["nightlife"]
    assert v["raw"] == 300
    assert v["source_id"] == "osm_overpass+overture_places"
    assert "100" in v["detail"] and "900" in v["detail"]


def test_national_homicide_rates_come_from_the_openly_licensed_copy(doc):
    assert get(doc, "tokyo-jp")["safety"]["source_id"] == "wb_homicide"


def test_public_build_leaves_out_everything_that_still_needs_permission():
    d = build(*load(), partial=True, public=True)
    validate(d)
    assert d["publishable"] and not build(*load(), partial=True)["publishable"]
    used = {s for c in d["cities"] for v in c["values"].values() if v for s in v["source_id"].split("+")}
    assert not used & NEEDS_PERMISSION
    assert all(c["values"]["english"] is None for c in d["cities"])  # assumed scores go too
    mexico = get(d, "mexico-city-mx")["safety"]
    assert (mexico["level"], mexico["source_id"]) == ("country", "wb_homicide")
    assert mexico["raw"] == pytest.approx(24.86, abs=0.01)


def test_a_factor_nobody_has_is_not_counted_as_missing(doc):
    three = copy.deepcopy(doc)
    three["cities"][0]["values"].update(cost=None, income=None, safety=None, country={"raw": 50, "scaled": 0.5, "year": "2025",
                                        "level": "country", "source_id": "wb_wgi_pv"})
    for k in ("transit", "walk", "size", "lively", "mountains", "beaches", "diversity", "nightlife", "internet", "flights", "english"):
        assert three["cities"][0]["values"][k] is not None
    validate(three)


def test_montreal_english_is_left_missing_for_harry_to_decide():
    df, raw = load()
    assert df[(df.city_id == "montreal-ca") & (df.factor == "english")].value.isna().all()


def test_city_ids_are_unique_and_ascii():
    from common import cities
    ids = [c["id"] for c in cities()]
    assert len(ids) == len(set(ids)) and all(i.replace("-", "").isalpha() and i.isascii() for i in ids)


def test_nearer_mountains_and_beaches_score_higher(doc):
    m, b = ({c["id"]: c["values"][f] for c in doc["cities"]} for f in ("mountains", "beaches"))
    assert m["vancouver-ca"]["scaled"] > m["berlin-de"]["scaled"]
    assert b["cape-town-za"]["scaled"] > b["zurich-ch"]["scaled"]
    assert b["zurich-ch"]["raw"] == 200  # none within the distance searched


def test_lively_averages_people_and_places(doc):
    v = get(doc, "tokyo-jp")["lively"]
    assert 0 <= v["raw"] <= 100 and v["source_id"] == "worldpop+overture_places"
    assert "people" in v["detail"] and "places" in v["detail"]
    assert v["scaled"] > get(doc, "calgary-ca" if any(c["id"] == "calgary-ca" for c in doc["cities"]) else "abidjan-ci")["lively"]["scaled"]


def test_size_is_the_population_in_people(doc):
    v = get(doc, "tokyo-jp")["size"]
    assert v["raw"] == pytest.approx(33_413_000, rel=0.01)
    assert get(doc, "zurich-ch")["size"]["raw"] == pytest.approx(690_000, rel=0.01)


def test_extreme_days_add_sweltering_and_freezing_ones(doc):
    hk, ulaanbaatar, lisbon = (get(doc, i)["extremes"] for i in ("hong-kong-hk", "ulaanbaatar-mn", "lisbon-pt"))
    assert hk["raw"] == pytest.approx(166.4, abs=0.5) and hk["detail"] == "166 too hot, 0 too cold"
    assert ulaanbaatar["raw"] == pytest.approx(157, abs=0.5)
    assert lisbon["scaled"] > hk["scaled"] and lisbon["scaled"] > ulaanbaatar["scaled"]


def test_diversity_is_national(doc):
    v = get(doc, "toronto-ca")["diversity"]
    assert (v["raw"], v["level"]) == (22.2, "country")


def test_valid_document_passes(doc):
    validate(doc)


@pytest.mark.parametrize("breakage, message", [
    (lambda d: d["cities"].append(d["cities"][0]), "duplicate"),
    (lambda d: d["cities"][0]["values"]["nightlife"].update(raw=0), "zero"),
    (lambda d: d["cities"][0]["values"]["flights"].update(raw=0), "zero"),
    (lambda d: d["cities"][0]["values"]["internet"].update(scaled=1.2), "scaled"),
    (lambda d: d["cities"][0]["values"]["safety"].update(raw=900), "out of range"),
    (lambda d: d["cities"][0]["values"]["cost"].update(source_id="nope"), "source"),
    (lambda d: d["cities"][0]["values"].update(cost=None, income=None, safety=None, flights=None), "missing"),
])
def test_validation_fails_the_build(doc, breakage, message):
    bad = copy.deepcopy(doc)
    breakage(bad)
    with pytest.raises(ValueError, match=message):
        validate(bad)
