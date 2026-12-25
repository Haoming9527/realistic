import type {
  BufferGeometry, DirectionalLight, Intersection, Material, Mesh, Object3D,
  OrthographicCamera, PerspectiveCamera, Plane, Vector3,
} from 'three';

type Three = typeof import('three');
type ViewCamera = PerspectiveCamera | OrthographicCamera;
type Subject = Object3D | null | undefined;

export interface FrameOptions {
  width: number;
  height: number;
  margin?: number;
}

export type FrameWarning =
  | 'missing' | 'hidden' | 'no visible geometry' | 'invalid geometry' | 'invalid projection'
  | 'behind camera' | 'before near plane' | 'beyond far plane' | 'near plane cut' | 'far plane cut'
  | 'offscreen' | 'cropped' | 'inside margin';

type PixelBounds = [left: number, top: number, right: number, bottom: number];
export type FrameResult =
  | { fits: false; bounds: null; warnings: FrameWarning[] }
  | { fits: boolean; bounds: PixelBounds; warnings: FrameWarning[] };

// Instanced and skinned meshes have object-level bounds in addition to their geometry.
type SceneNode = Object3D & { geometry?: BufferGeometry } &
  (Pick<BufferGeometry, 'boundingBox' | 'computeBoundingBox'> | { boundingBox?: undefined });

function prepareCamera(camera: ViewCamera & { isPerspectiveCamera?: boolean; isOrthographicCamera?: boolean }) {
  if (!(camera?.isPerspectiveCamera || camera?.isOrthographicCamera)) {
    throw new Error('Expected a perspective or orthographic camera');
  }
  camera.updateProjectionMatrix();
  camera.updateWorldMatrix(true, false);
  const { near, far } = camera;
  if (!Number.isFinite(near) || !(far > near) || (camera.isPerspectiveCamera && near <= 0)) {
    throw new Error('Invalid camera clipping planes');
  }
}

// Conservative preflight of required subjects. No renderer, canvas or pixel readback.
export function frameSubjects<Name extends string>(
  T: Three, camera: ViewCamera, subjects: Record<Name, Subject>, options: FrameOptions
): Record<Name, FrameResult>;
export function frameSubjects(
  T: Three, camera: ViewCamera, subjects: Record<string, Subject>, { width, height, margin = 0 }: Partial<FrameOptions> = {}
): Record<string, FrameResult> {
  if (width === undefined || height === undefined || ![width, height, margin].every(Number.isFinite) || margin < 0 ||
      2 * margin >= Math.min(width, height)) {
    throw new Error('Expected pixel width and height and a safe margin in pixels');
  }
  prepareCamera(camera);
  const { near, far } = camera;
  const inspect = (root: Subject): FrameResult => {
    const absent = (reason: FrameWarning): FrameResult => ({ fits: false, bounds: null, warnings: [reason] });
    if (!root?.isObject3D) return absent('missing');
    for (let p: Object3D | null = root; p; p = p.parent) if (!p.visible) return absent('hidden');
    root.updateWorldMatrix(true, true);
    const box = new T.Box3();
    root.traverseVisible((obj: SceneNode) => {
      if (!obj.geometry || !camera.layers.test(obj.layers)) return;
      const source = obj.boundingBox !== undefined ? obj : obj.geometry;
      if (!source.boundingBox) source.computeBoundingBox();
      box.union(source.boundingBox!.clone().applyMatrix4(obj.matrixWorld));
    });
    if (box.isEmpty()) return absent('no visible geometry');
    const corners = Array.from({ length: 8 }, (_, i) => new T.Vector3(
      (i & 1 ? box.max : box.min).x,
      (i & 2 ? box.max : box.min).y,
      (i & 4 ? box.max : box.min).z,
    ).applyMatrix4(camera.matrixWorldInverse));
    const depths = corners.map(p => -p.z);
    const lo = Math.min(...depths), hi = Math.max(...depths);
    if (![lo, hi].every(Number.isFinite)) return absent('invalid geometry');
    if (hi < near) return absent(hi <= 0 ? 'behind camera' : 'before near plane');
    if (lo > far) return absent('beyond far plane');

    // Intersect each of the 12 edges with the depth slab before perspective division.
    const points = corners.filter(p => -p.z >= near && -p.z <= far);
    const warnings: FrameWarning[] = [];
    for (const depth of [near, far]) {
      if (!(lo < depth && depth < hi)) continue;
      warnings.push(depth === near ? 'near plane cut' : 'far plane cut');
      corners.forEach((a, i) => {
        for (const bit of [1, 2, 4]) {
          if (i & bit) continue;
          const b = corners[i | bit];
          if ((a.z + depth) * (b.z + depth) < 0) {
            points.push(a.clone().lerp(b, (-depth - a.z) / (b.z - a.z)));
          }
        }
      });
    }
    const pixels = new T.Box2();
    for (const p of points) {
      p.applyMatrix4(camera.projectionMatrix);
      pixels.expandByPoint(new T.Vector2((1 + p.x) * width / 2, (1 - p.y) * height / 2));
    }
    const { min: {x: left, y: top}, max: {x: right, y: bottom} } = pixels;
    if (![left, top, right, bottom].every(Number.isFinite)) return absent('invalid projection');
    if (right <= 0 || left >= width || bottom <= 0 || top >= height) warnings.push('offscreen');
    else {
      const gap = Math.min(left, top, width - right, height - bottom);
      if (gap < -1e-6) warnings.push('cropped');
      else if (gap < margin - 1e-6) warnings.push('inside margin');
    }
    return { fits: !warnings.length, bounds: [left, top, right, bottom], warnings };
  };
  return Object.fromEntries(Object.entries(subjects).map(([key, obj]) => [key, inspect(obj)]));
}

