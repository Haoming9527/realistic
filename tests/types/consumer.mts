// Resolve the declarations next to the installed modules, without importing src/.
import * as T from 'three';
import type { Reflector } from 'three/addons/objects/Reflector.js';
import { lightScene, surface, contactShade } from '../../skills/realistic/scripts/three/kit.mjs';
import { pbrMaterial } from '../../skills/realistic/scripts/three/pbr-maps.mjs';
import { puddles } from '../../skills/realistic/scripts/three/puddles.mjs';
import { bakeBounce } from '../../skills/realistic/scripts/three/bounce.mjs';
import { bakeHybrid, probeMaterial } from '../../skills/realistic/scripts/three/hybrid.mjs';
import { sceneBounds } from '../../skills/realistic/scripts/three/scene-bounds.mjs';
import { director } from '../../skills/realistic/scripts/three/director.mjs';
import { frameSubjects, visibleCoverage } from '../../skills/realistic/scripts/three/framing.mjs';
import { walk } from '../../skills/realistic/scripts/three/walk.mjs';
import { Response, meter, withCamera } from '../../skills/realistic/scripts/camera/adaptation.mjs';
import { loadSite } from '../../skills/realistic/scripts/geo/load_site.mjs';

declare const renderer: T.WebGLRenderer;
declare const reflector: Reflector;
const scene = new T.Scene();
const camera = new T.PerspectiveCamera();
const { sun } = lightScene(T, renderer, scene, { look: 'overcast', sun: [1, 2, 3] });
const paint = surface(T, { kind: 'paint', wetMask: (u, v) => u * v });
const floor = new T.Mesh(new T.PlaneGeometry(2, 3), paint);
const wall = new T.Mesh(new T.PlaneGeometry(), pbrMaterial(T, { normal: new T.Texture() }));
scene.add(floor, wall, contactShade(T), puddles(reflector));
const { objects } = sceneBounds(T, { floor });
const x: number = objects[0].min[0];
const frame = { frame: 0, eye: [1, -5, 1], target: [0, 0, 1], lens_mm: 35 } as const;
director(T, camera, { frames: [frame], sensor_width_mm: 36 })(0);
frameSubjects(T, camera, { wall }, { width: 640, height: 360 }).wall.warnings;
const hits = visibleCoverage(T, camera, scene, { floor, wall }).counts;
const n: number = hits.wall;
const controls = walk(camera, renderer.domElement, { allow: (x, z, radius) => x + z > radius });
const state = new Response().step(meter([[0, 0, 1]]), 1 / 24, controls.update(1 / 24));
withCamera(renderer, camera, state, () => renderer.render(scene, camera));
paint.lightMap = bakeBounce(T, { sun, donor: wall, receiver: floor, size: [4, 8] });
const bake = bakeHybrid(T, { surfaces: [{ mesh: floor, size: 16 }, { mesh: wall }], sun });
paint.copy(probeMaterial(T, paint, bake.sample(new T.Vector3())));
loadSite(T, { units: 'ENU metres', origin: [0, 0, 0], objects: [] });

// These calls must fail type checking, even if a declaration accidentally widens.
// @ts-expect-error Unknown lighting preset
lightScene(T, renderer, scene, { look: 'daylite' });
// @ts-expect-error Sun directions require three components
lightScene(T, renderer, scene, { sun: [0, 1] });
// @ts-expect-error Material typo
surface(T, { roughnes: 0.2 });
// @ts-expect-error Choose normal or height
pbrMaterial(T, { normal: new T.Texture(), height: new T.Texture() });
// @ts-expect-error Only named subjects may be queried
hits.ceiling;
// @ts-expect-error A footprint check is required
walk(camera, renderer.domElement, { speed: 4 });
// @ts-expect-error A perspective camera is required
director(T, new T.OrthographicCamera(), { frames: [frame], sensor_width_mm: 36 });
// @ts-expect-error Mesh geometry must be wrapped in an Object3D
sceneBounds(T, { floor: floor.geometry });
