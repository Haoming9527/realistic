import type {
  ColorRepresentation, DataTexture, DirectionalLight, Euler, Mesh, MeshBasicMaterial,
  MeshStandardMaterial, PlaneGeometry, Scene, Vector3, WebGLRenderer,
} from 'three';

type Three = typeof import('three');
type Pair = readonly [number, number];
type Triple = readonly [number, number, number];

// Dependency-free scene components. Supply the same THREE namespace as the renderer.
// Linear HDR values are relative to the camera exposure. World units are metres.
const clamp = (v: number) => Math.min(1, Math.max(0, v));
const mix = (a: number, b: number, t: number) => a + (b - a) * t;
const smooth = (a: number, b: number, v: number) => {
  const t = clamp((v - a) / (b - a));
  return t * t * (3 - 2 * t);
};
function tuple(values: unknown, length: number) {
  return Array.isArray(values) && values.length === length && values.every(Number.isFinite);
}
const tau = Math.PI * 2;

// Periodic value noise. Wrap the lattice, including the two neighbours of each edge.
function field(seed: number) {
  function corner(x: number, y: number) {
    let h = Math.imul(x, 73856093) ^ Math.imul(y, 19349663) ^ Math.imul(seed, 83492791);
    h = Math.imul(h ^ (h >>> 16), 0x7feb352d);
    h = Math.imul(h ^ (h >>> 15), 0x846ca68b);
    return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
  }
  return function noise(u: number, v: number, n: number, m = n) {
    const x = u * n,
      y = v * m,
      i = Math.floor(x),
      j = Math.floor(y);
    const a = ((i % n) + n) % n,
      b = (a + 1) % n,
      c = ((j % m) + m) % m,
      d = (c + 1) % m;
    const tx = smooth(0, 1, x - i),
      ty = smooth(0, 1, y - j);
    return mix(mix(corner(a, c), corner(b, c), tx), mix(corner(a, d), corner(b, d), tx), ty);
  };
}

export type LightingLook = 'morning' | 'overcast' | 'dusk' | 'interior';
type Sky = readonly [
  zenith: number, horizon: number, ground: number, key: number, direction: Triple,
  sunPower: number, skyPower: number, haze: number, exposure: number,
];

const skies: Record<LightingLook, Sky> = {
  morning: [0x739ac9, 0xffe2b5, 0x6d6253, 0xffce91, [-1, 0.53, 0.32], 3.8, 1.05, 0.008, 1],
  overcast: [0xa3b4c6, 0xe2e4e5, 0x737274, 0xfff7e7, [-0.7, 0.95, 0.25], 1.1, 1.45, 0.014, 1.1],
  dusk: [0x344f80, 0xffae76, 0x5d4951, 0xff9554, [1, 0.24, -0.6], 2.9, 0.9, 0.011, 1.18],
  interior: [0x544c43, 0x776452, 0x463833, 0xffd4a3, [-1, 0.58, 0.25], 4.25, 0.82, 0.004, 1.18],
};

export interface LightSceneOptions {
  look?: LightingLook;
  radius?: number;
  target?: Triple;
  sun?: Triple;
  shadowSize?: number;
  cloudCover?: number;
  sunPower?: number;
  skyPower?: number;
  background?: boolean;
  haze?: number;
  exposure?: number;
}

export interface LightingRig {
  sun: DirectionalLight;
  map: DataTexture;
  dispose(): void;
}

const cloudHorizon = 0xdde0e2;
const cloudLight = 0xfffcf8;