function isMesh(obj: Object3D): obj is Mesh {
  return 'isMesh' in obj && obj.isMesh === true;
}

function cameraMeshes(camera: ViewCamera, scene: Object3D) {
  prepareCamera(camera);
  scene.updateWorldMatrix(true, true);
  const meshes: Mesh[] = [];
  scene.traverseVisible(obj => {
    if (isMesh(obj) && camera.layers.test(obj.layers)) meshes.push(obj);
  });
  return meshes;
}

function hitMaterial({ object, face }: Intersection<Mesh>): Material & { isMeshBasicMaterial?: boolean } {
  const m = object.material;
  return Array.isArray(m) ? m[face!.materialIndex] : m;
}

export interface Joint {
  mesh: Mesh;
  point: Vector3;
  tolerance: number;
}

type JointFailure = 'inactive mesh' | 'outside frame' | 'no hit' | 'other mesh' | 'wrong surface';
export type JointResult =
  | { visible: false; reason: JointFailure; hit: string | null }
  | { visible: true; reason: null; hit: string };

// Test a specific part of a mesh. Another turn of the same cable can hide the joint.
export function inspectJoints<Name extends string>(
  T: Three, camera: ViewCamera, scene: Object3D, joints: Record<Name, Joint>
): Record<Name, JointResult>;
export function inspectJoints(
  T: Three, camera: ViewCamera, scene: Object3D, joints: Record<string, Joint>
): Record<string, JointResult> {
  const meshes = cameraMeshes(camera, scene), ray = new T.Raycaster();
  ray.layers.mask = camera.layers.mask;
  // Clipping planes measure camera-space depth, not distance along an oblique ray.
  const inDepth = (point: Vector3) => {
    const depth = -point.clone().applyMatrix4(camera.matrixWorldInverse).z;
    return depth >= camera.near && depth <= camera.far;
  };
  const inspect = ({ mesh, point, tolerance }: Joint): JointResult => {
    const fail = (reason: JointFailure, hit: string | null = null): JointResult => ({ visible: false, reason, hit });
    if (!mesh?.isMesh || !point?.isVector3 || !point.toArray().every(Number.isFinite) ||
        !Number.isFinite(tolerance) || tolerance <= 0) {
      throw new Error('Expected a mesh, a local Vector3 and a positive world-space tolerance');
    }
    if (!meshes.includes(mesh)) return fail('inactive mesh');
    const target = point.clone().applyMatrix4(mesh.matrixWorld);
    const ndc = target.clone().project(camera);
    if (!inDepth(target) || !(Math.abs(ndc.x) <= 1 && Math.abs(ndc.y) <= 1)) return fail('outside frame');
    ray.setFromCamera(new T.Vector2(ndc.x, ndc.y), camera);
    const first = ray.intersectObjects<Mesh>(meshes, false).find(h => hitMaterial(h)?.visible && inDepth(h.point));
    if (!first) return fail('no hit');
    const hit = first.object.name || first.object.uuid;
    if (first.object !== mesh) return fail('other mesh', hit);
    if (first.point.distanceTo(target) > tolerance) return fail('wrong surface', hit);
    return { visible: true, reason: null, hit };
  };
  return Object.fromEntries(Object.entries(joints).map(([key, joint]) => [key, inspect(joint)]));
}

