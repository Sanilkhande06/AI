"""Tests against the PRD's P0 acceptance criteria (docs/03-ideation-prd.md)."""
from __future__ import annotations

import html

from fastapi.testclient import TestClient

from app.data import CITIES
from app.main import app

client = TestClient(app)


def test_healthz():
    assert client.get("/healthz").text == "ok"


def test_home_lists_all_cities():
    r = client.get("/")
    assert r.status_code == 200
    for city in CITIES:
        assert city.name in r.text


def test_search_narrows_city_list():
    r = client.get("/partials/cities", params={"q": "jaipur"})
    assert r.status_code == 200
    assert "Jaipur" in r.text
    assert "Mumbai" not in r.text


def test_search_no_match_shows_empty_state():
    r = client.get("/partials/cities", params={"q": "zzz-not-a-real-city"})
    assert r.status_code == 200
    assert "No cities match" in r.text


def test_empty_search_returns_full_list():
    r = client.get("/partials/cities", params={"q": ""})
    assert r.status_code == 200
    for city in CITIES:
        assert city.name in r.text


def test_every_city_detail_page_loads():
    for city in CITIES:
        r = client.get(f"/city/{city.slug}")
        assert r.status_code == 200, city.slug
        body = html.unescape(r.text)  # Jinja2 autoescapes apostrophes etc. as entities
        for attraction in city.attractions:
            assert attraction.name in body


def test_unknown_city_is_404():
    r = client.get("/city/does-not-exist")
    assert r.status_code == 404


def test_category_filter_narrows_attractions():
    jaipur = next(c for c in CITIES if c.slug == "jaipur")
    r = client.get("/partials/attractions", params={"city": "jaipur", "category": "fort"})
    assert r.status_code == 200
    assert "Amber Fort" in r.text
    non_fort = [a.name for a in jaipur.attractions if a.category != "fort"]
    for name in non_fort:
        assert name not in r.text


def test_category_all_shows_every_attraction():
    jaipur = next(c for c in CITIES if c.slug == "jaipur")
    r = client.get("/partials/attractions", params={"city": "jaipur", "category": "all"})
    assert r.status_code == 200
    for a in jaipur.attractions:
        assert a.name in r.text


def test_no_broken_image_placeholder_used_when_image_missing():
    """Every attraction with image=None must render the CSS placeholder div,
    never an <img> tag with an empty/None src."""
    for city in CITIES:
        r = client.get(f"/city/{city.slug}")
        assert 'src="None"' not in r.text
        assert "src=\"\"" not in r.text


def test_roadmap_page_loads():
    r = client.get("/roadmap")
    assert r.status_code == 200