function environment(
  T: Three, look: LightingLook, dir: Vector3, zenith: number, horizon: number,
  ground: number, key: number, cloudCover: number,
) {
  const w = cloudCover ? 1024 : 256,
    h = w / 2,
    data = new Uint16Array(w * h * 4);
  const noise = field(132),
    color = new T.Color(),
    tint = new T.Color(key);
  const incident = new T.Color();
  const top = new T.Color(zenith),
    edge = new T.Color(horizon),
    bottom = new T.Color(ground);
  const grey = new T.Color(cloudHorizon),
    ceiling = new T.Color(0xbec3c6),
    land = new T.Color(0x565656),
    bright = new T.Color(cloudLight).multiplyScalar(1.85);
  const azimuth = Math.atan2(dir.z, dir.x);
  for (let j = 0; j < h; j++) {
    const lat = ((j + 0.5) / h - 0.5) * Math.PI;
    const y = Math.sin(lat),
      r = Math.cos(lat);
    for (let i = 0; i < w; i++) {
      const lon = ((i + 0.5) / w - 0.5) * tau;
      const aligned = r * Math.cos(lon - azimuth);
      const dot = clamp(aligned * Math.hypot(dir.x, dir.z) + y * dir.y);
      color.copy(edge).lerp(y < 0 ? bottom : top, Math.pow(Math.abs(y), 0.5));
      if (look === 'interior') {
        // A broad high window with a mullion, plus a dim opposing bounce card.
        const side = Math.abs(r * Math.sin(lon - azimuth));
        const window =
          aligned > 0.1
            ? smooth(0, 0.035, side) *
              smooth(0.56, 0.48, side) *
              smooth(-0.12, -0.08, y) *
              smooth(0.86, 0.76, y)
            : 0;
        color.add(incident.copy(tint).multiplyScalar(window * 5.2 + smooth(-0.81, -0.99, aligned) * 0.25));
      } else if (y >= 0) {
        const cloud = 0.64 * noise(i / w, j / h, 8, 13) + 0.36 * noise(i / w, j / h, 21, 35);
        color.multiplyScalar(1.15 + (cloud - 0.5) * smooth(0, 0.17, y) * 0.42);
        const halo = look === 'overcast' ? 0.65 * dot ** 9 : 1.2 * dot ** 14 + 5 * dot ** 180;
        color.add(incident.copy(tint).multiplyScalar(halo));
      } else {
        color.multiplyScalar(mix(1, 0.42, smooth(0, 0.2, -y)));
      }
      if (cloudCover) {
        // Project each ray onto a continuous layer. Vary its density, never cut
        // holes in it. The same broad bright patch lights matte and shiny objects.
        incident.copy(grey);
        if (y > 0) {
          // Keep structure visible at low elevations. A smooth horizon avoids a
          // hard seam, while the finer, displaced layer breaks up broad noise.
          const scale = 0.103 / (y + 0.12);
          const u = 0.53 + aligned * scale,
            v = 0.25 + r * Math.sin(lon - azimuth) * scale;
          const density =
            0.5 * noise(u, v, 9) +
            0.28 * noise(u, v, 21) +
            0.15 * noise(u, v, 51) +
            0.07 * noise(u, v, 121);
          incident.lerp(ceiling, y).multiplyScalar(1 + (density - 0.5) * 0.8 * smooth(0, 0.14, y));
        } else {
          incident.lerp(land, smooth(0, 0.35, -y));
        }
        incident.lerp(bright, dot ** 7 * smooth(-0.15, 0, y));
        color.lerp(incident, cloudCover);
      }
      const k = (j * w + i) * 4;
      data[k] = T.DataUtils.toHalfFloat(color.r);
      data[k + 1] = T.DataUtils.toHalfFloat(color.g);
      data[k + 2] = T.DataUtils.toHalfFloat(color.b);
      data[k + 3] = 0x3c00;
    }
  }
  const map = new T.DataTexture(data, w, h, T.RGBAFormat, T.HalfFloatType);
  map.mapping = T.EquirectangularReflectionMapping;
  map.colorSpace = T.LinearSRGBColorSpace;
  map.magFilter = map.minFilter = T.LinearFilter;
  map.needsUpdate = true;
  return map;
}

