# Motion Mimic

A browser app that captures your motion from a webcam and mimics it in
real time with an animated 3D character — no external avatar files, no
server-side processing, everything runs client-side.

## How it works

- **Pose detection**: [MediaPipe Tasks-Vision](https://ai.google.dev/edge/mediapipe/solutions/vision/pose_landmarker)
  `PoseLandmarker`, running on a WebAssembly runtime (GPU-accelerated when
  available, falling back to CPU) loaded from CDN at runtime. It tracks 33
  body landmarks per frame, both as normalized 2D image coordinates and as
  metric 3D world coordinates centered near the hips.
- **Character rig**: a procedural humanoid built from Three.js
  primitives — no skeleton/skinning system. Each frame, cylindrical/box
  "bone" meshes are positioned and oriented directly between the
  corresponding pair of smoothed 3D landmarks, with fixed-radius joint
  spheres covering the seams.
- **Smoothing**: fps-independent exponential smoothing (heavier damping on
  depth/Z, the noisiest axis for monocular pose estimation), plus
  visibility-gating so low-confidence landmarks hold their last known
  position instead of snapping to noise.

## Running it

```bash
npm install
npm run dev
```

Open the printed `localhost` URL, click **Start camera**, and allow webcam
access.

## Features

- **Avatar styles** — Humanoid, Robot, or Neon, switchable live without
  restarting the camera (dropdown in the top-left HUD).
- **Tracking quality** — Fast (lite model) or Accurate (full model,
  default); applies on the next "Start camera".
- **Mirror mode** — flips the character horizontally to match a natural
  mirror-image feel.
- **Skeleton overlay** — draws the raw 2D landmarks over the webcam
  preview. Useful for diagnosing tracking issues: if the overlay looks
  wrong, it's a detection problem (lighting/framing/model quality); if the
  overlay looks right but the 3D character doesn't match, it's a mapping
  problem.

## Notes

- Requires a browser with webcam access and (ideally) WebGL2/GPU support.
- The MediaPipe WASM binary and pose model are fetched from a CDN at
  runtime, so the first load needs internet access.
