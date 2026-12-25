import assert from 'node:assert/strict';
import * as T from '../docs/threejs/lib/three.module.js';
const { lightScene, surface, contactShade } = await import(process.argv[2] ?? '../skills/realistic/scripts/three/kit.mjs');
const scene = new T.Scene();
const renderer = {
  shadowMap: { enabled: false, type: T.BasicShadowMap },
  toneMapping: T.NoToneMapping,
  toneMappingExposure: 1,
};
const old = structuredClone(renderer);
const original = (scene.background = new T.Color(0xffffff));
for (const look of ['morning', 'overcast', 'interior', 'dusk']) {
  const rig = lightScene(T, renderer, scene, { look, target: [1, 2, -1], radius: 6, shadowSize: 512 });
  assert.equal(scene.environment, rig.map);
  assert.equal(scene.environment.mapping, T.EquirectangularReflectionMapping);
  assert.equal(rig.map.colorSpace, T.LinearSRGBColorSpace);
  assert.equal(rig.sun.shadow.mapSize.x, 512);
  assert.ok(Math.abs(rig.sun.position.distanceTo(rig.sun.target.position) - 12) < 1e-6);
  assert.equal(rig.sun.shadow.camera.left, -6);
  assert.equal(scene.children.length, 2);
  assert.ok(renderer.shadowMap.enabled);
  const linear = Array.from(rig.map.image.data, T.DataUtils.fromHalfFloat);
  assert.ok(linear.every(Number.isFinite));
  assert.ok(linear.some((c) => c > 1));
  rig.dispose();
  rig.dispose();
  assert.equal(scene.background, original);
  assert.equal(scene.environment, null);
  assert.equal(scene.children.length, 0);
  assert.deepEqual(renderer, old);
}
// The foot is opaque in the mask. Both axes must fade to zero before the edge.
{
  const patch = contactShade(T, { point: [1, 2, 3], radii: [0.16, 0.06], spread: 0.09 });
  assert.equal(patch.geometry.parameters.width, 0.5);
  assert.equal(patch.geometry.parameters.height, 0.3);
  assert.ok(patch.position.y > 2 && patch.position.y < 2.001);
  assert.ok(patch.getWorldDirection(new T.Vector3()).y > 0.999);
  assert.ok(patch.material.transparent && !patch.material.depthWrite && patch.material.depthTest);
  const { data, width } = patch.material.map.image;
  const alpha = (x, y) => data[(y * width + x) * 4 + 3];
  const mid = width / 2;
  assert.equal(alpha(mid, mid), 255);
  for (const sample of [(i) => alpha(i, mid), (i) => alpha(mid, i)]) {
    const values = Array.from({ length: mid }, (_, i) => sample(mid + i));
    assert.ok(values.every((a, i) => !i || a <= values[i - 1]));
    assert.ok(values.some((a) => a > 32 && a < 220));
    assert.equal(values.at(-1), 0);
  }
  const slope = contactShade(T, { normal: [1, 1, 0] });
  assert.ok(slope.getWorldDirection(new T.Vector3()).distanceTo(new T.Vector3(1, 1, 0).normalize()) < 1e-6);
  let disposed = false;
  patch.material.map.addEventListener('dispose', () => { disposed = true; });
  patch.material.dispose();
  assert.ok(disposed);
  for (const opt of [{ normal: [0, 0, 0] }, { radii: [0, 1] }, { opacity: 2 }, { spread: NaN }])
    assert.throws(() => contactShade(T, opt));
}
const build = (kind, opts = {}) => surface(T, { kind, size: 64, ...opts });
for (const kind of ['stone', 'concrete', 'wood', 'glaze', 'terracotta', 'metal', 'brass', 'iron', 'paint']) {
  const m = build(kind);
  assert.equal(m.map.colorSpace, T.SRGBColorSpace);
  assert.equal(m.roughnessMap.colorSpace, T.NoColorSpace);
  assert.equal(m.roughnessMap, m.bumpMap);
  assert.equal(m.roughnessMap, m.metalnessMap);
  assert.equal(m.map.wrapT, T.RepeatWrapping);
  assert.ok(m.map.generateMipmaps);
  assert.deepEqual(m.map.image.data, build(kind).map.image.data);
  assert.notDeepEqual(m.map.image.data, build(kind, { seed: 7 }).map.image.data);
  let freed = 0;
  for (const t of [m.map, m.bumpMap]) t.addEventListener('dispose', () => freed++);
  m.dispose();
  assert.equal(freed, 2);
}
const dry = build('stone'),
  soaked = build('stone', { wet: 1, wetMask: (u) => Number(u < 0.5) });
