// Fixed geometry, camera and sun direction in each pair. Only lighting and materials change.
import * as T from 'three';
import { Reflector } from './lib/Reflector.js';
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
function pottery() {
  const plaster = mat('concrete', 0xe2d6bf, 0.9, 0, { tile: [3, 2], wear: 0.2 });
  const trim = mat('paint', 0x476460, 0.55, 0, { wear: 0.4 });
  const wood = mat('wood', 0x8f5934, 0.51, 0, { tile: [3, 0.33] });
  const beech = mat('wood', 0xc58e5c, 0.64, 0, { tile: [1, 0.4] });
  const bisque = mat('terracotta', 0xbb6743, 0.82);
  const teal = mat('glaze', 0x237978, 0.21);
  const porcelain = mat('glaze', 0xe6dcc4, 0.26);
  const dark = mat('glaze', 0x2f3c4b, 0.28);
  const brass = mat('brass', 0xbb853f, 0.36, 0.75);
  const height = 0.81,
    feet = [];
  box(plaster, 0, 1.4, -1.36, 4.6, 3, 0.15);
  box(plaster, -1.6, 0.43, 0, 0.14, 0.86, 4);
  box(plaster, -1.6, 2.76, 0, 0.14, 0.6, 4);
  for (const z of [-1, 1.5]) box(plaster, -1.6, 1.66, z, 0.14, 1.6, 0.7);
  for (let z = -0.65; z < 1.2; z += 0.45) box(trim, -1.58, 1.66, z, 0.09, 0.16e1, 0.036, 0.004);
  for (const y of [0.86, 1.57, 2.46]) box(trim, -1.58, y, 0.25, 0.095, 0.055, 1.8, 0.006);
  box(beech, -1.53, 0.86, 0.25, 0.39, 0.052, 1.98, 0.005);
  // Slightly out-of-true profiles, hollow walls and unglazed feet.
  function vessel(m, x, y, z, r, h, shape = 'jug') {
    const profiles = {
      jug: [
        [0.57, 0],
        [0.64, 0.06],
        [0.93, 0.31],
        [1, 0.56],
        [0.94, 0.71],
        [0.51, 0.87],
        [0.4, 0.95],
        [0.44, 0.99],
      ],
      cup: [
        [0.68, 0],
        [0.79, 0.1],
        [0.94, 0.49],
        [1, 0.99],
      ],
      bowl: [
        [0.4, 0],
        [0.47, 0.1],
        [0.83, 0.52],
        [1, 0.99],
      ],
      urn: [
        [0.45, 0],
        [0.89, 0.21],
        [1, 0.39],
        [0.78, 0.62],
        [0.39, 0.82],
        [0.35, 0.96],
        [0.46, 0.99],
      ],
    };
    const profile = profiles[shape];
    const path = new T.SplineCurve(profile.map(([a, b]) => new T.Vector2(a * r, b * h))).getPoints(54);
    const rim = path.at(-1);
    const geo = new T.LatheGeometry(
      [
        ...path,
        new T.Vector2(rim.x - 0.004, h),
        ...path
          .slice(3)
          .reverse()
          .map((p) => new T.Vector2(p.x - 0.009, p.y)),
        new T.Vector2(0, h * 0.05),
      ],
      80,
    );
    const pos = geo.attributes.position;
    for (let i = 0; i < pos.count; i++) {
      const f = 1 + 0.004 * Math.sin(pos.getY(i) * 440) + 0.01 * Math.sin(pos.getZ(i) * 34);
      pos.setX(i, pos.getX(i) * f);
      pos.setZ(i, pos.getZ(i) * f);
    }
    geo.computeVertexNormals();
    // Share shading across the duplicated UV seam.
    const a = geo.attributes.normal,
      count = pos.count / 81;
    for (let i = 0; i < count; i++) {
      const j = i + count * 80;
      const normal = new V().fromBufferAttribute(a, i).add(new V().fromBufferAttribute(a, j)).normalize();
      a.setXYZ(i, ...normal);
      a.setXYZ(j, ...normal);
    }
    if (y === height) feet.push([x, z, r * profile[0][0]]);
    mesh(geo, m, x, y + 0.01, z);
    cylinder(bisque, x, y + 0.005, z, r * profile[0][0], 0.01);
    hoop(bisque, x, y + 0.01 + rim.y, z, rim.x - 0.004, 0.003);
    if (shape === 'jug')
      cord(m, 0.014, [
        [x + 0.41 * r, y + 0.89 * h, z],
        [x + 1.27 * r, y + 0.86 * h, z],
        [x + 1.28 * r, y + 0.61 * h, z],
        [x + 0.92 * r, y + 0.41 * h, z],
      ]);
  }
  for (let i = 0; i < 7; i++) box(wood, -0.1, height - 0.046, (i - 3) * 0.207, 2.85, 0.092, 0.205, 0.003);
  for (const y of [0.72, 1.31, 1.9]) {
    box(wood, 0, y, -1, 3.1, 0.055, 0.395, 0.005);
    for (let j = 0; j < 7; j++) {
      const m = [bisque, porcelain, dark, teal][Math.floor(rng() * 4)];
      vessel(
        m,
        -1.18 + 0.39 * j,
        y + 0.0275,
        -1 + 0.06 * rng(),
        0.086 + 0.04 * rng(),
        0.17 + 0.23 * rng(),
        j % 2 ? 'urn' : 'cup',
      );
    }
  }
  for (const x of [-1.4, -0.28, 0.84, 1.47]) box(wood, x, 1.31, -1.23, 0.075, 2.62, 0.07, 0.005);
  box(wood, 0, 0.63, 0.625, 2.56, 0.18, 0.06, 0.006);
  for (const x of [-1.29, 1.19]) box(wood, x, 0.36, 0.6, 0.12, 0.72, 0.115, 0.008);
  cylinder(beech, -0.22, height + 0.021, 0.05, 0.3, 0.042);
  hoop(wood, -0.22, height + 0.041, 0.05, 0.275, 0.003);
  vessel(teal, -0.22, height + 0.042, 0.05, 0.192, 0.48);
  vessel(bisque, -0.65, height, -0.17, 0.182, 0.57, 'urn');
  vessel(porcelain, 0.49, height, -0.29, 0.14, 0.29, 'cup');
  vessel(dark, 0.36, height, 0.27, 0.19, 0.131, 'bowl');
  vessel(porcelain, -0.73, height, 0.32, 0.117, 0.085, 'bowl');
  for (let i = 0; i < 4; i++) vessel(bisque, 0.99, height + 0.045 * i, -0.1, 0.158, 0.115, 'bowl');
  for (let i = 0; i < 9; i++) {
    const a = i * 2.4,
      dx = Math.cos(a),
      dz = Math.sin(a),
      x = 0.49 + dx * 0.146,
      z = -0.29 + dz * 0.146;
    const end = height + 0.36 + 0.16 * rng();
    cord(beech, 0.008, [
      [0.49 + dx * 0.062, height + 0.08, -0.29 + dz * 0.062],
      [x, end, z],
    ]);
    cord(brass, 0.009, [
      [x, end, z],
      [x + dx * 0.011, end + 0.045, z + dz * 0.011],
    ]);
    cord(wood, 0.009, [
      [x + dx * 0.011, end + 0.045, z + dz * 0.011],
      [x + dx * 0.021, end + 0.086, z + dz * 0.021],
    ]);
  }
  for (let i = 0; i < 3; i++)
    box(beech, -0.14 + 0.04 * i, height + 0.008, 0.49 + 0.04 * i, 0.33, 0.016, 0.027, 0.007).rotation.y =
      0.14 - i * 0.12;
  for (let i = 0; i < 44; i++) {
    const r = 0.002 + rng() ** 3 * 0.008;
    mesh(
      new T.DodecahedronGeometry(r),
      bisque,
      -0.4 + rng() * 0.56,
      height + r * 0.63,
      0.36 + rng() * 0.1,
    ).scale.y = 0.8;
  }
  contact(-0.1, height, 0, 2.85, 1.44, (ctx) => {
    for (const [x, z, r] of [...feet, [-0.22, 0.05, 0.3]]) {
      ctx.beginPath();
      ctx.arc(x, z, r, 0, 2 * pi);
      ctx.fill();
    }
  });
  contact(-0.22, height + 0.042, 0.05, 0.55, 0.55, (ctx) => {
    ctx.beginPath();
    ctx.arc(-0.22, 0.05, 0.115, 0, 2 * pi);
    ctx.fill();
  });
  camera.position.set(...(detail ? [-0.1, 1.29, 1.55] : [1.12, 1.53, 2.84]));
  camera.lookAt(...(detail ? [-0.04, 1.067, 0.1] : [-0.17, 1.11, 0]));
}

