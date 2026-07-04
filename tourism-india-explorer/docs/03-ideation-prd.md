# PRD — India City Explorer

### Name
India City Explorer

### Elevator pitch
A searchable directory of India's most famous cities and their must-see attractions.
Pick a city, see its top sights with photos, descriptions, and category filters — no
clutter, no booking upsells.

### Chosen variant
`tier_lean` (per SOW) — curated static data, single server-rendered app, no database,
no auth.

### Tech stack (one-line)
FastAPI (Python) · Jinja2 + HTMX (server-rendered, no client build step) · static JSON
dataset (no DB) · local run / VPS-ready (no deployment in this build)

### Architectural posture
Monolith, server-rendered, batch (build-time) content — not realtime, not services. Web
only (mobile-responsive via CSS, no native app). Data is read-only at runtime: it's loaded
once from a JSON file into memory at process start.

### Features

- **City list with live search** [P0]
  - what: home page lists every city; typing in a search box filters the list without a
    full page reload.
  - acceptance: (1) all cities render on load, (2) typing a substring of a city name
    narrows the visible list within one keystroke round-trip, (3) clearing the search
    restores the full list.
  - depends on: `City` entity · `GET /` · `GET /partials/cities` · home page.

- **City detail with attractions** [P0]
  - what: selecting a city shows its attractions as cards (photo/placeholder, name,
    description, category).
  - acceptance: (1) every city in the dataset has a working detail page, (2) every
    attraction shows a name and description, (3) no attraction card issues a request for
    a missing/broken image.
  - depends on: `City`, `Attraction` entities · `GET /city/{slug}` · city detail page.

- **Category filter on city detail** [P0]
  - what: a filter control narrows the shown attractions to one category (or "all").
  - acceptance: (1) selecting a category hides non-matching attraction cards without a
    full page reload, (2) "all" (default) shows every attraction for that city.
  - depends on: `Attraction.category` · `GET /partials/attractions?city=&category=` ·
    city detail page.

- **Roadmap page (from starter)** [P1]
  - what: keep the starter's `/roadmap` page as a simple "what's next" note (V2 ideas from
    the braindoc/SOW).
  - acceptance: page loads and lists the deferred-to-V2 items.
  - depends on: static content only.

### Data model summary
- **City** — one row per city: slug, name, state/region, one-line tagline. Purpose:
  identifies a place and drives the home-page list + search.
- **Attraction** — one row per attraction, belongs to a City: name, description, category,
  image URL (nullable — null means "show placeholder"). Purpose: the actual content shown
  on a city's detail page.

(Both are static — loaded from a single JSON file at startup, not a database table. No
migrations, no writes.)

### API contract summary
- `GET /` — home page (full city list + search box, server-rendered).
- `GET /partials/cities?q=` — HTMX partial: filtered city-card list, used by the search box.
- `GET /city/{slug}` — city detail page (attractions + category filter, server-rendered).
- `GET /partials/attractions?city=&category=` — HTMX partial: filtered attraction cards,
  used by the category filter.
- `GET /roadmap` — static roadmap page (from starter).
- `GET /healthz` — health check (from starter).

### NFR highlights
- **Auth:** none — fully public, read-only, no user-specific state.
- **Performance:** trivial at this scale (18-20 cities, ~100 attractions total, in-memory
  dict lookups) — no meaningful latency budget needed; p95 should be single-digit ms for
  local serving.
- **Security baseline:** no user input is persisted or executed — search/filter query
  params are only used to filter an in-memory list, never interpolated into HTML/SQL
  unescaped (Jinja2 autoescapes by default). No secrets required.
- **Resilience:** every attraction image URL is verified reachable at data-build time; any
  URL that doesn't resolve gets `image: null` and the frontend renders a CSS placeholder
  instead of a broken `<img>`.
- **i18n/observability:** not in scope for V1 — console logs only, English only.

### Open questions
- Confirmed: no CMS/admin needed for V1 (dataset is a static file, edited via code change).
- Confirmed: no live image API — images pre-verified at build time (see Dev Notes for the
  exact approach and which cities/attractions ended up with a placeholder).
- Deferred: which exact ~18-20 cities to include is a builder judgment call, not a strict
  requirement — documented in Dev Notes.

### What's NOT in V1 (deliberate)
- Accounts, saved trips, or any per-user state.
- Booking, pricing, or maps/directions integration.
- Admin UI / CMS for editing content.
- Live third-party data at runtime (images are pre-fetched, not requested live).
- Deployment/hosting — this build produces a working local app + GitHub repo only.
