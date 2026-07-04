# India City Explorer

Pick an Indian city, see its famous attractions — photo, description, and category —
with a live search on the home page and a category filter per city. Server-rendered
FastAPI + Jinja2 + HTMX, no client build step, no CDN, no database. See
`../docs/` for the full braindoc/PRD/dev-notes behind this build.

## Layout
```
app/main.py               FastAPI app — routes + HTMX partial endpoints
app/data.py                Loads app/data/cities.json into memory at startup
app/data/cities.json       The curated dataset (20 cities, ~80 attractions)
templates/base.html        Sidebar + topbar + toast shell (every page extends it)
templates/pages/           home (city search) · city_detail · roadmap
templates/partials/        HTMX response fragments (city_grid, city_card, attraction_grid, attraction_card)
static/css/app.css         Design system + the city/attraction card styles appended at the bottom
static/js/htmx.min.js      Vendored HTMX (pinned, no CDN)
Dockerfile                 Portable deploy unit (VPS / Fly) — not used in this build (no deploy requested)
../tools/build_data.py     One-time offline script that generated app/data/cities.json (see docstring)
```

## Run locally
```bash
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000   # http://localhost:8000
```

## Regenerating the dataset
`../tools/build_data.py` holds the hand-curated city/attraction content (names,
descriptions, categories) and re-resolves + re-verifies each attraction's photo URL
against Wikipedia at run time. Re-run it if Wikipedia's URLs change or you add cities:
```bash
python3 ../tools/build_data.py
```
It's rate-limited by Wikipedia's API — expect some attractions to fall back to `image:
null` (rendered as a CSS placeholder) on any given run; see `docs/04-dev-notes.md`.

## Extending
- Keep `base.html` and the design system — that's the professional baseline.
- Add nav entries in `NAV` (`app/main.py`) and a `templates/pages/<x>.html` per page.
- To add a city/attraction: add an entry to `../tools/build_data.py`'s `CITIES_SEED` and
  re-run it — don't hand-edit `app/data/cities.json` directly, it'll be overwritten.
- Keep the `/roadmap` page current so users see the road ahead.
- Use the existing classes: `.card`, `.btn`, `.badge`, `.field/.input`, `.grid`, plus the
  `.city-card`/`.attraction-card`/`.chip` classes appended at the bottom of `app.css`.
