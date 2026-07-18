# AI

A collection of AI-built projects, one per subfolder.

## Projects

- [`tourism-india-explorer/`](tourism-india-explorer/) — **India City Explorer**: pick an
  Indian city, browse its famous attractions (photo, description, category) with live
  search and category filtering. FastAPI + HTMX, no database. Built end-to-end (docs +
  code) via the `aina-skill` pipeline. See its own README for setup and the full document
  set (braindoc, SOW, PRD, dev notes, marketing, ops runbook).
- [`motion-mimic-app/`](motion-mimic-app/) — **Motion Mimic**: captures your motion from
  a webcam (MediaPipe PoseLandmarker, WASM-accelerated) and mimics it in real time with
  an animated 3D character (Three.js, procedural rig, no external avatar assets).
  Vite + TypeScript, runs entirely client-side.

## Adding a new project

Each project gets its own top-level folder with its own README — keep project-specific
setup instructions and docs there, not here. This file just indexes what exists.
