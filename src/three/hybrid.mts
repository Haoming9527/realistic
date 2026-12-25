import type {
  BufferGeometry, Color, DataTexture, DirectionalLight, Intersection, Matrix3, Mesh, MeshStandardMaterial,
  PlaneGeometry, SphericalHarmonics3, Vector3,
} from 'three';

type Three = typeof import('three');
type StaticMesh<G extends BufferGeometry = BufferGeometry> = Mesh<G> & {
  isInstancedMesh?: never;
  isSkinnedMesh?: never;
};
type Dimensions = readonly [width: number, height: number];
type MapSize = number | Dimensions;
const isPair = (size: MapSize): size is Dimensions => Array.isArray(size);

/** Only rectangular planes can receive a lightmap. Other meshes still contribute diffuse light. */
export type HybridSurface = {
  albedo?: Color | number;
  emission?: Color | number;
} & (
  | { mesh: StaticMesh<PlaneGeometry>; size: MapSize }
  | { mesh: StaticMesh; size?: never }
);

export interface BakeHybridOptions {
  surfaces: readonly HybridSurface[];
  sun?: DirectionalLight | null;
  blockers?: readonly StaticMesh[];
  probes?: readonly Vector3[];
  samples?: number;
  probeSamples?: number;
  bounces?: number;
  epsilon?: number;
  includeDirectEmission?: boolean;
}

export interface HybridBake {
  maps: Map<Mesh, DataTexture>;
  sample(at: Vector3, target?: SphericalHarmonics3): SphericalHarmonics3;
  dispose(): void;
}

type SurfaceProxy = Mesh & { diffuse: Color; radiance: Color; normals: Matrix3 };
type BakeProxy = SurfaceProxy | (Mesh & { diffuse?: never });

// Small static sets, in metres. Directional sun stays live in the renderer.
// The bake samples incident diffuse irradiance for planes and radiance for probes.
const primes = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53];
const positive = (n: number) => Number.isInteger(n) && n > 0;

function halton(i: number, base: number) {
  let result = 0, f = 1;
  for (; i; i = Math.floor(i / base)) result += (i % base) * (f /= base);
  return result;
}

function directions(T: Three, count: number, depth: number, sphere: boolean) {
  return Array.from({ length: count }, (_, i) => {
    const u = halton(i + 1, primes[2 * depth]);
    const phi = 2 * Math.PI * halton(i + 1, primes[2 * depth + 1]);
    const z = sphere ? 2 * u - 1 : Math.sqrt(1 - u);
    const radius = Math.sqrt(1 - z * z);
    return new T.Vector3(radius * Math.cos(phi), radius * Math.sin(phi), z);
  });
}

function color(T: Three, value: Color | number | undefined, limit = Infinity) {
  if (!(typeof value === 'number' ? Number.isInteger(value) && value >= 0 && value <= 0xffffff : value?.isColor))
    throw new TypeError('Pass a linear THREE.Color or a hex integer');
  const c = new T.Color(value);
  if (!c.toArray().every(x => Number.isFinite(x) && x >= 0 && x <= limit))
    throw new RangeError('Invalid linear RGB components');
  return c;
}

function patch(T: Three, mesh: Mesh<PlaneGeometry>, size: MapSize) {
  const g = mesh.geometry;
  const [width, height] = isPair(size) ? size : [size, size];
  if (!positive(width) || !positive(height)) throw new RangeError('Invalid lightmap size');
  if (g.type !== 'PlaneGeometry' || !g.attributes.uv)
    throw new TypeError('Lightmaps need a rectangular PlaneGeometry with original UVs');
  const position = g.attributes.position;
  const corner = (i: number) => new T.Vector3().fromBufferAttribute(position, i).applyMatrix4(mesh.matrixWorld);
  const origin = corner(position.count - g.parameters.widthSegments - 1);
  const u = corner(position.count - 1).sub(origin);
  const v = corner(0).sub(origin);
  const normal = new T.Vector3().crossVectors(u, v);
  if (!normal.lengthSq()) throw new RangeError('Degenerate lightmap surface');
  if (mesh.matrixWorld.determinant() < 0) normal.negate();
  return { mesh, width, height, origin, u, v, normal: normal.normalize() };
}

