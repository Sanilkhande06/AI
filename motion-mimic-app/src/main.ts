import { PoseTracker, type ModelQuality } from "./pose";
import { CharacterRig, type AvatarStyle } from "./character";
import { Scene3D } from "./scene";
import { LandmarkOverlay } from "./overlay";

const video = document.getElementById("webcam-video") as HTMLVideoElement;
const canvas = document.getElementById("scene-canvas") as HTMLCanvasElement;
const overlayCanvas = document.getElementById("landmark-overlay") as HTMLCanvasElement;
const startBtn = document.getElementById("start-btn") as HTMLButtonElement;
const mirrorToggle = document.getElementById("mirror-toggle") as HTMLInputElement;
const overlayToggle = document.getElementById("overlay-toggle") as HTMLInputElement;
const avatarSelect = document.getElementById("avatar-select") as HTMLSelectElement;
const qualitySelect = document.getElementById("quality-select") as HTMLSelectElement;
const statusEl = document.getElementById("status") as HTMLDivElement;

const scene3d = new Scene3D(canvas);
const landmarkOverlay = new LandmarkOverlay(overlayCanvas);

let character = new CharacterRig(avatarSelect.value as AvatarStyle);
scene3d.scene.add(character.group);

const tracker = new PoseTracker(video);
let running = false;

function setStatus(html: string): void {
  statusEl.innerHTML = html;
}

function swapAvatar(style: AvatarStyle): void {
  scene3d.scene.remove(character.group);
  character.dispose();
  character = new CharacterRig(style);
  scene3d.scene.add(character.group);
}

avatarSelect.addEventListener("change", () => {
  swapAvatar(avatarSelect.value as AvatarStyle);
});

overlayToggle.addEventListener("change", () => {
  overlayCanvas.classList.toggle("visible", overlayToggle.checked);
  if (!overlayToggle.checked) landmarkOverlay.clear();
});

async function start(): Promise<void> {
  startBtn.disabled = true;
  qualitySelect.disabled = true;
  try {
    setStatus("Requesting camera access...");
    await tracker.startCamera();

    setStatus("Loading pose model (WASM)...");
    await tracker.init(qualitySelect.value as ModelQuality, (msg) => setStatus(msg));

    running = true;
    startBtn.textContent = "Stop camera";
    startBtn.disabled = false;

    let lastPoseSeenAt = 0;
    tracker.startLoop((frame, fps) => {
      const now = performance.now();
      if (frame) {
        lastPoseSeenAt = now;
        character.update(frame.worldLandmarks, mirrorToggle.checked);
        if (overlayToggle.checked) landmarkOverlay.draw(frame.landmarks);
      } else if (overlayToggle.checked) {
        landmarkOverlay.clear();
      }
      const lost = now - lastPoseSeenAt > 800;
      if (lost) character.setVisible(false);

      setStatus(
        `<span class="fps">${fps} fps</span><br>` +
          (lost ? '<span class="warn">No person detected</span>' : "Tracking pose"),
      );
    });
  } catch (err) {
    console.error(err);
    setStatus(
      `<span class="warn">Failed to start: ${err instanceof Error ? err.message : String(err)}</span>`,
    );
    startBtn.disabled = false;
    qualitySelect.disabled = false;
    running = false;
  }
}

function stop(): void {
  tracker.stopCamera();
  character.setVisible(false);
  landmarkOverlay.clear();
  running = false;
  startBtn.textContent = "Start camera";
  qualitySelect.disabled = false;
  setStatus("Camera stopped.");
}

startBtn.addEventListener("click", () => {
  if (running) {
    stop();
  } else {
    void start();
  }
});

function animate(): void {
  requestAnimationFrame(animate);
  scene3d.render();
}
animate();
