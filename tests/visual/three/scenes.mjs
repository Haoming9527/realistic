// Fixed geometry, camera and sun direction in each pair. Only lighting and materials change.
import * as T from 'three';
import { harbor } from './scenes/harbor.mjs';
import { pottery } from './scenes/pottery.mjs';
import { RoundedBoxGeometry } from './lib/RoundedBoxGeometry.js';
const query = new URLSearchParams(location.search);
const room = query.get('scene') === 'studio';
const detail = query.get('camera') === 'detail';
const kit = query.get('variant') === 'after' ? await import('./kit.mjs') : null;
const V = T.Vector3,
  pi = Math.PI;
let seed = 187;
const rng = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const scene = new T.Scene();
const renderer = new T.WebGLRenderer({ antialias: true });
renderer.setSize(innerWidth, innerHeight);
document.body.append(renderer.domElement);
const camera = new T.PerspectiveCamera(room ? 28 : 42, innerWidth / innerHeight, 0.025, 240);
const sun = room ? [-1, 0.62, 0.23] : [0.67, 0.7, -0.6];
const target = room ? [0, 0.95, 0] : [0, 0, 0],
  radius = room ? 3 : 8;
if (kit) {
  kit.lightScene(T, renderer, scene, { look: room ? 'interior' : 'overcast', sun, target, radius });
} else {
  renderer.toneMapping = T.ACESFilmicToneMapping;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFSoftShadowMap;
  const key = new T.DirectionalLight(room ? 0xffdeb0 : 0xfff7ed, room ? 3.8 : 1.35);
  key.target.position.set(...target);
  key.position
    .set(...sun)
    .normalize()
    .multiplyScalar(2 * radius)
    .add(key.target.position);
  key.castShadow = true;
  Object.assign(key.shadow.camera, {
    left: -radius,
    right: radius,
    top: radius,
    bottom: -radius,
    near: 0.05,
    far: 5 * radius,
  });
  key.shadow.camera.updateProjectionMatrix();
  key.shadow.mapSize.set(2048, 2048);
  key.shadow.normalBias = 0.003;
  scene.add(key, key.target, new T.HemisphereLight(0xcfe8ff, room ? 0xc59569 : 0x786759, room ? 1.25 : 1.55));
  const c = document.createElement('canvas');
  c.width = 512;
  c.height = 256;
  const ctx = c.getContext('2d'),
    g = ctx.createLinearGradient(0, 0, 0, c.height);
  g.addColorStop(0, '#849fb8');
  g.addColorStop(0.48, '#e8f0f2');
  g.addColorStop(0.55, room ? '#a28669' : '#576771');
  g.addColorStop(1, '#443a2f');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, c.width, c.height);
  const sky = new T.CanvasTexture(c);
  sky.colorSpace = T.SRGBColorSpace;
  sky.mapping = T.EquirectangularReflectionMapping;
  scene.background = scene.environment = sky;
  scene.environmentIntensity = room ? 0.45 : 0.65;
}
function mat(kind, color, roughness, metalness = 0, options = {}) {
  return kit
    ? kit.surface(T, { kind, color, roughness, metalness, ...options })
    : new T.MeshStandardMaterial({ color, roughness, metalness });
}
function mesh(geo, material, x, y, z) {
  const obj = new T.Mesh(geo, material);
  obj.position.set(x, y, z);
  obj.castShadow = obj.receiveShadow = true;
  scene.add(obj);
  return obj;
}
function box(m, x, y, z, w, h, d, r = 0) {
  return mesh(r ? new RoundedBoxGeometry(w, h, d, 2, r) : new T.BoxGeometry(w, h, d), m, x, y, z);
}
function cylinder(m, x, y, z, r, h, t = r, n = 48) {
  return mesh(new T.CylinderGeometry(t, r, h, n), m, x, y, z);
}
function cord(m, r, points, n = 28) {
  const curve = new T.CatmullRomCurve3(points.map((p) => new V(...p)));
  return mesh(new T.TubeGeometry(curve, n, r, 10), m, 0, 0, 0);
}
function hoop(m, x, y, z, radius, width) {
  const h = mesh(new T.TorusGeometry(radius, width, 10, 64), m, x, y, z);
  h.rotation.x = pi / 2;
  return h;
}
// Approximate diffuse occlusion close to the footprints of static objects.
// This common pass is fixed in world space for all lighting and camera changes.
function contact(cx, y, cz, width, depth, draw) {
  const c = document.createElement('canvas');
  c.width = 1536;
  c.height = 1024;
  const ctx = c.getContext('2d');
  ctx.scale(c.width / width, c.height / depth);
  ctx.translate(width / 2 - cx, depth / 2 - cz);
  ctx.fillStyle = ctx.strokeStyle = '#000';
  for (const [sigma, opacity] of [
    [0.045, 0.22],
    [0.013, 0.48],
  ]) {
    ctx.filter = 'blur(' + (sigma * c.width) / width + 'px)';
    ctx.globalAlpha = opacity;
    draw(ctx);
  }
  const o = mesh(
    new T.PlaneGeometry(width, depth),
    new T.MeshBasicMaterial({
      map: new T.CanvasTexture(c),
      transparent: true,
      depthWrite: false,
    }),
    cx,
    y + 0.0005,
    cz,
  );
  o.rotation.x = -pi / 2;
  o.castShadow = o.receiveShadow = false;
}

const build = room ? pottery : harbor;
build({ scene, camera, detail, mat, mesh, box, cylinder, cord, hoop, contact, rng });
renderer.render(scene, camera);