const oxide = build('iron', { wear: 1, wearMask: (u) => Number(u > 0.5) });
let oxidized = 0;
for (let i = 0; i < 64 * 64; i++) {
  const k = i * 4;
  if (i % 64 < 32) {
    assert.ok(soaked.roughnessMap.image.data[k + 1] < dry.roughnessMap.image.data[k + 1]);
    assert.ok(soaked.map.image.data[k] <= dry.map.image.data[k]);
    assert.equal(oxide.metalnessMap.image.data[k + 2], 255);
  } else {
    assert.equal(soaked.roughnessMap.image.data[k + 1], dry.roughnessMap.image.data[k + 1]);
    if (oxide.metalnessMap.image.data[k + 2] < 30) oxidized++;
  }
}
assert.ok(oxidized > 50);
assert.throws(() => build('iron', { wet: 2 }));
assert.throws(() => build('unavailable'));
assert.throws(() => lightScene(T, renderer, scene, { sun: [1, 0, 1] }));
assert.throws(() => lightScene(T, renderer, scene, { shadowSize: 0 }));
assert.equal(scene.children.length, 0);

// Moving the key across the sky must also move the HDR lobe used by reflections.
for (const sign of [-1, 1]) {
  const rig = lightScene(T, renderer, scene, { look: 'morning', sun: [sign, 0.45, 0.2], background: false });
  assert.equal(scene.background, original);
  const { data, width, height } = rig.map.image;
  let strongest = 0;
  for (let i = 4; i < data.length; i += 4) if (data[i] > data[strongest]) strongest = i;
  const j = Math.floor(strongest / 4 / width),
    i = (strongest / 4) % width;
  const lon = ((i + 0.5) / width - 0.5) * 2 * Math.PI,
    lat = ((j + 0.5) / height - 0.5) * Math.PI;
  const highlight = new T.Vector3(
    Math.cos(lat) * Math.cos(lon),
    Math.sin(lat),
    Math.cos(lat) * Math.sin(lon),
  );
  const light = rig.sun.position.clone().sub(rig.sun.target.position).normalize();
  assert.ok(highlight.angleTo(light) < 0.04);
  rig.dispose();
}

