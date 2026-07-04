# Ops Runbook — India City Explorer

Scoped honestly: **this build has no live deployment** (none was requested — see
docs/01-braindoc.md). This runbook covers running it locally today and what changes if it
is ever deployed.

### Health checks
- `GET /healthz` → `ok` (plain text, 200). Use this as the liveness check for any process
  supervisor or container orchestrator, present and future.
- No dependency health checks needed — there's no database or external API called at
  request time (images are pre-baked URLs, not fetched live).

### Running it
```bash
cd app
pip install -r requirements.txt   # or requirements-dev.txt to also run tests
uvicorn app.main:app --reload --port 8000
```
If it won't start: check the traceback for `ModuleNotFoundError` (dependency not
installed) or `FileNotFoundError` on `app/data/cities.json` (dataset missing — re-run
`python3 tools/build_data.py` from the project root).

### Logging
Console logs only (uvicorn's default access/error log) — appropriate for a local,
undeployed project. If this is ever deployed publicly, add structured logging and an
error tracker (e.g. Sentry) before relying on it — see docs/01-braindoc.md's DevOps
section, which already flags this as a "not yet decided" item for that scenario.

### Rollback
No live deployment exists, so there is nothing to roll back. If this changes: `git
revert` the offending commit and redeploy — the app is stateless (no database), so a
redeploy is always a clean rollback with no data migration to worry about.

### Known failure modes (local)
- **Attraction shows a placeholder instead of a photo** — expected for ~31% of
  attractions in this build's dataset snapshot, due to Wikipedia API rate-limiting during
  the batch fetch, not a bug. Re-run `tools/build_data.py` to re-attempt resolution (see
  docs/04-dev-notes.md).
- **A hotlinked image that worked at build time later 404s/429s** — possible, since images
  are hotlinked to Wikimedia rather than downloaded and hosted locally (a known, documented
  V1 tradeoff — see docs/01-braindoc.md's risks section and the Roadmap page in-app).
  Mitigation if this becomes disruptive: download the images into `app/static/img/` and
  point `cities.json` at local paths instead of hotlinking.

### If this is deployed later
The starter's `Dockerfile` is present and untouched (`app/Dockerfile`) — build and run it
on any container host (VPS, Fly, etc.):
```bash
docker build -t india-city-explorer ./app
docker run -p 8000:8000 india-city-explorer
```
Before doing this for real: switch image hosting from Wikimedia hotlinks to
locally-downloaded images (see Roadmap), and add basic error tracking + uptime
monitoring — both currently "planned, not built" per docs/01-braindoc.md.

### Go-live checklist (for future reference — not required for this build)
- [ ] Images downloaded and self-hosted (drop Wikimedia hotlinking)
- [ ] Error tracking wired up (e.g. Sentry)
- [ ] Uptime check pointed at `/healthz`
- [ ] Domain + TLS if publicly hosted
- [ ] `requirements-dev.txt`/tests run in CI before each deploy
