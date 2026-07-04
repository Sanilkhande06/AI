# India City Explorer

Pick an Indian city, see its famous attractions — photo, description, category — with
live search and category filtering. Built with the `aina-skill` pipeline.

- **Docs (the full document set):** [`docs/`](docs/) — braindoc, SOW, PRD, dev notes,
  marketing, ops runbook.
- **Code:** [`app/`](app/) — FastAPI + HTMX, no database, no build step. See
  [`app/README.md`](app/README.md) to run it locally.
- **Dataset build tool:** [`tools/build_data.py`](tools/build_data.py) — regenerates
  `app/app/data/cities.json` with hand-curated content and Wikipedia-verified photos.

## Quickstart
```bash
cd app
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
Then open http://localhost:8000.

## Status
No public deployment — this build is local + repo only, per the original request (see
`docs/01-braindoc.md`). See `docs/09-ops-runbook.md` for what changes if that's revisited.