// Full cloud cover must keep the visible sky neutral while retaining the same
// broad directional cue for the key, reflective metal and matte surfaces.
{
  const sky = new T.Scene();
  sky.environmentRotation.y = 0.37;
  sky.backgroundRotation.y = -0.52;
  sky.backgroundIntensity = 2;
  const install = (options) => lightScene(T, renderer, sky, { look: 'overcast', ...options });
  for (const cloudCover of [-0.01, 1.1, NaN, '1']) assert.throws(() => install({ cloudCover }));
  assert.throws(() => install({ cloudCover: 1, look: 'interior' }));
  assert.equal(sky.children.length, 0);
  const preset = install({});
  const originalSun = preset.sun.intensity;
  assert.equal(sky.backgroundRotation.y, -0.52);
  assert.equal(sky.backgroundIntensity, 2);
  preset.dispose();
  const thin = install({ cloudCover: 0.5, background: false });
  assert.equal(sky.backgroundRotation.y, -0.52);
  assert.equal(sky.backgroundIntensity, 2);
  assert.equal(sky.background, null);
  const filteredSun = thin.sun.intensity;
  assert.ok(filteredSun < originalSun);
  thin.dispose();
  for (const sign of [-1, 1]) {
    const rig = install({ cloudCover: 1, sun: [sign, 0.7, -0.62], skyPower: 1.2 });
    assert.equal(sky.background, sky.environment);
    assert.equal(sky.backgroundIntensity, 1.2);
    assert.equal(sky.environmentIntensity, 1.2);
    assert.equal(sky.environmentRotation.y, 0);
    assert.equal(sky.backgroundRotation.y, 0);
    assert.ok(rig.sun.intensity > 0 && rig.sun.intensity < filteredSun);
    const key = rig.sun.position.clone().sub(rig.sun.target.position).normalize();
    const normal = key.clone().setY(0).normalize();
    const { data, width, height } = rig.map.image;
    const ray = new T.Vector3(), peak = new T.Vector3();
    const lowCloud = [];
    let brightest = 0, saturation = 0, front = 0, back = 0, shoulder = 0, count = 0;
    for (let j = 0; j < height; j++) {
      const lat = ((j + 0.5) / height - 0.5) * Math.PI, scale = Math.cos(lat);
      for (let i = 0; i < width; i++) {
        const k = (j * width + i) * 4, lon = ((i + 0.5) / width - 0.5) * 2 * Math.PI;
        ray.set(scale * Math.cos(lon), Math.sin(lat), scale * Math.sin(lon));
        const r = T.DataUtils.fromHalfFloat(data[k]),
          g = T.DataUtils.fromHalfFloat(data[k + 1]),
          b = T.DataUtils.fromHalfFloat(data[k + 2]);
        const value = (r + g + b) / 3;
        // Integrate diffuse irradiance on two opposing vertical faces.
        const flux = value * ray.dot(normal) * scale;
        front += Math.max(0, flux);
        back -= Math.min(0, flux);
        if (ray.y < 0) continue;
        // The low cloud layer must retain structure away from the bright key.
        if (Math.abs(ray.y - 0.18) < 0.003 && ray.dot(normal) < -0.5) lowCloud.push(value);
        saturation = Math.max(saturation, 1 - Math.min(r, g, b) / Math.max(r, g, b));
        if (value > brightest) {
          brightest = value;
          peak.copy(ray);
        }
        if (Math.abs(ray.dot(key) - Math.cos(Math.PI / 9)) < 0.01) {
          shoulder += value;
          count++;
        }
      }
    }
    assert.ok(Math.max(...lowCloud) - Math.min(...lowCloud) > 0.18);
    assert.ok(Math.min(...lowCloud) > 0.12);
    assert.ok(saturation < 0.1);
    assert.ok(peak.angleTo(key) < 0.025 && brightest > 1);
    assert.ok(shoulder / count > brightest * 0.6); // still broad at 20 degrees
    assert.ok(front > back * 1.2 && back > 0);
    rig.dispose();
    assert.equal(sky.environmentRotation.y, 0.37);
    assert.equal(sky.backgroundRotation.y, -0.52);
    assert.equal(sky.backgroundIntensity, 2);
  }
}

// One area element and one receiver texel at their centres give an exact point-pair check.
const { bakeBounce } = await import(
  process.argv[2] ? new URL('./bounce.mjs', process.argv[2]) : '../skills/realistic/scripts/three/bounce.mjs'
);
const plane = () => new T.Mesh(new T.PlaneGeometry(1, 1, 2, 4), new T.MeshStandardMaterial());
const donor = plane(),
  receiver = plane(),
  sun = new T.DirectionalLight(0xffffff, Math.PI);
