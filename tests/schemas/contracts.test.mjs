import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import Ajv from 'ajv';
import * as T from 'three';
import { sceneBounds } from '../../skills/realistic/scripts/three/scene-bounds.mjs';
import { director } from '../../skills/realistic/scripts/three/director.mjs';

const ajv = new Ajv({ strict: true });
function schema(name) {
  const url = new URL(`../../skills/realistic/schemas/${name}.schema.json`, import.meta.url);
  return ajv.compile(JSON.parse(readFileSync(url, 'utf8')));
}

test('world bounds from the installed Three.js helper use Z-up metres', () => {
  const validate = schema('scene-bounds');
  const load = new T.Mesh(new T.BoxGeometry(200, 100, 300));
  load.position.set(200, 50, -350);
  const bounds = sceneBounds(T, { load }, 0.01);
  assert.ok(validate(bounds), ajv.errorsText(validate.errors));
  assert.deepEqual(bounds.objects, [{ id: 'load', min: [1, 2, 0], max: [3, 5, 1] }]);
  for (const change of [{ id: ' ' }, { min: [1, 2] }, { max: [1, null, 2] }, { extra: 2 }]) {
    assert.equal(validate({ objects: [{ ...bounds.objects[0], ...change }] }), false);
  }
});

test('geometry guide examples and all four kinds of checks', () => {
  const guide = readFileSync(new URL('../../skills/realistic/references/scene/geometry-check.md', import.meta.url), 'utf8');
  const [bounds, plan] = [...guide.matchAll(/```json\s+([^`]+)```/g)].map(m => JSON.parse(m[1]));
  assert.ok(schema('scene-bounds')(bounds));
  const validate = schema('geometry-checks');
  assert.ok(validate(plan), ajv.errorsText(validate.errors));
  for (const check of plan.checks) {
    assert.equal(validate({ checks: [{ ...check, a: '' }] }), false);
    assert.equal(validate({ checks: [{ ...check, extra: 1 }] }), false);
  }
  const contact = plan.checks.find(c => c.kind === 'contact');
  for (const change of [{ axis: 'up' }, { tolerance: -1 }, { min_coverage: 1.1 }]) {
    assert.equal(validate({ checks: [{ ...contact, ...change }] }), false);
  }
});

test('camera track drives the shipped director', () => {
  const validate = schema('camera-track');
  const frame = { frame: 1, eye: [2, -4, 3], target: [0, 0, 1], lens_mm: 42 };
  const track = { size: [640, 360], sensor_width_mm: 36, anchors: { rim: frame.target }, frames: [frame] };
  assert.ok(validate(track), ajv.errorsText(validate.errors));
  const camera = new T.PerspectiveCamera(45, 640 / 360);
  director(T, camera, track)(0);
  assert.deepEqual(camera.position.toArray(), [2, 3, 4]);
  assert.ok(Math.abs(new T.Vector3(0, 1, 0).project(camera).x) < 1e-9);
  for (const change of [{ size: [0, 1] }, { anchors: {} }, { frames: [] }, { sensor_width_mm: '36' }]) {
    assert.equal(validate({ ...track, ...change }), false);
  }
  for (const change of [{ lens_mm: 0 }, { frame: 1.5 }, { eye: [1, 2] }, { cut: 0 }]) {
    assert.equal(validate({ ...track, frames: [{ ...frame, ...change }] }), false);
  }
});

test('materials and daylight directions have unambiguous inputs', () => {
  const validate = schema('scene-look');
  const brass = { base_color: [0.8, 0.5, 0.2], roughness: 0.31, metalness: 1 };
  assert.ok(validate({ materials: { brass }, toward_sun: [-1, 2, 3] }));
  for (const bad of [{}, { materials: {} }, { toward_sun: [0, 1, 0] }, { lux: -2 }]) {
    assert.equal(validate(bad), false);
  }
  for (const change of [{ base_color: '#fff' }, { metalness: true }, { roughness: 1.1 }]) {
    assert.equal(validate({ materials: { brass: { ...brass, ...change } } }), false);
  }
});
