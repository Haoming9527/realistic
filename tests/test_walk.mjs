import assert from 'node:assert/strict';
import * as T from '../docs/threejs/lib/three.module.js';
import { walk } from '../skills/realistic/scripts/three/walk.mjs';

const win = new EventTarget();
const doc = Object.assign(new EventTarget(), { defaultView: win });
const canvas = Object.assign(new EventTarget(), {
  ownerDocument: doc,
  style: { touchAction: 'auto' },
  getBoundingClientRect: () => ({ left: 0, width: 800 }),
  setPointerCapture() {},
});
const send = (target, kind, data) =>
  target.dispatchEvent(Object.assign(new Event(kind, { cancelable: true }), data));
const camera = new T.PerspectiveCamera();
camera.position.set(0, 1.6, 0);
const p = camera.position;
const allow = (x, z, radius) => Math.abs(x) + radius <= 1 && z - radius >= -1;
const key = (code) => send(win, 'keydown', { code });
const near = (a, b) => assert.ok(Math.abs(a - b) < 1e-8, a + ' vs ' + b);
assert.throws(() => walk(camera, canvas, { allow: () => false }));
assert.throws(() => walk(camera, canvas, { allow, speed: 1e20 }));
const motion = walk(camera, canvas, { allow, speed: 2 });
assert.equal(canvas.style.touchAction, 'none');
key('KeyW');
near(motion.update(200), 0.16);
near(motion.update(0), 0);
for (let i = 0; i < 20; i++) motion.update(0.05);
assert.ok(p.z >= -0.75 && p.z < -0.65);
near(motion.update(0.05), 0);
key('KeyD');
motion.update(0.05); // A smaller diagonal step can still fit before reaching the wall.
const wall = p.z,
  x = p.x;
const delta = motion.update(0.05);
near(delta, p.x - x);
near(delta, 0.1 / Math.SQRT2);
near(wall, p.z);
near(p.y, 1.6);
send(win, 'blur');
near(motion.update(0.05), 0);
key('ArrowRight');
motion.update(0.04);
assert.ok(camera.rotation.y < 0);
key('KeyR');
near(camera.rotation.y, 0);
near(p.z, 0);
near(p.x, 0);
const touch = (pointerId, clientX, clientY) => ({
  pointerId,
  clientX,
  clientY,
  button: 0,
  pointerType: 'touch',
});
send(canvas, 'pointerdown', touch(1, 120, 300));
send(canvas, 'pointerdown', touch(2, 600, 300));
send(canvas, 'pointermove', touch(1, 120, 244));
send(canvas, 'pointermove', touch(2, 700, 250));
near(motion.update(0.05), 0.1);
assert.ok(p.x > 0 && p.z < 0 && camera.rotation.x > 0);
send(canvas, 'pointercancel', touch(1, 120, 244));
near(motion.update(0.05), 0);
key('KeyS');
send(doc, 'visibilitychange');
near(motion.update(0.05), 0);
motion.setEnabled(false);
key('KeyW');
motion.setEnabled(true);
near(motion.update(0.05), 0);
motion.dispose();
assert.equal(key('KeyD'), true);
assert.equal(canvas.style.touchAction, 'auto');
