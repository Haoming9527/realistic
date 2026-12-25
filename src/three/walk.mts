import type { PerspectiveCamera } from 'three';

export interface WalkOptions {
  allow: (x: number, z: number, radius: number) => boolean;
  radius?: number;
  speed?: number;
  sensitivity?: number;
}

export interface WalkControls {
  reset(): void;
  setEnabled(value: boolean): void;
  update(seconds: number): number;
  dispose(): void;
}

interface Pointer {
  id: number;
  x: number;
  y: number;
  u: number;
  v: number;
}

// For an upright, unparented PerspectiveCamera in a Y-up, metre-scale scene.
// allow(x,z,radius) checks the whole footprint, including thin obstacles.
export function walk(camera: PerspectiveCamera, canvas: HTMLCanvasElement, options: WalkOptions): WalkControls;
export function walk(
  camera: PerspectiveCamera,
  canvas: HTMLCanvasElement,
  { allow, radius = 0.25, speed = 1.55, sensitivity = 0.003 }: Partial<WalkOptions> = {}
): WalkControls {
  if (typeof allow !== 'function' || ![radius, speed, sensitivity].every((v) => Number.isFinite(v) && v > 0))
    throw new Error('Supply a footprint test and positive radius, speed and sensitivity');
  if ((speed * 0.08) / radius > 100) throw new RangeError('Walking speed too high for body radius');
  const p = camera.position,
    rot = camera.rotation;
  if (!allow(p.x, p.z, radius)) throw new Error('Start the camera in walkable space');
  const saved = { position: p.clone(), quaternion: camera.quaternion.clone() };
  rot.reorder('YXZ');
  const held = new Set<string>(),
    abort = new AbortController();
  const options = { signal: abort.signal };
  const doc = canvas.ownerDocument,
    win = doc.defaultView!;
  const touch = canvas.style.touchAction;
  canvas.style.touchAction = 'none';
  let stick: Pointer | undefined,
    drag: Pointer | undefined,
    enabled = true;
  function clear() {
    held.clear();
    stick = drag = undefined;
  }
  function reset() {
    clear();
    p.copy(saved.position);
    camera.quaternion.copy(saved.quaternion);
  }
  function look(dx: number, dy: number) {
    rot.y -= dx;
    rot.x = Math.max(-1.52, Math.min(1.52, rot.x - dy));
  }
  win.addEventListener('blur', clear, options);
  doc.addEventListener('visibilitychange', clear, options);
  win.addEventListener('keydown', (e) => {
    const target: (EventTarget & { isContentEditable?: boolean; tagName?: string }) | null = e.target;
    if (
      !enabled ||
      e.defaultPrevented ||
      e.altKey ||
      e.ctrlKey ||
      e.metaKey ||
      target?.isContentEditable ||
      /^(INPUT|TEXTAREA|SELECT)$/.test(target?.tagName ?? '')
    )
      return;
    if (e.code === 'KeyR') return reset();
    if (/^(Key[WASD]|Arrow(Left|Right|Up|Down))$/.test(e.code)) {
      e.preventDefault();
      held.add(e.code);
    }
  }, options);
  win.addEventListener('keyup', (e) => held.delete(e.code), options);
  canvas.addEventListener('pointerdown', (e) => {
    if (!enabled || e.button !== 0) return;
    const rect = canvas.getBoundingClientRect();
    const left = e.pointerType === 'touch' && e.clientX - rect.left < rect.width * 0.42;
    if (left ? stick : drag) return;
    canvas.setPointerCapture(e.pointerId);
    const start = { id: e.pointerId, x: e.clientX, y: e.clientY, u: 0, v: 0 };
    if (left) stick = start;
    else drag = start;
  }, options);
  canvas.addEventListener('pointermove', (e) => {
    if (drag?.id === e.pointerId) {
      look((e.clientX - drag.x) * sensitivity, (e.clientY - drag.y) * sensitivity);
      drag.x = e.clientX;
      drag.y = e.clientY;
    }
    if (stick?.id === e.pointerId) {
      stick.u = (e.clientX - stick.x) / 56;
      stick.v = (stick.y - e.clientY) / 56;
    }
  }, options);
  for (const event of ['pointerup', 'pointercancel', 'lostpointercapture'] as const) {
    canvas.addEventListener(event, (e) => {
      if (stick?.id === e.pointerId) stick = undefined;
      if (drag?.id === e.pointerId) drag = undefined;
    }, options);
  }
  const axis = (a: string, b: string) => Number(held.has(a)) - Number(held.has(b));
  return {
    reset,
    setEnabled(value) {
      clear();
      enabled = Boolean(value);
    },
    // Feed elapsed seconds here. Drive stride or sound from actual metres returned.
    update(seconds) {
      if (!enabled || !Number.isFinite(seconds) || seconds <= 0) return 0;
      const dt = Math.min(seconds, 0.08);
      look(axis('ArrowRight', 'ArrowLeft') * dt * 1.5, axis('ArrowDown', 'ArrowUp') * dt);
      const u = axis('KeyD', 'KeyA') + (stick?.u || 0);
      const v = axis('KeyW', 'KeyS') + (stick?.v || 0);
      if (!u && !v) return 0;
      const steps = Math.max(1, Math.ceil((speed * dt) / (radius * 0.4)));
      const ds = (speed * dt) / (Math.max(1, Math.hypot(u, v)) * steps);
      const c = Math.cos(rot.y),
        s = Math.sin(rot.y);
      const dx = (c * u - s * v) * ds,
        dz = -(s * u + c * v) * ds;
      const x = p.x,
        z = p.z;
      for (let i = 0; i < steps; i++) {
        if (dx && allow(p.x + dx, p.z, radius)) p.x += dx;
        if (dz && allow(p.x, p.z + dz, radius)) p.z += dz;
      }
      return Math.hypot(p.x - x, p.z - z);
    },
    dispose() {
      abort.abort();
      clear();
      enabled = false;
      canvas.style.touchAction = touch;
    },
  };
}
