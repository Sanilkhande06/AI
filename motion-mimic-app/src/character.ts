import * as THREE from "three";
import type { NormalizedLandmark } from "@mediapipe/tasks-vision";

// MediaPipe Pose landmark indices we use. Full list: https://ai.google.dev/edge/mediapipe/solutions/vision/pose_landmarker
const L = {
  NOSE: 0,
  L_SHOULDER: 11,
  R_SHOULDER: 12,
  L_ELBOW: 13,
  R_ELBOW: 14,
  L_WRIST: 15,
  R_WRIST: 16,
  L_HIP: 23,
  R_HIP: 24,
  L_KNEE: 25,
  R_KNEE: 26,
  L_ANKLE: 27,
  R_ANKLE: 28,
  L_FOOT: 31,
  R_FOOT: 32,
} as const;

/** Landmarks that get a joint mesh drawn at their position (seam cover + readability). */
const JOINT_INDICES = [
  L.L_SHOULDER,
  L.R_SHOULDER,
  L.L_ELBOW,
  L.R_ELBOW,
  L.L_WRIST,
  L.R_WRIST,
  L.L_HIP,
  L.R_HIP,
  L.L_KNEE,
  L.R_KNEE,
  L.L_ANKLE,
  L.R_ANKLE,
];

const UP = new THREE.Vector3(0, 1, 0);
const MIN_BONE_LENGTH = 0.02;

// Exponential-smoothing time constants (seconds). Larger = smoother but laggier.
// X/Y (screen-plane position) is fairly reliable from MediaPipe; Z (depth) is
// the noisiest signal from a single camera, so it gets heavier damping.
const XY_TAU = 0.06;
const Z_TAU = 0.18;

// Below this visibility score we hold the last known position instead of
// snapping to what is likely a noisy/occluded estimate.
const VISIBILITY_THRESHOLD = 0.4;

export type AvatarStyle = "humanoid" | "robot" | "neon";

interface Theme {
  boneShape: "cylinder" | "box";
  torsoColor: number;
  limbColor: number;
  headColor: number;
  jointColor: number;
  material: (color: number) => THREE.Material;
  jointGeometry: (radius: number) => THREE.BufferGeometry;
  headGeometry: () => THREE.BufferGeometry;
  radiusScale: number;
}

const THEMES: Record<AvatarStyle, Theme> = {
  humanoid: {
    boneShape: "cylinder",
    torsoColor: 0x4f7cff,
    limbColor: 0x6fe3c8,
    headColor: 0xffd166,
    jointColor: 0x8fa6ff,
    material: (color) => new THREE.MeshStandardMaterial({ color, roughness: 0.55, metalness: 0.1 }),
    jointGeometry: (radius) => new THREE.SphereGeometry(radius, 14, 12),
    headGeometry: () => new THREE.SphereGeometry(0.14, 20, 16),
    radiusScale: 1,
  },
  robot: {
    boneShape: "box",
    torsoColor: 0x8891a0,
    limbColor: 0x5b6577,
    headColor: 0x6b7688,
    jointColor: 0x35e6e0,
    material: (color) => new THREE.MeshStandardMaterial({ color, roughness: 0.35, metalness: 0.85 }),
    jointGeometry: (radius) => new THREE.OctahedronGeometry(radius * 1.15, 0),
    headGeometry: () => new THREE.BoxGeometry(0.26, 0.24, 0.24, 2, 2, 2),
    radiusScale: 0.85,
  },
  neon: {
    boneShape: "cylinder",
    torsoColor: 0xff2fd0,
    limbColor: 0x2fe8ff,
    headColor: 0xfff23f,
    jointColor: 0xffffff,
    material: (color) =>
      new THREE.MeshStandardMaterial({
        color,
        emissive: color,
        emissiveIntensity: 1.6,
        roughness: 0.9,
        toneMapped: false,
      }),
    jointGeometry: (radius) => new THREE.SphereGeometry(radius * 1.1, 12, 10),
    headGeometry: () => new THREE.IcosahedronGeometry(0.13, 1),
    radiusScale: 0.55,
  },
};

