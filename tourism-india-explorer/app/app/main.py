"""India City Explorer — FastAPI + HTMX.

Server-rendered (Jinja2) browsing site: pick an Indian city, see its famous
attractions. No accounts, no database — content is static, curated at build
time (see ../tools/build_data.py) and loaded once into memory (see data.py).

Run locally:  uvicorn app.main:app --reload --port 8000
"""
from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.data import CATEGORIES, CITIES, CITIES_BY_SLUG, filter_attractions, search_cities

APP_NAME = os.environ.get("APP_NAME", "India City Explorer")
APP_TAGLINE = os.environ.get("APP_TAGLINE", "Discover India, city by city.")

BASE_DIR = Path(__file__).resolve().parent.parent
app = FastAPI(title=APP_NAME)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

# Inline SVG icons (stroke=currentColor) so the nav has no external asset deps.
_ICONS = {
    "map": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="18" height="18"><path d="M9 3 4 5v16l5-2 6 2 5-2V3l-5 2-6-2Z"/><line x1="9" y1="3" x2="9" y2="19"/><line x1="15" y1="5" x2="15" y2="21"/></svg>',
    "list": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="18" height="18"><line x1="8" y1="6" x2="21" y2="6"/><line x1="8" y1="12" x2="21" y2="12"/><line x1="8" y1="18" x2="21" y2="18"/><circle cx="3.5" cy="6" r="1.2"/><circle cx="3.5" cy="12" r="1.2"/><circle cx="3.5" cy="18" r="1.2"/></svg>',
}

NAV = [
    {"key": "explore", "label": "Explore", "href": "/", "icon": _ICONS["map"]},
    {"key": "roadmap", "label": "Roadmap", "href": "/roadmap", "icon": _ICONS["list"]},
]

# Roadmap surface — every generated app advertises what's built vs. coming.
ROADMAP = [
    {"title": "Browse cities with live search", "state": "done", "note": "Shipped in v0.1"},
    {"title": "Attraction category filter", "state": "done", "note": "Shipped in v0.1"},
    {"title": "Download-and-host images (drop Wikimedia hotlinking)", "state": "planned", "note": "Before any public deploy"},
    {"title": "More cities and attractions", "state": "planned", "note": "Ongoing content work"},
    {"title": "Saved favorites / itinerary builder", "state": "planned", "note": "V2 if traction"},
]


def ctx(request: Request, active: str, **extra):
    return {
        "request": request,
        "app_name": APP_NAME,
        "app_tagline": APP_TAGLINE,
        "nav": NAV,
        "active": active,
        **extra,
    }


@app.get("/", response_class=HTMLResponse)
def home(request: Request, q: str = ""):
    cities = search_cities(q)
    return templates.TemplateResponse(
        request, "pages/home.html", ctx(request, "explore", cities=cities, q=q, total=len(CITIES))
    )


@app.get("/partials/cities", response_class=HTMLResponse)
def cities_partial(request: Request, q: str = ""):
    cities = search_cities(q)
    return templates.TemplateResponse(request, "partials/city_grid.html", {"request": request, "cities": cities})


@app.get("/city/{slug}", response_class=HTMLResponse)
def city_detail(request: Request, slug: str):
    city = CITIES_BY_SLUG.get(slug)
    if city is None:
        return HTMLResponse("<h1>City not found</h1>", status_code=404)
    return templates.TemplateResponse(
        request,
        "pages/city_detail.html",
        ctx(request, "explore", city=city, categories=CATEGORIES, attractions=city.attractions, active_category="all"),
    )


@app.get("/partials/attractions", response_class=HTMLResponse)
def attractions_partial(request: Request, city: str, category: str = "all"):
    c = CITIES_BY_SLUG.get(city)
    if c is None:
        return HTMLResponse("", status_code=404)
    attractions = filter_attractions(c, category)
    return templates.TemplateResponse(request, "partials/attraction_grid.html", {"request": request, "attractions": attractions})


@app.get("/roadmap", response_class=HTMLResponse)
def roadmap_page(request: Request):
    return templates.TemplateResponse(request, "pages/roadmap.html", ctx(request, "roadmap", roadmap=ROADMAP))


@app.get("/healthz", response_class=PlainTextResponse)
def healthz():
    return "ok"