const rig = new T.Group();
rig.position.set(1, 2, 3);
rig.rotation.x = -0.8;
rig.add(donor, receiver, sun, sun.target);
receiver.position.z = 2;
receiver.rotation.y = Math.PI;
sun.position.set(0, 0, 5);
const bake = (opts) => bakeBounce(T, { donor, receiver, sun, size: 1, samples: 1, ...opts });
const channel = (map, k = 0) => T.DataUtils.fromHalfFloat(map.image.data[k]);
const near = (a, b) => assert.ok(Math.abs(a - b) < 0.001, `expected ${b}, got ${a}`);
near(channel(bake()), 0.25);
receiver.position.z = 4;
near(channel(bake()), 0.0625);
receiver.position.z = 2;
donor.scale.x = 2;
near(channel(bake()), 0.5);
donor.scale.x = 1;
receiver.rotation.y = 0;
near(channel(bake()), 0);
receiver.rotation.y = Math.PI;
donor.material.color.setRGB(0.75, 0.2, 0.08);
near(channel(bake()), 0.75 / 4);
near(channel(bake(), 2), 0.08 / 4);
const blue = bake({ albedo: 0x0000ff });
near(channel(blue), 0);
near(channel(blue, 2), 0.25);
sun.position.set(5, 0, 5);
near(channel(bake()), (0.75 / 4) * Math.SQRT1_2);
const wall = plane();
wall.position.set(1, 0, 1);
rig.add(wall);
const occluded = () => channel(bake({ blockers: [wall] }));
near(occluded(), 0); // sun to donor
wall.position.x = 0;
near(occluded(), 0); // donor to receiver
wall.position.z = 3;
near(occluded(), (0.75 / 4) * Math.SQRT1_2); // beyond receiver
assert.equal(wall.material.side, T.FrontSide);
const map = bake({ size: [7, 5], samples: 6 });
assert.equal(map.channel, 0);
assert.equal(map.colorSpace, T.LinearSRGBColorSpace);
assert.equal(map.image.data.length, 7 * 5 * 4);
assert.ok(channel(map, (2 * 7 + 3) * 4) > channel(map, 0));
sun.position.z = -1;
near(channel(bake()), 0);
assert.throws(() => bake({ samples: 0 }));
assert.throws(() => bake({ receiver: new T.Mesh(new T.BoxGeometry()) }));
sun.position.set(0, 0, 5);
donor.material = build('terracotta');
assert.throws(() => bake(), /albedo/);
const terra = bake({ albedo: 0xb14d31 });
assert.ok(channel(terra) > 3 * channel(terra, 2));
donor.material.dispose();

// Every subject must fit independently, including child geometry at the edge of a closer view.
const { frameSubjects } = await import(
  process.argv[2] ? new URL('./framing.mjs', process.argv[2]) : '../skills/realistic/scripts/three/framing.mjs'
);
const camera = new T.PerspectiveCamera(90, 2, 1, 20);
const frame = { width: 800, height: 400, margin: 20 };
const assembly = new T.Group(), panel = new T.Mesh(new T.PlaneGeometry(2, 1));
assembly.position.z = -4;
assembly.add(panel);
const marker = panel.clone();
marker.position.set(6, 1, -4);
const inspect = () => frameSubjects(T, camera, { panel, marker }, frame);
const wide = inspect();
assert.ok(wide.panel.fits && wide.marker.fits);
wide.panel.bounds.forEach((px, i) => near(px, [350, 175, 450, 225][i]));
wide.marker.bounds.forEach((px, i) => near(px, [650, 125, 750, 175][i]));
camera.position.z = -1;
assert.ok(inspect().panel.fits);
assert.deepEqual(inspect().marker.warnings, ['cropped']);
camera.position.z = -2;
assert.deepEqual(inspect().marker.warnings, ['offscreen']);
camera.position.z = 0;
marker.position.x = 6.75;
assert.deepEqual(inspect().marker.warnings, ['inside margin']);
assembly.visible = false;
assert.equal(inspect().panel.fits, false);
assert.equal(inspect().panel.bounds, null);
assembly.visible = true;
const item = new T.Mesh(new T.BoxGeometry(1, 1, 1));
const box = () => frameSubjects(T, camera, { item }, frame).item;
item.position.z = -0.8;
assert.deepEqual(box().warnings, ['near plane cut']);
box().bounds.forEach((px, i) => near(px, [300, 100, 500, 300][i]));
item.position.z = -22;
assert.deepEqual(box().warnings, ['beyond far plane']);
item.position.z = 1;
assert.deepEqual(box().warnings, ['behind camera']);
assert.throws(() => frameSubjects(T, camera, {}, { ...frame, margin: 200 }));
const ortho = new T.OrthographicCamera(-4, 4, 2, -2, 0, 20);
const check = frameSubjects(T, ortho, { assembly }, frame).assembly;
check.bounds.forEach((px, i) => near(px, [300, 150, 500, 250][i]));
