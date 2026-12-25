import * as T from '../docs/threejs/lib/three.module.js';
import { director } from '../skills/realistic/scripts/three/director.mjs';
import {
  Response,
  meter,
  withCamera,
  readMeter,
  lensFalloff,
} from '../skills/realistic/scripts/camera/adaptation.mjs';
import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';

const output = [];
const renderer = { toneMappingExposure: 1.2 };
assert.equal(meter([[1, 0, 0]]), 0.2126);
assert.throws(() => meter([]));
const target = new T.WebGLRenderTarget(2, 1, { type: T.FloatType });
assert.equal(lensFalloff(T, target.texture, 2).uniforms.coefficient.value, 0);
assert.throws(() => lensFalloff(T, target.texture, 0));
assert.throws(() => lensFalloff(T, target.texture, 2, -1));
const mock = {
  readRenderTargetPixelsAsync(t, x, y, w, h, pixels) {
    pixels.set([1, 0, 0, 1, 90, 0, 0, 0]);
  },
};
assert.equal(await readMeter(T, mock, target), 0.2126);
await assert.rejects(readMeter(T, mock, new T.WebGLRenderTarget()));
for (const { track, levels, walking } of JSON.parse(readFileSync(0, 'utf8'))) {
  const camera = new T.PerspectiveCamera(40, 16 / 9),
    response = new Response();
  const seek = director(T, camera, track);
  const rows = levels.map((level, i) => {
    seek(i / 24);
    const state = response.step(level, i ? 1 / 24 : 0, i && walking ? 0.06 : 0);
    const position = camera.position.clone(),
      projection = camera.projectionMatrix.clone();
    const result = withCamera(renderer, camera, state, () => [
      Math.log2(renderer.toneMappingExposure / 1.2),
      camera.position.x,
      camera.position.y,
    ]);
    const project = (depth, u) =>
      withCamera(renderer, camera, state, () => new T.Vector3(0, 1.6, position.z - depth).project(camera), {
        focusM: 4,
        fStop: 2,
        u,
        v: 0.5,
      });
    assert.ok(project(4, 0).distanceTo(project(4, 0.5)) < 1e-10);
    assert.ok(project(1, 0).distanceTo(project(1, 0.5)) > 1e-4);
    assert.throws(() =>
      withCamera(renderer, camera, state, () => {
        throw Error('interrupted');
      }),
    );
    assert.equal(renderer.toneMappingExposure, 1.2);
    assert.ok(position.equals(camera.position) && projection.equals(camera.projectionMatrix));
    return result;
  });
  output.push(rows);
}
console.log('CAMCHECK=' + JSON.stringify(output));
