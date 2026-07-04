"""Static city/attraction data layer — loaded once from data/cities.json.

No database: the dataset is curated content baked in at build time (see
../tools/build_data.py), not user-writable, so an in-memory load is all V1
needs (see docs/02-intent-sow.md / docs/03-ideation-prd.md for why).
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parent / "data" / "cities.json"


@dataclass
class Attraction:
    name: str
    slug: str
    category: str
    description: str
    image: str | None = None


@dataclass
class City:
    slug: str
    name: str
    region: str
    tagline: str
    attractions: list[Attraction] = field(default_factory=list)


def _load() -> list[City]:
    raw = json.loads(DATA_PATH.read_text())
    cities = []
    for c in raw:
        attractions = [Attraction(**a) for a in c["attractions"]]
        cities.append(City(slug=c["slug"], name=c["name"], region=c["region"],
                            tagline=c["tagline"], attractions=attractions))
    return cities


CITIES: list[City] = _load()
CITIES_BY_SLUG: dict[str, City] = {c.slug: c for c in CITIES}
CATEGORIES: list[str] = sorted({a.category for c in CITIES for a in c.attractions})


def search_cities(q: str) -> list[City]:
    q = (q or "").strip().lower()
    if not q:
        return CITIES
    return [c for c in CITIES if q in c.name.lower() or q in c.region.lower()]


def filter_attractions(city: City, category: str) -> list[Attraction]:
    if not category or category == "all":
        return city.attractions
    return [a for a in city.attractions if a.category == category]