export interface ShadowOptions {
  light: DirectionalLight;
  receiver: Mesh;
  point: Vector3;
  caster: Object3D;
  renderer?: { shadowMap: { enabled: boolean } };
}

export type ShadowWarning =
  | 'shadow map disabled' | 'light disabled' | 'receiveShadow disabled'
  | 'receiver outside shadow camera' | 'caster missed' | 'caster material or castShadow disabled'
  | 'caster outside shadow camera' | 'outside view' | 'receiver surface missed'
  | 'unlit receiver' | 'possible shadow mask';

export interface ShadowResult {
  ok: boolean;
  warnings: ShadowWarning[];
  mask: string | null;
}

// Trace both paths to a proposed shadow on an opaque receiver, in world coordinates.
export function inspectShadow(
  T: Three, camera: ViewCamera, scene: Object3D, { light, receiver, point, caster, renderer }: ShadowOptions
): ShadowResult {
  if (!light?.isDirectionalLight || !receiver?.isMesh || !caster?.isObject3D ||
      !point?.isVector3 || !point.toArray().every(Number.isFinite)) {
    throw new Error('Expected a directional light, receiver mesh, world Vector3 and caster');
  }
  const meshes = cameraMeshes(camera, scene), ray = new T.Raycaster(), warnings: ShadowWarning[] = [];
  ray.layers.mask = camera.layers.mask;
  if (renderer && !renderer.shadowMap.enabled) warnings.push('shadow map disabled');
  if (!light.castShadow || !light.visible || !camera.layers.test(light.layers) || light.intensity <= 0)
    warnings.push('light disabled');
  if (!receiver.receiveShadow) warnings.push('receiveShadow disabled');
  light.target.updateWorldMatrix(true, false);
  const direction = light.getWorldPosition(new T.Vector3()).sub(light.target.getWorldPosition(new T.Vector3()));
  if (!direction.lengthSq()) throw new Error('Directional light coincides with its target');
  const shadow = light.shadow.camera;
  shadow.updateProjectionMatrix();
  light.shadow.updateMatrices(light);
  const covered = (p: Vector3) => p.clone().project(shadow).toArray().every(n => Math.abs(n) <= 1);
  if (!covered(point)) warnings.push('receiver outside shadow camera');
  const parts = new Set<Object3D>();
  caster.traverseVisible(obj => parts.add(obj));
  ray.set(point, direction.normalize());
  const hits = ray.intersectObjects<Mesh>(meshes.filter(m => parts.has(m)), false);
  const active = hits.filter(h => h.object.castShadow && hitMaterial(h)?.visible);
  if (!hits.length) warnings.push('caster missed');
  else if (!active.length) warnings.push('caster material or castShadow disabled');
  else if (!active.some(h => covered(h.point))) warnings.push('caster outside shadow camera');

  const ndc = point.clone().project(camera);
  if (!ndc.toArray().every(n => Math.abs(n) <= 1)) warnings.push('outside view');
  ray.setFromCamera(new T.Vector2(ndc.x, ndc.y), camera);
  const view = ray.intersectObjects<Mesh>(meshes, false).filter(h =>
    hitMaterial(h)?.visible && -h.point.clone().applyMatrix4(camera.matrixWorldInverse).z >= camera.near);
  const surface = view.find(h => h.object === receiver);
  if (!surface || surface.point.distanceTo(point) > 1e-4) warnings.push('receiver surface missed');
  else if (hitMaterial(surface).isMeshBasicMaterial) warnings.push('unlit receiver');
  const mask = view.find(h => h.object !== receiver && h.distance < ray.ray.origin.distanceTo(point) - 1e-7);
  if (mask) warnings.push('possible shadow mask');
  return { ok: !warnings.length, warnings, mask: mask ? mask.object.name || mask.object.uuid : null };
}