/**
 * A rigid shaft rendered between two live 3D points. Uses a fixed-cross-section
 * geometry (cylinder/box) so a Y-only scale stretches length without distorting
 * the cross-section — unlike a capsule, whose rounded caps would squash into
 * ellipsoids under non-uniform scaling.
 */
class Bone {
  readonly mesh: THREE.Mesh;

  constructor(geometry: THREE.BufferGeometry, material: THREE.Material) {
    this.mesh = new THREE.Mesh(geometry, material);
    this.mesh.castShadow = true;
  }

  update(start: THREE.Vector3, end: THREE.Vector3): void {
    const dir = new THREE.Vector3().subVectors(end, start);
    const length = Math.max(dir.length(), MIN_BONE_LENGTH);
    dir.normalize();

    this.mesh.position.copy(start).addScaledVector(dir, length / 2);
    this.mesh.scale.set(1, length, 1);
    this.mesh.quaternion.setFromUnitVectors(UP, dir);
  }
}

type PointRef = number | (() => THREE.Vector3 | null);

interface BoneSpec {
  bone: Bone;
  a: PointRef;
  b: PointRef;
  radius: number;
}

export class CharacterRig {
  readonly group = new THREE.Group();
  private readonly head: THREE.Mesh;
  private readonly boneSpecs: BoneSpec[] = [];
  private readonly joints: Array<{ index: number; mesh: THREE.Mesh }> = [];
  private readonly smoothed = new Map<number, THREE.Vector3>();
  private readonly disposables: Array<THREE.BufferGeometry | THREE.Material> = [];
  private lastUpdateAt: number | null = null;
  private visible = false;

  constructor(readonly style: AvatarStyle = "humanoid") {
    const theme = THEMES[style];
    const torsoMat = theme.material(theme.torsoColor);
    const limbMat = theme.material(theme.limbColor);
    const jointMat = theme.material(theme.jointColor);
    const headMat = theme.material(theme.headColor);
    this.disposables.push(torsoMat, limbMat, jointMat, headMat);

    const makeShaftGeometry = (radius: number): THREE.BufferGeometry => {
      const r = radius * theme.radiusScale;
      const geometry =
        theme.boneShape === "box"
          ? new THREE.BoxGeometry(r * 1.7, 1, r * 1.7)
          : new THREE.CylinderGeometry(r, r, 1, 10);
      this.disposables.push(geometry);
      return geometry;
    };

    const makeBone = (radius: number, material: THREE.Material): Bone =>
      new Bone(makeShaftGeometry(radius), material);

    const midShoulder = () => this.midpoint(L.L_SHOULDER, L.R_SHOULDER);
    const midHip = () => this.midpoint(L.L_HIP, L.R_HIP);

    const neckTop = () => {
      const shoulder = midShoulder();
      const nose = this.smoothed.get(L.NOSE);
      if (!shoulder || !nose) return null;
      return shoulder.clone().lerp(nose, 0.7);
    };

    this.boneSpecs = [
      { bone: makeBone(0.16, torsoMat), a: midShoulder, b: midHip, radius: 0.16 },
      { bone: makeBone(0.045, torsoMat), a: midShoulder, b: neckTop, radius: 0.045 },
      { bone: makeBone(0.06, torsoMat), a: L.L_SHOULDER, b: L.R_SHOULDER, radius: 0.06 },
      { bone: makeBone(0.07, torsoMat), a: L.L_HIP, b: L.R_HIP, radius: 0.07 },
      { bone: makeBone(0.055, limbMat), a: L.L_SHOULDER, b: L.L_ELBOW, radius: 0.055 },
      { bone: makeBone(0.045, limbMat), a: L.L_ELBOW, b: L.L_WRIST, radius: 0.045 },
      { bone: makeBone(0.055, limbMat), a: L.R_SHOULDER, b: L.R_ELBOW, radius: 0.055 },
      { bone: makeBone(0.045, limbMat), a: L.R_ELBOW, b: L.R_WRIST, radius: 0.045 },
      { bone: makeBone(0.075, limbMat), a: L.L_HIP, b: L.L_KNEE, radius: 0.075 },
      { bone: makeBone(0.06, limbMat), a: L.L_KNEE, b: L.L_ANKLE, radius: 0.06 },
      { bone: makeBone(0.075, limbMat), a: L.R_HIP, b: L.R_KNEE, radius: 0.075 },
      { bone: makeBone(0.06, limbMat), a: L.R_KNEE, b: L.R_ANKLE, radius: 0.06 },
      { bone: makeBone(0.04, limbMat), a: L.L_ANKLE, b: L.L_FOOT, radius: 0.04 },
      { bone: makeBone(0.04, limbMat), a: L.R_ANKLE, b: L.R_FOOT, radius: 0.04 },
    ];
    for (const spec of this.boneSpecs) this.group.add(spec.bone.mesh);

    for (const index of JOINT_INDICES) {
      const spec = this.boneSpecs.find((s) => s.a === index || s.b === index);
      const radius = (spec?.radius ?? 0.05) * theme.radiusScale;
      const geometry = theme.jointGeometry(radius);
      this.disposables.push(geometry);
      const mesh = new THREE.Mesh(geometry, jointMat);
      mesh.castShadow = true;
      this.group.add(mesh);
      this.joints.push({ index, mesh });
    }

    const headGeometry = theme.headGeometry();
    this.disposables.push(headGeometry);
    this.head = new THREE.Mesh(headGeometry, headMat);
    this.head.castShadow = true;
    this.group.add(this.head);

    this.setVisible(false);
  }