/** Install one lighting rig. Dispose before replacing it. Shadow bounds cover the subject. */
export function lightScene(
  T: Three, renderer: WebGLRenderer, scene: Scene, options: LightSceneOptions = {},
): LightingRig {
  const { look = 'morning', radius = 12, target = [0, 1, 0], shadowSize = 2048 } = options;
  if (!Object.hasOwn(skies, look)) throw new RangeError('Unknown lighting look');
  const { cloudCover = 0 } = options;
  if (!Number.isFinite(cloudCover) || cloudCover < 0 || cloudCover > 1)
    throw new RangeError('cloudCover must be between 0 and 1');
  if (cloudCover && look === 'interior') throw new RangeError('cloudCover requires an outdoor look');
  const [top, edge, ground, key, direction, sunPower, skyPower, density, ev] = skies[look];
  if (!tuple(target, 3) || !tuple(options.sun ?? direction, 3))
    throw new TypeError('target and sun must be triples');
  if (!Number.isInteger(shadowSize) || shadowSize < 1)
    throw new RangeError('shadowSize must be a positive integer');
  const dir = new T.Vector3().fromArray(options.sun ?? direction);
  if (!(radius > 0 && Number.isFinite(radius) && dir.y > 0 && Number.isFinite(dir.length()))) {
    throw new RangeError('Expected a positive radius and a finite above-horizon sun direction');
  }
  dir.normalize();
  const previous: Partial<Scene> = {
    environment: scene.environment,
    environmentIntensity: scene.environmentIntensity,
    background: scene.background,
    fog: scene.fog,
  };
  const display = { toneMapping: renderer.toneMapping, toneMappingExposure: renderer.toneMappingExposure };
  const shadows = { enabled: renderer.shadowMap.enabled, type: renderer.shadowMap.type };
  const map = environment(T, look, dir, top, edge, ground, key, cloudCover);
  scene.environment = map;
  scene.environmentIntensity = options.skyPower ?? mix(skyPower, 1, cloudCover);
  if (options.background !== false) scene.background = map;
  // Old HDR rotations would move the weather away from the world-space key.
  const rotations: [Euler, Euler][] = [];
  function align(rotation: Euler) {
    if (!rotation) return;
    rotations.push([rotation, rotation.clone()]);
    rotation.set(0, 0, 0);
  }
  if (cloudCover) {
    align(scene.environmentRotation);
    if (options.background !== false) {
      align(scene.backgroundRotation);
      previous.backgroundIntensity = scene.backgroundIntensity;
      scene.backgroundIntensity = scene.environmentIntensity;
    }
  }
  const horizon = new T.Color(edge).lerp(new T.Color(cloudHorizon), cloudCover);
  scene.fog = new T.FogExp2(horizon, options.haze ?? density);
  renderer.toneMapping = T.ACESFilmicToneMapping;
  renderer.toneMappingExposure = options.exposure ?? ev;
  const sun = new T.DirectionalLight(key, options.sunPower ?? mix(sunPower, 0.18, cloudCover));
  sun.color.lerp(new T.Color(cloudLight), cloudCover);
  sun.target.position.fromArray(target);
  sun.position.copy(sun.target.position).addScaledVector(dir, radius * 2);
  sun.castShadow = true;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFSoftShadowMap;
  const shadow = sun.shadow;
  shadow.mapSize.set(shadowSize, shadowSize);
  Object.assign(shadow.camera, {
    left: -radius,
    right: radius,
    bottom: -radius,
    top: radius,
    near: radius * 0.2,
    far: radius * 4,
  });
  shadow.camera.updateProjectionMatrix();
  shadow.normalBias = (radius / shadowSize) * 1.3;
  shadow.bias = -0.00007;
  scene.add(sun, sun.target);
  let active = true;
  return {
    sun,
    map,
    dispose() {
      if (!active) return;
      active = false;
      scene.remove(sun, sun.target);
      Object.assign(scene, previous);
      for (const [rotation, saved] of rotations) rotation.copy(saved);
      Object.assign(renderer, display);
      Object.assign(renderer.shadowMap, shadows);
      sun.dispose();
      map.dispose();
    },
  };
}

export interface ContactShadeOptions {
  point?: Triple;
  normal?: Triple;
  radii?: Pair;
  spread?: number;
  opacity?: number;
}

/** Soft occlusion under an elliptical foot on a flat receiver. Dimensions in metres. */
export function contactShade(T: Three, {
  point = [0, 0, 0], normal = [0, 1, 0], radii = [0.12, 0.12], spread = 0.08, opacity = 0.42,
}: ContactShadeOptions = {}): Mesh<PlaneGeometry, MeshBasicMaterial> {
  if (!tuple(point, 3) || !tuple(normal, 3) || !Math.hypot(...normal) ||
      !tuple(radii, 2) || Math.min(...radii) <= 0 || !Number.isFinite(spread) || spread <= 0 ||
      !Number.isFinite(opacity) || opacity < 0 || opacity > 1) {
    throw new RangeError('Expected a point, nonzero normal, positive radii and spread, opacity in [0,1]');
  }
  const [a, b] = radii, size = 128;
  const pixels = new Uint8Array(size * size * 4);
  for (let j = 0; j < size; j++) {
    for (let i = 0; i < size; i++) {
      const x = (2 * i / (size - 1) - 1) * (a + spread);
      const y = (2 * j / (size - 1) - 1) * (b + spread);
      // Distance beyond the foot along this ray. Approximate the shrinking
      // solid angle of the support, tapering the last part to transparent.
      const radius = Math.max(1, Math.hypot(x / a, y / b));
      const d = Math.hypot(x, y) * (1 - 1 / radius) / spread;
      pixels[(j * size + i) * 4 + 3] = Math.round(255 * smooth(1, 0.65, d) / (1 + 16 * d * d));
    }
  }
  const map = new T.DataTexture(pixels, size, size);
  map.magFilter = map.minFilter = T.LinearFilter;
  map.needsUpdate = true;
  const material = new T.MeshBasicMaterial({
    map, opacity, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetUnits: -1,
  });
  material.addEventListener('dispose', () => map.dispose());
  const patch = new T.Mesh(new T.PlaneGeometry(2 * (a + spread), 2 * (b + spread)), material);
  const up = new T.Vector3().fromArray(normal).normalize();
  patch.quaternion.setFromUnitVectors(new T.Vector3(0, 0, 1), up);
  patch.position.fromArray(point).addScaledVector(up, 0.00025);
  return patch;
}

