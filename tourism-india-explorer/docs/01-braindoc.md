# Braindoc — India City Explorer

### Summary
A static-content tourism website: a visitor searches or browses a list of major Indian
cities, picks one, and sees that city's famous attractions — photo, short description, and
category tag per attraction — with the ability to filter attractions by category. No
accounts, no live data feed, no admin backend: content is curated once and shipped with
the app.

### The problem
A traveler researching India today has to piece together "what's worth seeing in city X"
from scattered blog posts, generic travel-aggregator sites (cluttered with ads and hotel
upsells), or long Wikipedia city articles that bury the actual sights in prose. The
workaround costs 10-20 minutes of tab-switching per city to get a clean shortlist. This
product collapses that into one search-and-browse flow over a hand-curated, consistent
dataset.

### Users
**Primary user:** a trip-planner — someone deciding where to go within India or building
a day-by-day itinerary, using a laptop or phone browser, in short sessions (2-5 min per
city) over several sittings while planning a trip.
- JTBD: "show me the 4-6 things actually worth seeing in this city, at a glance."
- Success signal: they open 3+ city pages in one session and don't bounce back to a search
  engine for "top attractions in <city>".

**Anti-personas:** a travel agent needing booking/pricing integration (out of scope — no
commerce here); a local-government tourism board needing a CMS to edit content themselves
(out of scope — content is static/build-time, not admin-editable in V1).

### V1 scope
**In:**
- Browse all cities on a home page, with a live search/filter box (type to narrow the list).
- Select a city and view its attractions as photo cards (name, 1-2 line description,
  category tag).
- Filter a city's attractions by category (monument, temple, fort, nature, hill-station,
  beach, heritage, food/market, etc.).
- A curated dataset of ~18-20 major Indian tourist cities spanning multiple regions
  (north/south/east/west/northeast), 4-6 attractions each.
- Real photos where a stable source can be verified at build time; an honest CSS
  placeholder (no broken image request) where it can't.

**Out:**
- User accounts / saved trips — no persistence need identified; V2 if traction.
- Booking, pricing, or maps/directions — different product (commerce/logistics), not this
  content-browsing use case.
- Admin UI to edit city/attraction data — content changes go through a code change to the
  dataset file for V1; a CMS is only worth it once someone other than a developer needs to
  edit it.
- Live third-party data (e.g. real-time crowd levels, weather) — adds a network dependency
  and cost for no clear V1 payoff.

### Economics
- Build: ~0.5-1 engineer-day for V1 given a curated (not live-sourced) dataset of this
  size and a server-rendered stack — fits comfortably within an unstated but implicitly
  small/personal-project budget.
- Monthly infra: effectively $0 — static-ish content served by a single lightweight
  process; no database, no paid third-party APIs required for the app to run.
- Value: replaces ~10-20 min of manual research per city with a <1 min lookup; the value is
  time saved for the traveler, not revenue for the operator (no monetization in V1).

### Risks & dependencies
- **Image sourcing** — no live image API/key in scope, so every photo must be sourced and
  verified once at build time; the mitigation is per-item verification (see Dev Notes) with
  a placeholder fallback rather than a broken `<img>`.
- **Curated data accuracy** — hand-written attraction data can go stale (a monument closes,
  a fact changes); mitigated by keeping the dataset as a single reviewable file, not
  scattered across templates.
- **Framework mismatch** — the automatic stack classifier leans "frontend" (Next.js) for
  this kind of content-browsing site, but this project's tooling only ships a working
  starter for the backend/FastAPI+HTMX profile; documented and resolved in Dev Notes.

### DevOps & Deployment
- **Hosting target:** none configured for V1 (local/dev only); a VPS is the natural target
  if deployed later, since the stack is FastAPI (Python), not the classifier's suggested
  Vercel/Next.js.
- **Runtime + framework:** Python 3 + FastAPI + HTMX (see Dev Notes for why, despite the
  classifier's Next.js recommendation).
- **Database & persistence:** none — city/attraction data is a static JSON file loaded at
  process start. No backups needed since there's no writable state.
- **Secrets & config:** none required to run. No API keys — images are pre-fetched and
  baked into the static dataset at build time, not requested live.
- **Observability:** console logs only for V1; add proper error tracking (e.g. Sentry) only
  if/when this is actually deployed publicly.
- **CI/CD:** none set up for V1 — single-developer, pre-deploy project; add GitHub Actions
  if this moves toward a real deployment.
- **Rollback story:** git revert + redeploy (no live deployment exists yet to roll back).
- **Scaling envelope:** effectively unlimited for V1's traffic profile — a static-content,
  no-database app easily handles thousands of req/day on a single small instance; revisit
  only if this becomes a real public product.

### Delivery
- **Phase 1 — Core browse & detail (this build):** home page with searchable city list,
  city detail page with attraction cards and category filter, curated dataset for ~18-20
  cities. User can browse and filter cities and attractions end to end.
- **Phase 2 (not built now) — polish & scale:** more cities/attractions, saved
  favorites, possibly a lightweight CMS if content editing becomes frequent.

**Definition of done (V1):**
- Home page lists all cities and a search box filters the list live (no full page reload).
- Every city has a working detail page showing 4-6 attractions with description + category.
- Category filter on the city detail page actually narrows the shown attractions.
- No broken image requests anywhere in the shipped app.
- App runs locally and every route above returns HTTP 200 when exercised.

### Open questions
`Q: Should attraction data ever be editable by a non-developer? — decides whether a CMS
is worth building later; V1 assumes no.`
`Q: Is a specific set of cities required (e.g. only Rajasthan, or only UNESCO sites), or is
"broad, well-known coverage across India" sufficient? — V1 assumes the latter since none
was specified.`
`Q: Is public deployment wanted for this build, or is a working local app sufficient? —
V1 ships local + GitHub repo only; no hosting was requested.`

### Assumptions made
- No live data source or API key is available or wanted for V1 (explicitly confirmed:
  curated static data).
- "Famous visiting points" means physical tourist attractions/landmarks, not restaurants
  or hotels specifically (though a food/market category tag is included since it's a
  common Indian-tourism draw, e.g. a famous market or street-food area).
- A representative, well-known set of ~18-20 cities is an acceptable V1 scope rather than
  exhaustive coverage of all Indian cities/states.
- FastAPI+HTMX is used instead of the classifier's Next.js suggestion, because Next.js has
  no bundled starter in this version of the build tooling (see Dev Notes) — this is a
  tooling constraint, not a product decision.
