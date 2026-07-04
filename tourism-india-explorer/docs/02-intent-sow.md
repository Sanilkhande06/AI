# Intent — Statement of Work — India City Explorer

### Domain
Travel content / destination discovery (curated editorial, not booking/commerce).
Dynamics: content is evergreen (a fort doesn't change often), the value is curation
quality over quantity, and users compare across cities before committing to detail — so
the city list itself is a first-class surface, not just a menu.

### Executive summary
A single-purpose browsing site: search/pick an Indian city, see its top attractions with
photo, description, and category, filterable by category. No accounts, no commerce, no
live data — a fast, ad-free alternative to piecing together blog posts and aggregator
sites per city.

### In scope (V1)
- User can type into a search box on the home page and the city list filters live.
- User can open any listed city and see 4-6 attractions as cards.
- Each attraction card shows a photo (or an honest placeholder), a 1-2 line description,
  and a category tag.
- User can filter a city's attractions by category.
- ~18-20 cities across multiple regions of India, curated once at build time.

### Out of scope (V1, deliberate)
- Booking/pricing/maps — different product surface (logistics/commerce), not discovery.
- User accounts or saved trips — no persistence requirement identified for V1.
- Admin CMS for editing content — single-developer project, dataset file is the CMS for now.
- Live third-party data APIs at runtime — avoids a network dependency/cost for a
  static-content use case.

### Why these boundaries
The product's value is a clean, fast browse experience over well-chosen content — not
breadth of features. Every excluded item (accounts, booking, live APIs) adds
infrastructure and failure modes without strengthening the core "show me what's worth
seeing here" job.

### Who benefits
Primary: a trip-planner researching Indian cities · benefit: faster shortlist per city ·
notices it by not tab-switching back to a search engine.

### Magnitude estimate
Replaces an estimated 10-20 minutes of manual research per city with under a minute of
browsing — needs validation with real users, but the mechanism (pre-curated vs.
search-and-assemble) is sound regardless of exact minutes saved.

### 3-year outlook / defensibility
This is a small, low-defensibility content project by design — the "moat" is curation
quality and freshness, not technology. It stays useful as long as someone keeps the
dataset current; it becomes stale, not obsolete, if neglected. Verdict: **green** — ship
as scoped; this is a right-sized V1 for a demo/personal project, not a venture bet.

### Dependencies
- **Data:** hand-curated by the builder (this pipeline), no external data owner.
- **Images:** Wikipedia/Wikimedia public content, fetched and verified once at build time
  — not a runtime dependency, so the deployed app has no image-provider outage risk.
- **Regulatory:** none — public factual/editorial content about public landmarks.
- **Distribution:** none set up for V1 (no public deployment requested).

### Implementation variants

**Variant 1 — Lean (chosen for this build):** curated JSON dataset, server-rendered
FastAPI+HTMX, no database, no auth, ~0.5-1 day of work, effectively $0/month to run.
Tradeoff: content updates require a code change; fine at this scale (18-20 cities).

**Variant 2 — Recommended (V2 candidate):** same stack, add a lightweight admin/CMS
(e.g. a simple authenticated edit form backed by SQLite) once content-editing frequency
justifies it, plus a proper image pipeline (download-and-host instead of hotlink) for
resilience. ~1 additional week.

**Variant 3 — Hardened (only if this becomes a real public product):** Next.js frontend
+ headless CMS + CDN-hosted images + analytics, deployed on Vercel. Justified only if
traffic/content volume grows well past a personal-project scale.

**Recommended variant for this build: Lean** — matches the stated scope (static curated
content, no accounts, no live data) with the least moving parts.

### Open questions / risks
- Confirmed assumption: no CMS needed for V1 — revisit if content changes become frequent.
- Confirmed assumption: hotlinked, build-time-verified images are acceptable for V1;
  revisit (download-and-host) before any public/production deployment, since hotlinking
  depends on Wikimedia continuing to serve those exact URLs.
- No public deployment requested for this build — repo + local run only.
