import * as T from 'three';

const V = T.Vector3, pi = Math.PI;

export function pottery({ scene, camera, detail, mat, mesh, box, cylinder, cord, hoop, contact, rng }) {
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
