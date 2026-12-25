import type { PerspectiveCamera } from 'three';

type Coordinates = readonly [x: number, y: number, z: number];
type Anchors = Record<string, Coordinates | null>;

export interface CameraFrame {
  frame: number;
  eye: Coordinates;
  target: Coordinates;
  up?: Coordinates;
  lens_mm: number;
  cut?: boolean;
  anchors?: Anchors;
}

export interface CameraTrack {
  sensor_width_mm: number;
  frames: readonly CameraFrame[];
  size?: readonly [width: number, height: number];
  anchors?: Anchors;
}

function hasFrames(frames: readonly CameraFrame[]): frames is readonly [CameraFrame, ...CameraFrame[]] {
  return Array.isArray(frames) && frames.length > 0;
}

// One dense projection track. Source coordinates are metres with +Z up.
export function director(
  THREE: typeof import('three'), camera: PerspectiveCamera, track: CameraTrack, fps = 24
): (seconds: number) => number {
  const {frames, sensor_width_mm: sensor} = track;
  if (!camera?.isPerspectiveCamera || !hasFrames(frames) ||
      ![fps, sensor].every(n => Number.isFinite(n) && n > 0)) {
    throw new Error('Expected a perspective camera, poses, positive sensor width and fps');
  }
  function vector(a: Coordinates) {
    if (!Array.isArray(a) || a.length !== 3 || !a.every(Number.isFinite)) {
      throw new Error('Expected three finite coordinates');
    }
    return new THREE.Vector3(a[0], a[2], -a[1]);
  }
  const poses = frames.map(({eye, target, up = [0,0,1], lens_mm, frame, cut}, i) => {
    if (!Number.isInteger(frame) || frame < 0 || frame !== frames[0].frame + i ||
        (i && cut) || !Number.isFinite(lens_mm) || lens_mm <= 0) {
      throw new Error('Supply one shot at consecutive frames with positive lens values');
    }
    const position = vector(eye), aim = vector(target), worldUp = vector(up).normalize();
    if (position.clone().sub(aim).normalize().cross(worldUp).lengthSq() < 1e-24) {
      throw new Error('Degenerate sight line or up vector');
    }
    const matrix = new THREE.Matrix4().lookAt(position, aim, worldUp);
    return {position, q: new THREE.Quaternion().setFromRotationMatrix(matrix), lens_mm};
  });
  // Time zero is the first authored pose, even when the shot starts after frame 1.
  return function seek(seconds: number) {
    if (!Number.isFinite(seconds) || !(camera.aspect > 0)) {
      throw new Error('Check elapsed seconds and camera aspect');
    }
    const t = Math.max(0, Math.min(seconds * fps, poses.length - 1));
    const i = Math.floor(t), a = poses[i], b = poses[i + 1] ?? a;
    camera.position.lerpVectors(a.position, b.position, t - i);
    camera.quaternion.slerpQuaternions(a.q, b.q, t - i);
    const lens = THREE.MathUtils.lerp(a.lens_mm, b.lens_mm, t - i);
    camera.fov = THREE.MathUtils.radToDeg(2 * Math.atan(sensor / (2 * lens * camera.aspect)));
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld();
    return frames[0].frame + t;
  };
}
