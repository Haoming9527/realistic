import assert from 'node:assert/strict';
import * as T from '../docs/threejs/lib/three.module.js';
import { frameSubjects, inspectJoints } from '../skills/realistic/scripts/three/framing.mjs';

// A mooring line wraps only around the back of a post. Both bounds fit either way.
const dock = new T.Scene(), mooring = new T.Group();
const post = new T.Mesh(new T.CylinderGeometry(0.38, 0.38, 1.8, 32));
post.name = 'post';
const line = new T.Mesh(new T.TorusGeometry(0.41, 0.03, 12, 32, Math.PI));
line.rotation.x = -Math.PI / 2;
mooring.add(post, line);
mooring.position.set(2, 0, -3);
dock.add(mooring);
const lens = new T.PerspectiveCamera(55, 1.5, 0.1, 30);
const wrap = { mesh: line, point: new T.Vector3(0, 0.41, 0), tolerance: 0.032 };
const look = z => {
  lens.position.set(2, 0, z);
  lens.lookAt(mooring.position);
  const frame = frameSubjects(T, lens, { post, line }, { width: 900, height: 600 });
  assert.ok(frame.post.fits && frame.line.fits);
  return inspectJoints(T, lens, dock, { wrap }).wrap;
};
assert.deepEqual(look(0), { visible: false, reason: 'other mesh', hit: 'post' });
assert.ok(look(-6).visible);
assert.deepEqual(wrap.point.toArray(), [0, 0.41, 0]);

// The rear hinge of a cabinet is hidden by the front of the very same fitting.
const room = new T.Scene(), lens2 = new T.OrthographicCamera(-2, 2, 1, -1, 0.5, 10);
const hinge = new T.Mesh(new T.BoxGeometry(0.4, 0.2, 0.1));
hinge.position.set(1, 0, -2);
const door = new T.Mesh(new T.BoxGeometry(0.7, 1, 0.05));
door.position.set(1, 0, -1);
room.add(hinge, door);
const front = { mesh: hinge, point: new T.Vector3(0, 0, 0.05), tolerance: 0.001 };
const back = { ...front, point: new T.Vector3(0, 0, -0.05) };
const check = () => inspectJoints(T, lens2, room, { front, back });
assert.equal(check().front.reason, 'other mesh');
door.layers.set(1);
assert.ok(check().front.visible);
assert.equal(check().back.reason, 'wrong surface');
door.layers.set(0);
door.position.z = -0.1;
assert.ok(check().front.visible); // occluder outside near plane
hinge.position.x = 3;
assert.equal(check().front.reason, 'outside frame');
hinge.visible = false;
assert.equal(check().front.reason, 'inactive mesh');
assert.throws(() => inspectJoints(T, lens2, room, { bad: { ...front, tolerance: Infinity } }));
