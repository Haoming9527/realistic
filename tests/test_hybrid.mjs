import assert from 'node:assert/strict';
import * as T from '../docs/threejs/lib/three.module.js';
import { bakeHybrid, probeMaterial } from '../skills/realistic/scripts/three/hybrid.mjs';

function plane(position, rx = 0) {
  const mesh = new T.Mesh(new T.PlaneGeometry(4, 4), new T.MeshStandardMaterial());
  mesh.position.set(...position);
  mesh.rotation.x = rx;
  return mesh;
}
const read = (bake, mesh, c) => {
  const { data } = bake.maps.get(mesh).image;
  let result = 0;
  for (let i = c; i < data.length; i += 4) result += T.DataUtils.fromHalfFloat(data[i]);
  return result * 4 / data.length;
};

// Courtyard. The sun grazes a pale wall beside colored paving.
{
  const sun = new T.DirectionalLight(0xffffff, 2);
  sun.position.set(0, 1, 0);
  const ground = plane([0, 0, 2], -Math.PI / 2);
  const wall = plane([0, 2, 0]);
  const setup = {
    sun, surfaces: [{mesh: ground, albedo: 0xff0000}, {mesh: wall, size: [5, 8]}],
    bounces: 1, samples: 128,
  };
  const red = bakeHybrid(T, setup);
  const texture = red.maps.get(wall);
  assert.equal(texture.image.width, 5);
  assert.equal(texture.image.height, 8);
  assert.equal(texture.channel, 0);
  assert.equal(texture.colorSpace, T.LinearSRGBColorSpace);
  assert.ok(read(red, wall, 0) > .1);
  assert.equal(read(red, wall, 2), 0);
  assert.deepEqual(bakeHybrid(T, setup).maps.get(wall).image.data, texture.image.data);
  setup.surfaces[0].albedo = 0x0000ff;
  const blue = bakeHybrid(T, setup);
  assert.equal(read(blue, wall, 0), 0);
  assert.equal(read(blue, wall, 2), read(red, wall, 0));
  // Occlude the key but leave the wall-to-ground path open.
  const canopy = plane([0, 5, 2], -Math.PI / 2);
  assert.equal(read(bakeHybrid(T, {...setup, blockers:[canopy]}), wall, 2), 0);
  let disposed = false;
  texture.addEventListener('dispose', () => disposed = true);
  red.dispose();
  assert.ok(disposed);
  assert.throws(() => bakeHybrid(T, {...setup, samples: 0}));
  assert.throws(() => bakeHybrid(T, {...setup, bounces: 9}));
  assert.throws(() => bakeHybrid(T, {...setup, blockers: [wall]}));
}

// Enclosed alcove. A red emitter lights the floor. Only paths through the floor
// can then reach a second downward-facing patch beside the emitter.
{
  const emitter = plane([-2, 1, 0], Math.PI / 2), receiver = plane([2, 1, 0], Math.PI / 2);
  const floor = plane([0, 0, 0], -Math.PI / 2);
  floor.scale.x = 2;
  const left = new T.Vector3(-1, .5, 0), right = new T.Vector3(1, .5, 0);
  const setup = {
    surfaces: [{mesh: emitter, emission: new T.Color(2, 0, 0)}, {mesh: receiver, size: 4}, {mesh: floor}],
    probes: [left, right], samples: 256, probeSamples: 256,
  };
  assert.equal(read(bakeHybrid(T, {...setup, bounces: 1}), receiver, 0), 0);
  const two = bakeHybrid(T, setup);
  assert.ok(read(two, receiver, 0) > .05);
  assert.equal(read(two, receiver, 1), 0);
  const indirectOnly = bakeHybrid(T, {...setup, includeDirectEmission: false});
  assert.equal(read(indirectOnly, receiver, 0), read(two, receiver, 0));
  assert.ok(indirectOnly.sample(left).coefficients[0].x < two.sample(left).coefficients[0].x);
  const l = two.sample(left), r = two.sample(right);
  assert.ok(l.coefficients[0].x > r.coefficients[0].x);
  assert.ok(l.coefficients[0].x > 0);
  const mid = two.sample(left.clone().lerp(right, 0.5));
  assert.ok(Math.abs(mid.coefficients[0].x - .5*(l.coefficients[0].x + r.coefficients[0].x)) < 1e-7);
  const divider = plane([0, .5, 0]);
  divider.rotation.y = Math.PI / 2;
  const split = bakeHybrid(T, {...setup, probes: [left], blockers: [divider]});
  assert.equal(read(split, receiver, 0), 0);
  assert.equal(split.sample(right, mid), mid);
  assert.equal(mid.coefficients[0].x, 0);
  assert.ok(split.sample(left).coefficients[0].x > 0);
  const source = new T.MeshStandardMaterial();
  const material = probeMaterial(T, source, mid);
  const shader = { uniforms: {}, fragmentShader: T.ShaderLib.standard.fragmentShader };
  material.onBeforeCompile(shader);
  assert.equal(shader.uniforms.localBounce.value, mid.coefficients);
  split.sample(left, mid);
  assert.ok(shader.uniforms.localBounce.value[0].x > 0);
  assert.ok(shader.fragmentShader.includes('getLightProbeIrradiance(localBounce'));
  assert.notEqual(source, material);
}

// A unit-radiance panel filling the hemisphere gives pi irradiance.
// Check both representations independently of the renderer's display transform.
{
  const lamp = plane([0, 0, 1], Math.PI);
  lamp.scale.setScalar(250);
  const wall = plane([0, 0, 0]);
  const at = new T.Vector3(0, 0, .5);
  const result = bakeHybrid(T, {
    surfaces: [{mesh: lamp, emission: 0xffffff}, {mesh: wall, size: 1}],
    bounces: 1, probes: [at],
  });
  assert.ok(Math.abs(read(result, wall, 0) - Math.PI) < .002);
  const normal = new T.Vector3(0, 0, 1);
  const probe = result.sample(at).getIrradianceAt(normal, new T.Vector3());
  assert.ok(Math.abs(probe.x - Math.PI) < .05);
  const indirectOnly = bakeHybrid(T, {
    surfaces: [{mesh: lamp, emission: 0xffffff}, {mesh: wall, size: 1}],
    bounces: 1, probes: [at], includeDirectEmission: false,
  });
  assert.equal(read(indirectOnly, wall, 0), 0);
  assert.equal(indirectOnly.sample(at).coefficients[0].x, 0);
}
