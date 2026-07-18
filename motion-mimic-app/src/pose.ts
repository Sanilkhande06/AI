import {
  FilesetResolver,
  PoseLandmarker,
  type NormalizedLandmark,
} from "@mediapipe/tasks-vision";

// MediaPipe's tasks-vision WASM build + a pose model asset, both loaded from CDN
// at runtime. The WASM binary is what actually runs the pose model in-browser.
const WASM_BASE = "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.17/wasm";

export type ModelQuality = "fast" | "accurate";

const MODEL_URLS: Record<ModelQuality, string> = {
  // Smaller/faster, lower landmark accuracy (esp. depth).
  fast: "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task",
  // ~3x the params of "lite" — noticeably steadier landmarks, still real-time on WASM/GPU for one person.
  accurate:
    "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/1/pose_landmarker_full.task",
};

export interface PoseFrame {
  /** Normalized 2D landmarks (0..1 in video space), 33 points. */
  landmarks: NormalizedLandmark[];
  /** Metric 3D landmarks centered near the hips, in meters. 33 points. */
  worldLandmarks: NormalizedLandmark[];
}

export type PoseFrameCallback = (frame: PoseFrame | null, fps: number) => void;

export class PoseTracker {
  private landmarker: PoseLandmarker | null = null;
  private stream: MediaStream | null = null;
  private rafId: number | null = null;
  private lastVideoTime = -1;
  private frameTimes: number[] = [];

  constructor(private readonly video: HTMLVideoElement) {}

  async init(quality: ModelQuality, onStatus?: (msg: string) => void): Promise<void> {
    onStatus?.("Loading pose model (WASM)...");
    const vision = await FilesetResolver.forVisionTasks(WASM_BASE);
    const modelAssetPath = MODEL_URLS[quality];

    try {
      this.landmarker = await PoseLandmarker.createFromOptions(vision, {
        baseOptions: { modelAssetPath, delegate: "GPU" },
        runningMode: "VIDEO",
        numPoses: 1,
        minPoseDetectionConfidence: 0.5,
        minPosePresenceConfidence: 0.5,
        minTrackingConfidence: 0.5,
      });
      onStatus?.("Model loaded (GPU).");
    } catch (err) {
      console.warn("GPU delegate failed, falling back to CPU:", err);
      onStatus?.("GPU unavailable, retrying on CPU...");
      this.landmarker = await PoseLandmarker.createFromOptions(vision, {
        baseOptions: { modelAssetPath, delegate: "CPU" },
        runningMode: "VIDEO",
        numPoses: 1,
        minPoseDetectionConfidence: 0.5,
        minPosePresenceConfidence: 0.5,
        minTrackingConfidence: 0.5,
      });
      onStatus?.("Model loaded (CPU).");
    }
  }

  async startCamera(): Promise<void> {
    this.stream = await navigator.mediaDevices.getUserMedia({
      video: {
        width: { ideal: 1280 },
        height: { ideal: 720 },
        facingMode: "user",
        frameRate: { ideal: 30 },
      },
      audio: false,
    });
    this.video.srcObject = this.stream;
    await new Promise<void>((resolve) => {
      this.video.onloadeddata = () => resolve();
    });
    await this.video.play();
  }

  stopCamera(): void {
    if (this.rafId !== null) {
      cancelAnimationFrame(this.rafId);
      this.rafId = null;
    }
    this.stream?.getTracks().forEach((track) => track.stop());
    this.stream = null;
    this.video.srcObject = null;
    this.lastVideoTime = -1;
  }

  startLoop(onFrame: PoseFrameCallback): void {
    const loop = () => {
      this.rafId = requestAnimationFrame(loop);
      if (!this.landmarker || this.video.readyState < 2) return;
      if (this.video.currentTime === this.lastVideoTime) return;
      this.lastVideoTime = this.video.currentTime;

      const t0 = performance.now();
      const result = this.landmarker.detectForVideo(this.video, t0);
      const fps = this.trackFps(t0);

      const landmarks = result.landmarks?.[0];
      const worldLandmarks = result.worldLandmarks?.[0];
      if (landmarks && worldLandmarks) {
        onFrame({ landmarks, worldLandmarks }, fps);
      } else {
        onFrame(null, fps);
      }
    };
    this.rafId = requestAnimationFrame(loop);
  }

  private trackFps(now: number): number {
    this.frameTimes.push(now);
    const cutoff = now - 1000;
    while (this.frameTimes.length && this.frameTimes[0] < cutoff) {
      this.frameTimes.shift();
    }
    return this.frameTimes.length;
  }

  dispose(): void {
    this.stopCamera();
    this.landmarker?.close();
    this.landmarker = null;
  }
}
