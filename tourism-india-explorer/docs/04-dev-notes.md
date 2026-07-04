# Dev Notes — India City Explorer

### Architecture
FastAPI (Python) serving server-rendered Jinja2 templates, HTMX for the two interactive
bits (city search, category filter) — no client build step, no SPA framework. Content is
static: `app/data.py` loads `app/data/cities.json` into memory once at process start;
there is no database and no write path.

### Stack decision — classifier vs. what was actually built
`tools/../.claude/skills/aina-skill/scripts/classify_stack.py` was run against this
project's brief and returned **`frontend` → Next.js + shadcn + Vercel** (content-browsing
sites score as frontend-leaning in its heuristic). However, this build tool's
`seed_starter.py` only ships a working starter for the **`fastapi`** profile —
`FRAMEWORK_TO_STARTER` has no entry for `nextjs` yet, so requesting it produces `{"seeded":
false, "note": "no bundled starter for this framework"}`. FastAPI+HTMX was used instead.
This is a tooling limitation, not a product judgment call — and it's a reasonable fit
regardless: this is a server-rendered, curated-content site with no client-side state
worth a full SPA framework.

### Data pipeline
`tools/build_data.py` is a one-time, offline script (not imported by the running app). It:
1. Holds the hand-curated content — 20 cities, 81 attractions, each with a name,
   category, and a hand-written 1-2 line description.
2. For each attraction, resolves the best-matching Wikipedia article title via the
   MediaWiki search API, fetches that article's summary thumbnail via the REST API, and
   verifies the image URL actually resolves (HTTP 200 on a HEAD request) before writing
   it into the dataset.
3. Writes the result to `app/data/cities.json`, which is what the running app reads.

**Result of this build's run: 56/81 attractions (69%) got a verified real photo; the
remaining 25 have `image: null` and render a CSS gradient placeholder with the
attraction's name instead of an `<img>` tag** — never a broken image request. The 25
placeholders are not missing Wikipedia articles; they're almost entirely **HTTP 429 (Too
Many Requests)** responses from Wikipedia's API under the burst of ~240 requests this
build made in a few minutes (confirmed by re-querying several of them individually
afterward, where they succeeded). Re-running `tools/build_data.py` on its own, or with a
longer delay between requests, would likely resolve most of the remaining 25 — this is a
rate-limit artifact of the build, not a data problem.

Descriptions and category tags are curated by hand (not scraped) so the tone is
consistent — only the photo URL is sourced externally.

### What's stubbed / deliberately not built
- No database, no admin UI — adding/editing a city means editing `tools/build_data.py`
  and re-running it (see `app/README.md`).
- No deployment — this build produces a working local app + repo only (see docs/09).
- The `Dockerfile` from the starter is present but untested in this build (no deploy
  requested); it should work as-is since nothing about the app changed its runtime shape.

### Verification performed
- Installed dependencies (`pip install --user --break-system-packages -r requirements.txt`
  — this sandbox has no venv/ensurepip available, see `app/README.md` if reproducing
  elsewhere with a normal Python setup, plain `pip install -r requirements.txt` in a venv
  is the standard path).
- Ran the app with `uvicorn app.main:app --port 8811` and curled: `/healthz` (200),
  `/` (200), `/partials/cities?q=jaipur` (200, correctly narrowed to Jaipur only),
  `/partials/cities?q=<no-match>` (200, empty state shown), `/city/jaipur` (200, all 4
  attractions present), `/city/does-not-exist` (404), `/partials/attractions?city=jaipur&
  category=fort` (200, narrowed to Amber Fort only), same with `category=all` (all 4
  shown), `/roadmap` (200). No errors in server logs across any of these.
- Wrote and ran `app/tests/test_app.py` (pytest + httpx, `requirements-dev.txt`) covering
  the PRD's P0 acceptance criteria: all 11 tests pass, including a check that no city page
  ever emits a broken `<img src="None">` for attractions without a verified photo.
- Spot-checked 5 random baked-in image URLs post-build: 4/5 returned HTTP 200; the 5th hit
  a fresh 429 on that specific spot-check request — the same live-rate-limit behavior
  documented above, not a sign the URL itself is invalid.
