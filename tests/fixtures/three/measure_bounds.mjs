import { writeFileSync } from 'node:fs';
import * as T from 'three';
import { sceneBounds } from '../../../skills/realistic/scripts/three/scene-bounds.mjs';

const parent = new T.Group();
parent.position.set(2, 0, -3.5);
const load = new T.Mesh(new T.BoxGeometry(3, 1, 2));
load.rotation.y = Math.PI / 2;
const base = new T.Mesh(new T.BoxGeometry(6, 0.5, 8));
parent.add(load, base);
load.position.y = 0.5;
base.position.y = -0.25;
const before = sceneBounds(T, { load, base });
load.position.y += 0.02;
writeFileSync(process.env.BOUNDS_OUTPUT, JSON.stringify([before, sceneBounds(T, { load, base })]));