  setVisible(visible: boolean): void {
    this.visible = visible;
    this.group.visible = visible;
  }

  /** Feed a new frame of world landmarks (meters, hip-centered) from PoseLandmarker. */
  update(worldLandmarks: NormalizedLandmark[], mirror: boolean): void {
    if (!this.visible) this.setVisible(true);

    const now = performance.now();
    const dt = this.lastUpdateAt === null ? 1 / 30 : (now - this.lastUpdateAt) / 1000;
    this.lastUpdateAt = now;
    const xyAlpha = 1 - Math.exp(-dt / XY_TAU);
    const zAlpha = 1 - Math.exp(-dt / Z_TAU);

    for (const idx of Object.values(L)) {
      const raw = worldLandmarks[idx];
      if (!raw) continue;
      if (raw.visibility < VISIBILITY_THRESHOLD && this.smoothed.has(idx)) {
        // Low-confidence read (likely occluded/off-frame): hold last known position
        // instead of snapping toward noise.
        continue;
      }

      const x = (mirror ? -1 : 1) * raw.x;
      const y = -raw.y; // MediaPipe world landmarks use image-style Y-down
      const z = -raw.z;

      const prev = this.smoothed.get(idx);
      if (prev) {
        prev.x += (x - prev.x) * xyAlpha;
        prev.y += (y - prev.y) * xyAlpha;
        prev.z += (z - prev.z) * zAlpha;
      } else {
        this.smoothed.set(idx, new THREE.Vector3(x, y, z));
      }
    }

    for (const spec of this.boneSpecs) {
      const start = this.resolve(spec.a);
      const end = this.resolve(spec.b);
      if (start && end) spec.bone.update(start, end);
    }

    for (const joint of this.joints) {
      const p = this.smoothed.get(joint.index);
      if (p) joint.mesh.position.copy(p);
    }

    const nose = this.smoothed.get(L.NOSE);
    const midShoulder = this.midpoint(L.L_SHOULDER, L.R_SHOULDER);
    if (nose && midShoulder) {
      const headPos = midShoulder.clone().lerp(nose, 1.15);
      this.head.position.copy(headPos);
    }
  }

  dispose(): void {
    for (const d of this.disposables) d.dispose();
  }

  private resolve(ref: PointRef): THREE.Vector3 | null {
    if (typeof ref === "function") return ref();
    return this.smoothed.get(ref) ?? null;
  }

  private midpoint(a: number, b: number): THREE.Vector3 | null {
    const pa = this.smoothed.get(a);
    const pb = this.smoothed.get(b);
    if (!pa || !pb) return null;
    return pa.clone().add(pb).multiplyScalar(0.5);
  }
}
