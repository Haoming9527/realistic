import type {
  ColorRepresentation, DataTexture, DirectionalLight, Intersection, Mesh, MeshBasicMaterial, PlaneGeometry, Vector3,
} from 'three';

type Three = typeof import('three');
type Blocker = Mesh & { isInstancedMesh?: never; isSkinnedMesh?: never };
type Dimensions = readonly [width: number, height: number];
const isPair = (size: number | Dimensions): size is Dimensions => Array.isArray(size);

export interface BakeBounceOptions {
  donor: Mesh<PlaneGeometry>;
  receiver: Mesh<PlaneGeometry>;
  sun: DirectionalLight;
  blockers?: readonly Blocker[];
  size?: number | Dimensions;
  samples?: number;
  epsilon?: number;
  /** Required when the donor has a color map. */
  albedo?: ColorRepresentation;
}

// UV0 on an unwrapped rectangular PlaneGeometry maps into a world-space surface.
function rectangle(T: Three, mesh: Mesh<PlaneGeometry>) {
  const g = mesh?.geometry;
  if (!mesh?.isMesh || g?.type !== 'PlaneGeometry' || !g.attributes.uv) {
    throw new TypeError('Use rectangular PlaneGeometry meshes with their original UVs');
  }
  mesh.updateWorldMatrix(true, false);
  const positions = g.attributes.position;
  const corner = (i: number) => new T.Vector3().fromBufferAttribute(positions, i).applyMatrix4(mesh.matrixWorld);
  const across = g.parameters.widthSegments;
  const origin = corner(positions.count - across - 1);
  const u = corner(positions.count - 1).sub(origin);
  const v = corner(0).sub(origin);
  const normal = new T.Vector3().crossVectors(u, v);
  const area = normal.length();
  if (!Number.isFinite(area) || !area) throw new RangeError('Degenerate plane');
  if (mesh.matrixWorld.determinant() < 0) normal.negate();
  return {
    normal: normal.normalize(),
    area,
    at(x: number, y: number) {
      return origin.clone().addScaledVector(u, x).addScaledVector(v, y);
    },
  };
}

// Use two-sided proxies so a thin wall blocks light in either direction. Never touch draw materials.
function visibility(T: Three, blockers: readonly Blocker[], epsilon: number) {
  if (!blockers.length) return () => true;
  const opaque = new T.MeshBasicMaterial({ side: T.DoubleSide });
  const proxies = blockers.map((mesh) => {
    if (!mesh.isMesh || mesh.isInstancedMesh || mesh.isSkinnedMesh) {
      throw new TypeError('Supply simple opaque meshes for occlusion');
    }
    mesh.updateWorldMatrix(true, false);
    const proxy = new T.Mesh(mesh.geometry, opaque);
    proxy.matrixWorld.copy(mesh.matrixWorld);
    return proxy;
  });
  const ray = new T.Raycaster();
  ray.near = epsilon;
  const hits: Intersection<Mesh>[] = [];
  return (point: Vector3, direction: Vector3, distance = Infinity) => {
    ray.set(point, direction);
    ray.far = distance - epsilon;
    hits.length = 0;
    return ray.intersectObjects(proxies, false, hits).length === 0;
  };
}

/** Bake one directional light's diffuse bounce. Attach the returned irradiance map to a unique receiver material. */
export function bakeBounce(
  T: Three,
  { donor, receiver, sun, blockers = [], size = 32, samples = 8, epsilon = 1e-4, albedo }: BakeBounceOptions,
): DataTexture {
  const [w, h] = isPair(size) ? size : [size, size];
  if (
    ![w, h, samples].every((n) => Number.isInteger(n) && n > 0) ||
    !(epsilon > 0 && Number.isFinite(epsilon))
  ) {
    throw new RangeError('Use positive integer dimensions and samples, and positive ray epsilon');
  }
  if (!sun?.isDirectionalLight) throw new TypeError('Expected a DirectionalLight');
  const a = rectangle(T, donor),
    b = rectangle(T, receiver);
  const clear = visibility(T, blockers, epsilon);
  const axis = sun.getWorldPosition(new T.Vector3()).sub(sun.target.getWorldPosition(new T.Vector3()));
  if (!axis.lengthSq()) throw new RangeError('The light and its target coincide');
  axis.normalize();
  const material = donor.material as Partial<MeshBasicMaterial>;
  if (albedo == null && (!material?.color || material.map)) {
    throw new TypeError('Provide the donor’s representative diffuse albedo when using a color map');
  }
  const rho = new T.Color(albedo ?? material.color);
  const incidence = Math.max(0, a.normal.dot(axis));
  const energy = rho.multiply(sun.color).multiplyScalar(incidence * sun.intensity);
  const patches: Vector3[] = [];
  for (let j = 0; j < samples; j++)
    for (let i = 0; i < samples; i++) {
      const p = a.at((i + 0.5) / samples, (j + 0.5) / samples);
      if (incidence && clear(p, axis)) patches.push(p);
    }
  const patchArea = a.area / (samples * samples);
  const data = new Uint16Array(w * h * 4),
    ray = new T.Vector3();
  for (let j = 0; j < h; j++)
    for (let i = 0; i < w; i++) {
      const q = b.at((i + 0.5) / w, (j + 0.5) / h);
      let projected = 0;
      for (const p of patches) {
        ray.subVectors(q, p);
        const d = ray.length();
        if (d <= epsilon) continue;
        ray.multiplyScalar(1 / d);
        const emit = a.normal.dot(ray),
          receive = -b.normal.dot(ray);
        if (emit > 0 && receive > 0 && clear(p, ray, d)) projected += (emit * receive * patchArea) / (d * d);
      }
      // A uniform Lambertian donor can fill at most one hemisphere. Receiver BRDF is applied at render time.
      const factor = Math.min(1, projected / Math.PI),
        k = (j * w + i) * 4;
      data[k] = T.DataUtils.toHalfFloat(energy.r * factor);
      data[k + 1] = T.DataUtils.toHalfFloat(energy.g * factor);
      data[k + 2] = T.DataUtils.toHalfFloat(energy.b * factor);
      data[k + 3] = 0x3c00;
    }
  const map = new T.DataTexture(data, w, h, T.RGBAFormat, T.HalfFloatType);
  map.colorSpace = T.LinearSRGBColorSpace;
  map.magFilter = map.minFilter = T.LinearFilter;
  map.channel = 0;
  map.needsUpdate = true;
  return map;
}