export interface CoverageOptions {
  columns?: number;
  rows?: number;
  through?: readonly Object3D[];
}

export interface CoverageResult<Name extends string = string> {
  samples: number;
  counts: Record<Name, number>;
  background: number;
  other: number;
}

// Sample actual first hits, including unlabelled scenery, rather than projected boxes.
export function visibleCoverage<Name extends string>(
  T: Three, camera: ViewCamera, scene: Object3D, subjects: Record<Name, Object3D>, options?: CoverageOptions
): CoverageResult<Name>;
export function visibleCoverage(
  T: Three, camera: ViewCamera, scene: Object3D, subjects: Record<string, Object3D>,
  { columns = 32, rows = 18, through = [] }: CoverageOptions = {}
): CoverageResult {
  if (![columns, rows].every(n => Number.isInteger(n) && n > 0) || columns * rows > 65536)
    throw new Error('Expected a positive grid of at most 65536 rays');
  const entries = Object.entries(subjects);
  if (!entries.length || !entries.every(([, obj]) => obj?.isObject3D) ||
      !Array.isArray(through) || !through.every((obj: Object3D) => obj?.isObject3D))
    throw new Error('Supply named Object3D subjects and optional clear layers');
  const skip = new Set<Object3D>(), owners = new Map<Mesh, string[]>();
  through.forEach((root: Object3D) => root.traverse(obj => skip.add(obj)));
  for (const [name, root] of entries) root.traverse(obj => {
    if (!isMesh(obj)) return;
    const names = owners.get(obj);
    if (names) names.push(name);
    else owners.set(obj, [name]);
  });
  const meshes = cameraMeshes(camera, scene).filter(obj => !skip.has(obj));
  const counts = Object.fromEntries(entries.map(([name]) => [name, 0]));
  const ray = new T.Raycaster(), ndc = new T.Vector2(), p = new T.Vector3();
  ray.layers.mask = camera.layers.mask;
  let background = 0, other = 0;
  for (let y = 0; y < rows; y++) for (let x = 0; x < columns; x++) {
    ndc.set((2 * x + 1) / columns - 1, 1 - (2 * y + 1) / rows);
    ray.setFromCamera(ndc, camera);
    const hit = ray.intersectObjects<Mesh>(meshes, false).find(h => {
      if (!hitMaterial(h)?.visible) return false;
      const depth = -p.copy(h.point).applyMatrix4(camera.matrixWorldInverse).z;
      return depth >= camera.near && depth <= camera.far;
    });
    if (!hit) background++;
    else {
      const names = owners.get(hit.object);
      if (!names) other++;
      else for (const name of names) counts[name]++;
    }
  }
  return { samples: columns * rows, counts, background, other };
}

// Intersect the eye-to-virtual-image segment with an infinite flat mirror.
export function reflectionPoint(T: Three, camera: PerspectiveCamera, target: Vector3, plane: Plane) {
  prepareCamera(camera);
  if (!camera.isPerspectiveCamera || !target?.isVector3 || !plane?.isPlane ||
      ![...target.toArray(), plane.constant, plane.normal.length()].every(Number.isFinite) ||
      !plane.normal.lengthSq()) throw new Error('Expected a perspective camera, world Vector3 and valid Plane');
  const mirror = plane.clone().normalize();
  const eye = camera.getWorldPosition(new T.Vector3());
  const a = mirror.distanceToPoint(eye), b = mirror.distanceToPoint(target);
  if (a * b <= 0) throw new Error('Eye and target must be strictly on the same side of the plane');
  const point = eye.lerp(target.clone().addScaledVector(mirror.normal, -2 * b), a / (a + b));
  const ndc = point.clone().project(camera);
  const depth = -point.clone().applyMatrix4(camera.matrixWorldInverse).z;
  const inFrame = depth >= camera.near && depth <= camera.far && Math.max(Math.abs(ndc.x), Math.abs(ndc.y)) <= 1;
  return { point, inFrame };
}