export function bakeHybrid(T: Three, {
  surfaces, sun, blockers = [], probes = [], samples = 32, probeSamples = 256,
  bounces = 2, epsilon = 0.0001, includeDirectEmission = true,
}: BakeHybridOptions): HybridBake {
  if (typeof includeDirectEmission !== 'boolean') throw new TypeError('includeDirectEmission must be a boolean');
  if (![samples, probeSamples, bounces].every(positive) || bounces > 8 ||
      !(epsilon > 0 && Number.isFinite(epsilon))) throw new RangeError('Check samples, bounces (1–8) and epsilon');
  if (!surfaces?.length) throw new TypeError('Supply at least one stationary surface');
  if (!probes.every(p => p?.isVector3 && p.toArray().every(Number.isFinite)))
    throw new TypeError('Probe positions must be finite THREE.Vector3 values');

  const key = new T.Vector3(), sunlight = new T.Color(0);
  if (sun != null) {
    if (!sun.isDirectionalLight || !Number.isFinite(sun.intensity) || sun.intensity < 0)
      throw new TypeError('Use a DirectionalLight with nonnegative intensity');
    sun.getWorldPosition(key).sub(sun.target.getWorldPosition(new T.Vector3()));
    if (!key.lengthSq()) throw new RangeError('Sun and target coincide');
    key.normalize();
    sunlight.copy(color(T, sun.color)).multiplyScalar(sun.intensity / Math.PI);
  }

  // Freeze transforms, retaining geometry references for later probe visibility tests.
  const opaque = new T.MeshBasicMaterial({side: T.DoubleSide});
  const entries = new Map<Mesh, BakeProxy>(), receivers: ReturnType<typeof patch>[] = [];
  function proxy(mesh: StaticMesh): BakeProxy {
    if (!mesh?.isMesh || mesh.isInstancedMesh || mesh.isSkinnedMesh || entries.has(mesh))
      throw new TypeError('Supply unique static Mesh objects');
    mesh.updateWorldMatrix(true, false);
    const determinant = mesh.matrixWorld.determinant();
    if (!Number.isFinite(determinant) || !determinant) throw new RangeError('Invalid surface transform');
    const p = new T.Mesh(mesh.geometry, opaque);
    p.matrixWorld.copy(mesh.matrixWorld);
    entries.set(mesh, p);
    return p;
  }
  for (const { mesh, albedo, emission, size } of surfaces) {
    const p = proxy(mesh) as SurfaceProxy, m = mesh.material as Partial<MeshStandardMaterial>;
    if (albedo == null && (m.map || m.metalness || m.metalnessMap))
      throw new TypeError('Supply representative diffuse albedo for a textured or metallic surface');
    if (emission == null && m.emissiveMap) throw new TypeError('Supply representative emission');
    p.diffuse = color(T, albedo ?? m.color, 1);
    p.radiance = color(T, emission ?? m.emissive?.clone().multiplyScalar(m.emissiveIntensity ?? 1) ?? 0);
    p.normals = new T.Matrix3().getNormalMatrix(mesh.matrixWorld);
    if (size != null) receivers.push(patch(T, mesh, size));
  }
  blockers.forEach(proxy);
  if (!receivers.length && !probes.length) throw new Error('Set receiver size or supply probe positions');
  const objects = [...entries.values()], ray = new T.Raycaster(), hits: Intersection<BakeProxy>[] = [];
  ray.near = epsilon;
  function first(point: Vector3, dir: Vector3, far = Infinity): Intersection<BakeProxy> | undefined {
    ray.set(point, dir);
    ray.far = far;
    hits.length = 0;
    return ray.intersectObjects(objects, false, hits)[0];
  }

  const paths = Array.from({length: bounces}, (_, depth) =>
    directions(T, Math.max(receivers.length ? samples : 0, probes.length ? probeSamples : 0), depth, false));
  const up = new T.Vector3(0, 0, 1), rotation = new T.Quaternion();
  const direction = new T.Vector3(), n = new T.Vector3(), throughput = new T.Color(), radiance = new T.Color();
  const term = new T.Color();
  function trace(point: Vector3, initial: Vector3, i: number) {
    direction.copy(initial);
    throughput.setRGB(1, 1, 1);
    radiance.setRGB(0, 0, 0);
    for (let depth = 0; depth < bounces; depth++) {
      const hit = first(point, direction);
      if (!hit?.object.diffuse || !hit.face) break;
      const surface = hit.object;
      n.copy(hit.face.normal).applyNormalMatrix(surface.normals);
      if (n.dot(direction) >= 0) break; // opaque back, no emission
      point = hit.point;
      // Cycles' indirect-only pass excludes a lamp seen directly from the receiver.
      if (depth > 0 || includeDirectEmission)
        radiance.add(term.copy(throughput).multiply(surface.radiance));
      // Cosine-weighted hemisphere sampling cancels cos(theta)/pi at each diffuse bounce.
      throughput.multiply(surface.diffuse);
      const incidence = n.dot(key);
      if (incidence > 0 && !first(point, key))
        radiance.add(term.copy(throughput).multiply(sunlight).multiplyScalar(incidence));
      if (depth + 1 < bounces)
        direction.copy(paths[depth + 1][i]).applyQuaternion(rotation.setFromUnitVectors(up, n));
    }
    return radiance;
  }

  const maps = new Map<Mesh, DataTexture>(), point = new T.Vector3(), initial = new T.Vector3(), light = new T.Color();
  for (const { mesh, width, height, origin, u, v, normal } of receivers) {
    const orient = new T.Quaternion().setFromUnitVectors(up, normal);
    const data = new Uint16Array(4 * width * height);
    for (let j = 0; j < height; j++) for (let i = 0; i < width; i++) {
      point.copy(origin).addScaledVector(u, (i + .5) / width).addScaledVector(v, (j + .5) / height);
      light.setRGB(0, 0, 0);
      for (let k = 0; k < samples; k++)
        light.add(trace(point, initial.copy(paths[0][k]).applyQuaternion(orient), k));
      light.multiplyScalar(Math.PI / samples);
      const index = 4 * (j * width + i);
      for (const [c, value] of light.toArray().entries()) {
        if (!Number.isFinite(value) || value > 65504) throw new RangeError('Light exceeds half-float range');
        data[index + c] = T.DataUtils.toHalfFloat(value);
      }
      data[index + 3] = 0x3c00;
    }
    const map = new T.DataTexture(data, width, height, T.RGBAFormat, T.HalfFloatType);
    map.colorSpace = T.LinearSRGBColorSpace;
    map.magFilter = map.minFilter = T.LinearFilter;
    map.channel = 0;
    map.needsUpdate = true;
    maps.set(mesh, map);
  }

  const sphere = directions(T, probes.length ? probeSamples : 0, 0, true);
  const baked = probes.map(position => {
    const sh = new T.SphericalHarmonics3(), basis: number[] = [];
    for (const [k, dir] of sphere.entries()) {
      const L = trace(position, dir, k);
      T.SphericalHarmonics3.getBasisAt(dir, basis);
      for (let j = 0; j < 9; j++) {
        const scale = basis[j] * 4 * Math.PI / sphere.length;
        const v = sh.coefficients[j];
        v.x += L.r * scale; v.y += L.g * scale; v.z += L.b * scale;
      }
    }
    return { position: position.clone(), sh };
  });
  return {
    maps,
    sample(at, target = new T.SphericalHarmonics3()) {
      if (!at?.isVector3 || !at.toArray().every(Number.isFinite)) throw new TypeError('Supply a world position');
      if (!baked.length) throw new Error('No probes baked');
      target.zero();
      let total = 0;
      for (const { position, sh } of baked) {
        const d = direction.subVectors(position, at).length();
        if (d <= epsilon) return target.copy(sh);
        if (first(at, direction.multiplyScalar(1 / d), d - epsilon)) continue;
        const weight = 1 / (d * d);
        target.addScaledSH(sh, weight);
        total += weight;
      }
      return total ? target.scale(1 / total) : target;
    },
    dispose() {
      for (const map of maps.values()) map.dispose();
      opaque.dispose();
    },
  };
}

// An ordinary scene-wide LightProbe would also illuminate baked static surfaces.
export function probeMaterial<M extends MeshStandardMaterial>(T: Three, source: M, sh: SphericalHarmonics3): M {
  const slot = '#include <lights_fragment_maps>';
  if (!source?.isMeshStandardMaterial || source.lightMap || !sh?.isSphericalHarmonics3 ||
      !T.ShaderChunk.lights_pars_begin.includes('getLightProbeIrradiance'))
    throw new TypeError('Use a WebGL standard material without a lightmap and SphericalHarmonics3');
  const material = source.clone();
  material.customProgramCacheKey = () => 'realistic-local-sh-1';
  material.onBeforeCompile = shader => {
    if (!shader.fragmentShader.includes(slot)) throw new Error('Unsupported Three.js light shader');
    shader.uniforms.localBounce = {value: sh.coefficients};
    shader.fragmentShader = 'uniform vec3 localBounce[9];\n' + shader.fragmentShader.replace(slot,
      slot + '\n irradiance += max(vec3(0.0), getLightProbeIrradiance(localBounce, geometryNormal));');
  };
  return material;
}
