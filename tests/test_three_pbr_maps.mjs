import assert from 'node:assert/strict';
import * as T from './vendor/three/three.module.js';
import { pbrMaterial } from '../skills/realistic/scripts/three/pbr-maps.mjs';

const tex = () => new T.DataTexture(new Uint8Array([30, 80, 140, 255]), 1, 1);
const baseColor = tex(), orm = tex(), normal = tex();
orm.colorSpace = T.SRGBColorSpace;
orm.repeat.set(3, 2);
const finish = pbrMaterial(T, { baseColor, orm, normal, emissive: baseColor }, {
  normalFormat: 'directx', normalScale: 0.7, aoMapIntensity: 0.6,
});
assert.equal(finish.type, 'MeshStandardMaterial');
assert.equal(finish.map.colorSpace, T.SRGBColorSpace);
assert.equal(finish.emissiveMap, finish.map);
assert.equal(finish.emissive.getHex(), 0xffffff);
assert.equal(finish.aoMapIntensity, 0.6);
assert.equal(finish.aoMap, finish.roughnessMap);
assert.equal(finish.aoMap, finish.metalnessMap);
assert.equal(finish.roughness, 1);
assert.equal(finish.metalness, 1);
assert.equal(finish.aoMap.colorSpace, T.NoColorSpace);
assert.deepEqual(finish.aoMap.repeat.toArray(), [3, 2]);
assert.equal(finish.normalMap.colorSpace, T.NoColorSpace);
assert.deepEqual(finish.normalScale.toArray(), [0.7, -0.7]);

const second = pbrMaterial(T, { baseColor: orm, orm, roughness: baseColor }, { aoChannel: 1 });
assert.equal(second.aoMap.channel, 1);
assert.equal(second.metalnessMap.channel, 0);
assert.equal(second.metalnessMap.source, orm.source);
assert.equal(second.roughnessMap.source, baseColor.source);
assert.notEqual(second.map, second.metalnessMap);
assert.notEqual(second.metalnessMap, finish.metalnessMap);
assert.equal(orm.channel, 0);
assert.equal(orm.colorSpace, T.SRGBColorSpace);
assert.equal(baseColor.colorSpace, T.NoColorSpace);
const released = [];
for (const texture of [baseColor, orm, normal, finish.map, finish.normalMap, finish.aoMap, second.map])
  texture.addEventListener('dispose', () => released.push(texture));
finish.dispose();
finish.dispose();
assert.equal(released.length, 3);
assert.deepEqual(new Set(released), new Set([finish.map, finish.normalMap, finish.aoMap]));
second.dispose();

baseColor.colorSpace = T.LinearSRGBColorSpace;
const fabric = pbrMaterial(T, { sheenColor: baseColor, height: orm, alpha: normal });
assert.ok(fabric.isMeshPhysicalMaterial);
assert.equal(fabric.sheen, 1);
assert.equal(fabric.sheenColorMap.colorSpace, T.LinearSRGBColorSpace);
assert.equal(fabric.bumpMap.source, orm.source);
assert.equal(fabric.normalMap, null);
assert.equal(fabric.metalness, 0);
assert.equal(fabric.alphaTest, 0.5);
assert.equal(fabric.depthWrite, true);
fabric.dispose();
const glass = pbrMaterial(T, { transmission: orm }, { thickness: 0.006, ior: 1.45 });
assert.equal(glass.transmission, 1);
assert.equal(glass.thickness, 0.006);
assert.equal(glass.ior, 1.45);
assert.equal(glass.transparent, false);
glass.dispose();
const coat = pbrMaterial(T, { clearcoat: orm, clearcoatRoughness: orm, alpha: normal }, { transparent: true });
assert.equal(coat.clearcoatMap, coat.clearcoatRoughnessMap);
assert.equal(coat.clearcoatRoughness, 1);
assert.equal(coat.alphaTest, 0);
assert.equal(coat.depthWrite, false);
coat.dispose();

assert.throws(() => pbrMaterial(T, { normal, height: orm }), /normal/);
assert.throws(() => pbrMaterial(T, { orm: 'url' }), /loaded/);
assert.throws(() => pbrMaterial(T, { orm }, { aoChannel: 4 }), /channel/);
assert.throws(() => pbrMaterial(T, {}, { transmission: 1, opacity: 0.5 }), /opacity/);
assert.throws(() => pbrMaterial(T, {}, { roughness: NaN }), /factors/);
const red = new T.DataTexture(new Uint8Array([80]), 1, 1, T.RedFormat);
assert.throws(() => pbrMaterial(T, { roughness: red }), /requires g/);
const stone = pbrMaterial(T, { displacement: red, normal }, {
  displacementScale: 0.008, displacementBias: -0.004,
});
assert.equal(stone.displacementMap.source, red.source);
assert.equal(stone.displacementMap.colorSpace, T.NoColorSpace);
assert.equal(stone.displacementScale, 0.008);
assert.equal(stone.displacementBias, -0.004);
assert.equal(stone.normalMap.source, normal.source);
assert.equal(stone.bumpMap, null);
stone.dispose();
assert.throws(() => pbrMaterial(T, { displacement: red }), /scale/);
assert.throws(() => pbrMaterial(T, { displacement: red }, { displacementScale: 1, displacementBias: NaN }), /bias/);
assert.throws(() => pbrMaterial(T, {}, { displacementScale: 1 }), /map/);