export type SurfaceKind =
  | 'stone' | 'concrete' | 'wood' | 'paint' | 'metal' | 'brass' | 'iron' | 'terracotta' | 'glaze';
type Finish = readonly [color: number, roughness: number, metalness: number, bump: number];

// Base colour (sRGB), dry roughness, metallic fraction, max relief (metres).
const finishes: Record<SurfaceKind, Finish> = {
  stone: [0x998e7d, 0.64, 0, 0.004],
  concrete: [0xa19f94, 0.79, 0, 0.003],
  wood: [0xa16640, 0.54, 0, 0.002],
  paint: [0x457376, 0.37, 0, 0.001],
  metal: [0xb8b6af, 0.32, 1, 0.00045],
  brass: [0xe9b96d, 0.29, 1, 0.00032],
  iron: [0x88837d, 0.47, 1, 0.0015],
  terracotta: [0xb95e42, 0.78, 0, 0.0016],
  glaze: [0x4a867f, 0.19, 0, 0.00055],
};

export interface SurfaceOptions {
  kind?: SurfaceKind;
  color?: ColorRepresentation;
  roughness?: number;
  metalness?: number;
  bump?: number;
  seed?: number;
  size?: number;
  tile?: Pair;
  variation?: number;
  wet?: number;
  wetMask?: (u: number, v: number) => number;
  wear?: number;
  wearMask?: (u: number, v: number) => number;
}