function harbor() {
  const quay = mat('concrete', 0x797772, 0.38, 0, { tile: [2, 3], wet: 0.68, wear: 0.6 });
  const curb = mat('stone', 0x979289, 0.46, 0, { wet: 0.55 });
  const steel = mat('iron', 0x493e33, 0.45, 0.74, { wear: 0.68, wet: 0.22 });
  const paint = mat('paint', 0xe4a323, 0.37, 0.15, { wear: 0.49, tile: [3, 0.7] });
  const hawser = mat('wood', 0x996541, 0.75, 0, { tile: [1, 12] });
  const white = mat('paint', 0xe3dfcf, 0.38, 0.08, { wear: 0.23 });
  const blue = mat('paint', 0x215965, 0.34, 0.26, { wear: 0.4 });
  const red = mat('paint', 0xbc4029, 0.49, 0.1, { wear: 0.38 });
  const black = new T.MeshStandardMaterial({ color: 0x1b2024, roughness: 0.73 });
  const windows = new T.MeshStandardMaterial({ color: 0x243c42, roughness: 0.1, metalness: 0.32 });
  scene.fog = new T.FogExp2(0xb8c7cb, 0.026);
  for (let i = -6; i <= 6; i++) {
    box(quay, i * 2.09, -0.38, 1.31, 2.086, 0.76, 4, 0.008);
    box(curb, i * 2.09, -0.36, -0.9, 2.085, 0.795, 0.41, 0.018);
    box(paint, i * 2.09, 0.002, -0.587, 1.25, 0.004, 0.06, 0.002);
  }
  // Cast-iron bollard bolted to a base, plus one recessed drain.
  const x = -0.51;
  box(steel, x, 0.04, 0, 0.79, 0.08, 0.68, 0.035);
  for (const dx of [-0.29, 0.29])
    for (const dz of [-0.24, 0.24]) {
      cylinder(steel, x + dx, 0.089, dz, 0.049, 0.018);
      cylinder(steel, x + dx, 0.118, dz, 0.039, 0.04, 0.039, 6);
      cylinder(steel, x + dx, 0.144, dz, 0.022, 0.012);
    }
  cylinder(steel, x, 0.115, 0, 0.282, 0.072, 0.21);
  cylinder(steel, x, 0.325, 0, 0.21, 0.35, 0.194);
  cylinder(steel, x, 0.52, 0, 0.194, 0.052, 0.285);
  cylinder(paint, x, 0.59, 0, 0.285, 0.09, 0.286);
  cylinder(paint, x, 0.659, 0, 0.286, 0.05, 0.232);
  hoop(steel, x, 0.55, 0, 0.28, 0.009);
  box(black, 1.63, 0.002, 0.38, 0.32, 0.003, 0.53);
  for (let i = -5; i <= 5; i++) box(steel, 1.63, 0.006, 0.38 + i * 0.051, 0.32, 0.008, 0.026, 0.003);
  function rope(points) {
    const curve = new T.CatmullRomCurve3(points.map((p) => new V(...p)));
    const n = Math.ceil(curve.getLength() * 38);
    const frames = curve.computeFrenetFrames(n, false);
    const path = curve.getSpacedPoints(n);
    contact(0, 0, 0.73, 4, 2.7, (ctx) => {
      ctx.beginPath();
      ctx.lineWidth = 0.089;
      ctx.lineCap = 'round';
      for (const p of path) {
        if (p.y > 0.1) ctx.moveTo(p.x, p.z);
        else ctx.lineTo(p.x, p.z);
      }
      ctx.stroke();
      ctx.fillRect(x - 0.395, -0.34, 0.79, 0.68);
    });
    for (let k = 0; k < 3; k++) {
      const strands = path.map((p, i) => {
        const a = i * 0.93 + (k * 2 * pi) / 3;
        return p
          .clone()
          .addScaledVector(frames.normals[i], Math.cos(a) * 0.016)
          .addScaledVector(frames.binormals[i], Math.sin(a) * 0.016);
      });
      mesh(new T.TubeGeometry(new T.CatmullRomCurve3(strands), n, 0.021, 7), hawser, 0, 0, 0);
      mesh(new T.SphereGeometry(0.021, 12, 8), hawser, ...strands.at(-1));
    }
  }
  const path = [
    [-3, 0.04, 1.66],
    [-0.69, 0.047, 0.62],
    [-0.34, 0.18, 0.36],
  ];
  for (let i = 0; i <= 48; i++) {
    const a = -0.5 * pi + (i * pi) / 10;
    path.push([x - 0.249 * Math.cos(a), 0.194 + i * 0.0039, -0.249 * Math.sin(a)]);
  }
  path.push([x + 0.23, 0.38, 0.18], [-0.06, 0.25, 0.39], [0.38, 0.05, 0.14]);
  for (let i = 0; i <= 80; i++) {
    const a = pi * 0.75 - (i * pi) / 10,
      r = 0.48 - i * 0.00405;
    path.push([0.77 + r * Math.cos(a), 0.038, 0.405 - r * Math.sin(a)]);
  }
  rope(path);
  for (let i = 0; i < 120; i++) {
    const r = 0.004 + rng() ** 4 * 0.014;
    const o = mesh(new T.DodecahedronGeometry(r), i % 2 ? curb : steel, rng() * 4 - 2, 0.002, rng() * 1.42 - 0.58);
    o.scale.y = 0.24;
    o.rotation.y = i;
  }
  // Rippled water geometry and the same view-dependent reflections in both runs.
  const water = new Reflector(new T.PlaneGeometry(120, 110), {
    textureWidth: 960,
    textureHeight: 540,
    multisample: 0,
    clipBias: 0.002,
  });
  water.rotation.x = -pi / 2;
  water.position.set(0, -0.79, -45);
  scene.add(water);
  const wm = water.material;
  wm.vertexShader = 'varying vec2 meter;\n' + wm.vertexShader.replace('vUv =', 'meter=position.xy; vUv =');
  wm.fragmentShader =
    'varying vec2 meter;\n' +
    wm.fragmentShader.replace(
      'vec4 base = texture2DProj( tDiffuse, vUv );',
      `
      vec2 q=meter;
      float wave=sin(q.y*13.+sin(3.*q.x+q.y))*.53+sin(q.y*37.+q.x*4.)*.36+sin(q.y*97.-q.x*9.)*.17;
      vec2 uv=vUv.xy/vUv.w+vec2(.007,.046)*wave;
      vec4 base=texture2D(tDiffuse,uv);
      base.rgb=mix(vec3(.052,.1,.12),base.rgb,.38+.15*wave);
    `,
    );
  wm.uniforms.color.value.setRGB(0.5, 0.5, 0.5);
  // A small trawler across the channel.
  const hull = new T.Group();
  function aboard(o) {
    hull.add(o);
    return o;
  }
  function cabin(m, a, b, c, w, h, d, r = 0.016) {
    return aboard(box(m, a, b, c, w, h, d, r));
  }
  function tube(m, r, points) {
    return aboard(cord(m, r, points));
  }
  const outline = new T.Shape();
  outline.moveTo(-4.8, -1.36);
  outline.lineTo(2.1, -1.36);
  outline.bezierCurveTo(3, -1.36, 4.44, -0.65, 5.07, 0);
  outline.bezierCurveTo(4.44, 0.65, 3, 1.36, 2.1, 1.36);
  outline.lineTo(-4.8, 1.36);
  outline.closePath();
  function plank(m, y, h, w) {
    const o = aboard(
      mesh(new T.ExtrudeGeometry(outline, { depth: h, bevelSize: 0.03, bevelThickness: 0.02 }), m, 0, y, 0),
    );
    o.rotation.x = -pi / 2;
    o.scale.y = w;
  }
  plank(red, -0.39, 0.55, 0.96);
  plank(blue, 0.16, 0.81, 1);
  plank(white, 0.98, 0.11, 1);
  plank(black, 1.1, 0.08, 1.03);
  cabin(white, -0.14, 1.66, 0, 3.1, 1.08, 2.13);
  cabin(white, -0.14, 2.57, 0, 3.35, 0.98, 2.37);
  cabin(blue, -0.14, 3.11, 0, 3.63, 0.14, 2.62);
  for (let i = -2; i <= 2; i++) {
    cabin(windows, i * 0.62 - 0.14, 2.61, 1.2, 0.53, 0.64, 0.026);
    if (i % 2 === 0) cabin(windows, i * 0.59 - 0.14, 1.75, 1.07, 0.31, 0.29, 0.023);
    const a = i * 1.77 - 0.5;
    if (i !== 2) {
      const tire = aboard(hoop(black, a, 0.5, 1.49, 0.283, 0.111));
      tire.rotation.x = 0;
      tube(hawser, 0.024, [
        [a - 0.14, 1.17, 1.35],
        [a, 0.72, 1.47],
        [a + 0.14, 1.17, 1.35],
      ]);
    }
  }
  for (const z of [-0.72, 0, 0.72]) cabin(windows, 1.55, 2.6, z, 0.026, 0.66, 0.62);
  for (const a of [-2.93, 2.75, 3.48]) aboard(cylinder(red, a, 1.43, 0.65, 0.241, 0.46));
  cabin(blue, -0.94, 3.87, -0.6, 0.6, 1.43, 0.62);
  cabin(black, -0.94, 4.61, -0.6, 0.69, 0.16, 0.69);
  const lifesaver = aboard(hoop(red, -1.35, 1.64, 1.17, 0.315, 0.081));
  lifesaver.rotation.x = 0;
  for (let i = 0; i < 10; i++)
    tube(white, 0.016, [
      [i * 0.89 - 4.58, 1.1, 1.3],
      [i * 0.89 - 4.58, 1.63, 1.3],
    ]);
  tube(white, 0.024, [
    [-4.58, 1.63, 1.3],
    [3.42, 1.63, 1.3],
  ]);
  tube(paint, 0.052, [
    [0.53, 3.16, 0],
    [0.53, 5.87, 0],
  ]);
  tube(white, 0.034, [
    [-0.37, 4.94, 0],
    [1.4, 4.94, 0],
  ]);
  for (const a of [-4.7, 4.7])
    tube(black, 0.013, [
      [a, 1.4, 0],
      [a * 0.5, 3.4, 0],
      [0.53, 5.67, 0],
    ]);
  hull.position.set(1.97, -0.78, -9.66);
  hull.rotation.y = -0.22;
  scene.add(hull);
  box(curb, 0, -0.85, -35, 115, 1.7, 10);
  for (let j = -7; j <= 7; j++) {
    const h = 2 + rng() * 4;
    box(j % 3 ? quay : blue, j * 6, h / 2, -34, 5.97, h, 6);
    for (let k = -2; k <= 2; k++) box(windows, j * 6 + k, h - 0.9, -30.99, 0.76, 0.77, 0.024);
  }
  for (let j = -2; j <= 2; j++) {
    const a = 16 * j - 6;
    box(steel, a, 5, -31, 0.55, 10, 0.64);
    box(paint, a, 10, -31, 2.3, 1.6, 2);
    box(windows, a, 10.31, -29.98, 1.88, 0.68, 0.1);
    for (const offset of [-0.25, 0.25])
      cord(paint, 0.1, [
        [a, 10 + offset, -31],
        [a + 7, 15 + offset, -31],
      ]);
    cord(steel, 0.029, [
      [a + 7, 15, -31],
      [a + 7, 8, -31],
    ]);
    cord(steel, 0.065, [
      [a - 1, 10, -31],
      [a, 13, -31],
      [a + 7, 15, -31],
    ]);
  }
  camera.position.set(...(detail ? [-0.05, 1.13, 1.57] : [1.09, 1.17, 3.34]));
  camera.lookAt(...(detail ? [-0.07, 0.31, 0.04] : [-0.12, 0.73, 0]));
}
if (room) pottery();
else harbor();
renderer.render(scene, camera);
