import type { NormalizedLandmark } from "@mediapipe/tasks-vision";

// Raw MediaPipe Pose connections (subset covering torso/limbs/hands) used purely
// for the diagnostic 2D overlay — draws what the model actually detected, before
// any of our 3D remapping/smoothing, so tracking issues can be isolated from
// avatar-mapping issues.
const CONNECTIONS: Array<[number, number]> = [
  [11, 12],
  [11, 13],
  [13, 15],
  [12, 14],
  [14, 16],
  [11, 23],
  [12, 24],
  [23, 24],
  [23, 25],
  [25, 27],
  [27, 29],
  [27, 31],
  [24, 26],
  [26, 28],
  [28, 30],
  [28, 32],
  [15, 17],
  [15, 19],
  [15, 21],
  [16, 18],
  [16, 20],
  [16, 22],
];

export class LandmarkOverlay {
  private readonly ctx: CanvasRenderingContext2D;

  constructor(private readonly canvas: HTMLCanvasElement) {
    const ctx = canvas.getContext("2d");
    if (!ctx) throw new Error("2D context unavailable for landmark overlay");
    this.ctx = ctx;
  }

  private syncSize(): void {
    const { clientWidth, clientHeight } = this.canvas;
    if (this.canvas.width !== clientWidth || this.canvas.height !== clientHeight) {
      this.canvas.width = clientWidth;
      this.canvas.height = clientHeight;
    }
  }

  clear(): void {
    this.syncSize();
    this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
  }

  draw(landmarks: NormalizedLandmark[]): void {
    this.clear();
    const { width, height } = this.canvas;
    // The video preview is CSS-mirrored (scaleX(-1)); mirror x here so the
    // overlay lines up with what's on screen instead of relying on a second
    // CSS transform on the canvas.
    const px = (p: NormalizedLandmark): [number, number] => [width - p.x * width, p.y * height];

    this.ctx.strokeStyle = "#35e6e0";
    this.ctx.lineWidth = 2;
    this.ctx.beginPath();
    for (const [a, b] of CONNECTIONS) {
      const la = landmarks[a];
      const lb = landmarks[b];
      if (!la || !lb || la.visibility < 0.3 || lb.visibility < 0.3) continue;
      const [ax, ay] = px(la);
      const [bx, by] = px(lb);
      this.ctx.moveTo(ax, ay);
      this.ctx.lineTo(bx, by);
    }
    this.ctx.stroke();

    this.ctx.fillStyle = "#ff2fd0";
    for (const p of landmarks) {
      if (p.visibility < 0.3) continue;
      const [x, y] = px(p);
      this.ctx.beginPath();
      this.ctx.arc(x, y, 3, 0, Math.PI * 2);
      this.ctx.fill();
    }
  }
}
