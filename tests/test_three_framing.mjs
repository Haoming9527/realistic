import assert from 'node:assert/strict';
import * as T from '../docs/threejs/lib/three.module.js';
import { frameSubjects, inspectJoints, inspectShadow, visibleCoverage, reflectionPoint } from '../skills/realistic/scripts/three/framing.mjs';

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

// Both the light path and oblique viewing path must reach the same patch of paving.
const yard = new T.Scene(), sun = new T.DirectionalLight(), fixture = new T.Group();
const paving = new T.Mesh(new T.PlaneGeometry(8, 8), new T.MeshStandardMaterial());
const sign = new T.Mesh(new T.BoxGeometry(0.4, 0.4, 0.4));
fixture.add(sign);
fixture.position.z = 2;
sun.position.set(0, 0, 5);
sun.castShadow = sign.castShadow = paving.receiveShadow = true;
yard.add(sun, paving, fixture);
lens.position.set(3, 0, 3);
lens.lookAt(0, 0, 0);
const probe = (caster = fixture) => inspectShadow(T, lens, yard, {
  light: sun, receiver: paving, point: new T.Vector3(), caster
});
assert.ok(probe().ok && probe(sign).ok);
const film = new T.Mesh(new T.PlaneGeometry(8, 8));
film.name = 'reflection';
film.position.z = 0.001;
yard.add(film);
assert.equal(probe().mask, 'reflection');
film.visible = false;
assert.ok(probe().ok);
sign.material.visible = false;
assert.ok(probe().warnings.includes('caster material or castShadow disabled'));
sign.material.visible = true;
sign.castShadow = sun.castShadow = paving.receiveShadow = false;
assert.equal(probe().warnings.length, 3);
sign.castShadow = sun.castShadow = paving.receiveShadow = true;
sun.shadow.camera.near = 4;
assert.ok(probe().warnings.includes('caster outside shadow camera'));
sun.shadow.camera.near = 0.5;
sun.shadow.camera.far = 4;
assert.ok(probe().warnings.includes('receiver outside shadow camera'));
sun.shadow.camera.far = 20;
fixture.position.x = -2;
assert.deepEqual(probe().warnings, ['caster missed']);

// All bounds fit, but only the foreground surface reaches the camera.
const set = new T.Scene(), backWall = new T.Mesh(new T.PlaneGeometry(4, 2));
const panel = new T.Mesh(new T.PlaneGeometry(2, 2));
backWall.position.z = -3;
panel.position.z = -1;
set.add(backWall, panel);
const sample = opts => visibleCoverage(T, lens2, set, { backWall, panel }, {columns: 8, rows: 4, ...opts});
assert.deepEqual(sample(), {samples: 32, counts: {backWall: 16, panel: 16}, background: 0, other: 0});
assert.equal(sample({through: [panel]}).counts.backWall, 32);
panel.scale.x = 2;
assert.equal(sample().counts.backWall, 0);
panel.position.z = -0.05;
assert.equal(sample().counts.backWall, 32);
backWall.visible = false;
assert.equal(sample().background, 32);
assert.throws(() => sample({columns: 0}));
assert.throws(() => sample({rows: 1e8}));

lens.position.set(0, 2, 5);
lens.lookAt(0, 0, 0);
const floorPlane = new T.Plane(new T.Vector3(0, -2, 0), 0);
const target = new T.Vector3(0, 2, -5);
const reflected = reflectionPoint(T, lens, target, floorPlane);
assert.ok(reflected.inFrame && reflected.point.length() < 1e-9);
assert.equal(floorPlane.normal.y, -2);
assert.equal(target.y, 2);
assert.ok(reflectionPoint(T, lens, target, new T.Plane(new T.Vector3(1, 0, 0), -1))
  .point.distanceTo(new T.Vector3(1, 2, 0)) < 1e-9);
lens.lookAt(0, 2, 10);
assert.equal(reflectionPoint(T, lens, target, floorPlane).inFrame, false);
assert.throws(() => reflectionPoint(T, lens2, target, floorPlane));
assert.throws(() => reflectionPoint(T, lens, new T.Vector3(0, -1, 0), floorPlane));
assert.throws(() => reflectionPoint(T, lens, target, new T.Plane(new T.Vector3(), 0)));