/** UV-mapped material with independent albedo and packed relief, roughness and metalness. */
export function surface(T: Three, options: SurfaceOptions = {}): MeshStandardMaterial {
  const { kind = 'stone', seed = 1, size = 256, tile = [1, 1], wet = 0, wear = 0.32 } = options;
  if (!Object.hasOwn(finishes, kind)) throw new RangeError('Unknown surface kind');
  if (!Number.isInteger(size) || size < 32 || size > 1024) throw new RangeError('size must be 32–1024');
  if (!tuple(tile, 2) || tile.includes(0)) throw new TypeError('tile must contain two nonzero repeats');
  const variation = options.variation ?? (kind === 'concrete' ? 0.5 : 1);
  if (![wet, wear, variation].every((v) => Number.isFinite(v) && v >= 0 && v <= 1))
    throw new RangeError('wet, wear and variation must lie in [0,1]');
  const [color, roughness, metalness, bump] = finishes[kind];
  const base = new T.Color(options.color ?? color).convertLinearToSRGB();
  const albedo = new Uint8Array(size * size * 4),
    packed = new Uint8Array(size * size * 4);
  const noise = field(seed);
  for (let j = 0; j < size; j++)
    for (let i = 0; i < size; i++) {
      const u = (i + 0.5) / size,
        v = (j + 0.5) / size,
        k = (j * size + i) * 4;
      // Optional UV masks localize scuffs and dampness to real contact or runoff.
      const abrasion = wear * clamp(options.wearMask?.(u, v) ?? 1);
      const moisture = wet * clamp(options.wetMask?.(u, v) ?? 1);
      const coarse = noise(u, v, 4),
        patches = noise(u, v, 13),
        grain = noise(u, v, 49);
      const fine = noise(u, v, size * 2),
        relief = 0.44 * coarse + 0.31 * patches + 0.17 * grain + 0.08 * fine;
      const low = 0.56 * coarse + 0.27 * patches + 0.12 * grain + 0.05 * fine;
      let height = relief,
        tone = 1 + (relief - 0.5) * 0.75 + (fine - 0.5) * 0.14;
      let rough = options.roughness ?? roughness,
        metal = options.metalness ?? metalness;
      let stain = 0;
      if (kind === 'wood') {
        const bend = v + 0.055 * (coarse - 0.5) + 0.008 * (patches - 0.5);
        const fiber = noise(u, bend, 5, 112),
          rings = Math.pow(0.5 + 0.5 * Math.cos(tau * 17 * bend), 5);
        height = 0.48 * fiber + 0.27 * grain + 0.25 * fine - 0.21 * rings;
        tone = 0.99 + 0.34 * (fiber - 0.5) + 0.26 * (patches - 0.5) - 0.18 * rings + 0.095 * (fine - 0.5);
      } else if (kind === 'stone' || kind === 'concrete') {
        const pit = smooth(0.72, 0.91, grain * 0.45 + fine * 0.55);
        height = clamp(relief + 0.13 * (grain - 0.5) - pit * 0.4);
        tone -= pit * 0.31;
        if (kind === 'stone') tone += 0.08 * smooth(0.01, 0, Math.abs(relief - 0.56));
      } else if (kind === 'terracotta' || kind === 'glaze') {
        const speck = smooth(0.82, 0.97, fine * 0.68 + grain * 0.32);
        const lathe = Math.sin(tau * 34 * v + 0.45 * coarse);
        height = 0.51 * relief + 0.23 * grain + 0.26 * fine + 0.09 * lathe;
        tone = 1 + (relief - 0.5) * 0.45 + 0.09 * (fine - 0.5) - speck * 0.6;
        if (kind === 'glaze') rough += 0.13 * speck;
      } else {
        const brush = noise(u, v, 3, 177);
        height = 0.42 * relief + 0.38 * brush + 0.2 * fine;
        tone = 1 + (height - 0.5) * 0.26;
        if (kind === 'iron' || kind === 'paint') {
          // Exposed oxide collects in pits. Oxide has a rough dielectric response.
          stain =
            smooth(0.72, 0.86, (1 - relief) * 0.78 + (0.5 - fine) * 0.26 + 0.46 * abrasion) *
            smooth(0, 0.3, abrasion);
          rough = mix(rough, 0.9, stain);
          metal *= 1 - stain;
          height -= stain * 0.17;
        }
      }
      const pool = smooth(0, 0.12, moisture) * smooth(0.1, 0.72, moisture + 0.5 - low);
      tone = mix(1, tone, variation);
      tone *= 1 - 0.23 * pool - 0.13 * abrasion * (1 - relief);
      height = mix(height, 0.5, 0.8 * pool);
      rough = mix(
        rough + (relief - 0.5) * 0.29 + (fine - 0.5) * 0.11 + abrasion * 0.13 * (1 - height),
        0.095,
        pool,
      );
      albedo[k] = 255 * clamp(tone * mix(base.r, 0.57, stain));
      albedo[k + 1] = 255 * clamp(tone * mix(base.g, 0.26, stain));
      albedo[k + 2] = 255 * clamp(tone * mix(base.b, 0.105, stain));
      packed[k] = 255 * clamp(height);
      packed[k + 1] = 255 * Math.max(0.065, clamp(rough));
      packed[k + 2] = 255 * clamp(metal);
      packed[k + 3] = albedo[k + 3] = 255;
    }
  function texture(bytes: Uint8Array, srgb = false) {
    const t = new T.DataTexture(bytes, size, size);
    if (srgb) t.colorSpace = T.SRGBColorSpace;
    t.wrapS = t.wrapT = T.RepeatWrapping;
    t.repeat.fromArray(tile);
    t.generateMipmaps = true;
    t.minFilter = T.LinearMipmapLinearFilter;
    t.magFilter = T.LinearFilter;
    t.anisotropy = 4;
    t.needsUpdate = true;
    return t;
  }
  const map = texture(albedo, true),
    data = texture(packed);
  const mat = new T.MeshStandardMaterial({
    map,
    bumpMap: data,
    bumpScale: options.bump ?? bump,
    roughness: 1,
    roughnessMap: data,
    metalness: 1,
    metalnessMap: data,
  });
  mat.name = 'realistic-' + kind;
  mat.addEventListener('dispose', () => {
    map.dispose();
    data.dispose();
  });
  return mat;
}
