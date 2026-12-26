# Bake static light for a walkable scene

Use [bake_indirect.py](../../scripts/bake_indirect.py) to keep the color and occlusion of multiple diffuse bounces from a Cycles scene in a Three.js view. Direct light, moving shadows, glossy reflections and the receiver's material response stay live. For a moving object, sample the surrounding [indirect probes](../three/hybrid.md) instead of attaching a fixed map.

## Prepare the static set

1. Open a working copy with the correct light, world, dimensions and final materials. Hide moving objects from render. Bake opaque matte receivers with local node materials in Object Mode. A fully metallic surface has no diffuse response.
2. Keep the original material UVs. Add a second UV layer called `Lightmap` for each receiver. Unwrap the whole mesh, including all material slots, into the unit square. Use UV Editor → Select Overlap. The script checks bounds, collapsed triangles and obvious stacking but cannot detect every overlap. Leave at least twice the margin between islands and extra padding for any mipmaps.
3. Export the same evaluated geometry to GLB with UVs enabled. Check whether the second UV layer survived export as `TEXCOORD_1`. Avoid changing vertex positions, unwrap or triangulation after baking.

Run once per mesh. Substitute your scene file, receiver name and a fresh EXR path in the example. Start with a small diagnostic map before increasing resolution and samples.

```sh
blender -b --factory-startup --disable-autoexec source/plaza.blend --python-exit-code 2 \
  -P "$R/scripts/bake_indirect.py" -- "Arcade wall" assets/wall.exr \
  --uv Lightmap --resolution 512 --samples 64 --bounces 3 --margin 8
```

The script prints a JSON record with the UV channel and intensity and leaves the scene unsaved. It uses the file's Cycles device. Keep the EXR in scene-linear RGB with standard linear sRGB primaries. Convert other working primaries before use. Never apply a display transform to the bake.

## Attach to a glTF receiver

```js
import { EXRLoader } from 'three/addons/loaders/EXRLoader.js';

function bindIndirect(mesh, map, channel = 1) {
  const attr = channel === 0 ? 'uv' : 'uv' + channel;
  if (!mesh.geometry.getAttribute(attr)) throw new Error('Missing ' + attr);
  map.channel = channel;
  // GLB exports V downward. EXRLoader supplies rows from the bottom.
  map.repeat.y = -1;
  map.offset.y = 1;
  map.needsUpdate = true;
  const addLight = original => {
    const material = original.clone();
    material.lightMap = map;
    material.lightMapIntensity = Math.PI;
    material.needsUpdate = true;
    return material;
  };
  mesh.material = Array.isArray(mesh.material)
    ? mesh.material.map(addLight) : addLight(mesh.material);
}

const map = await new EXRLoader().loadAsync('./assets/wall.exr');
wall.traverse(part => { if (part.isMesh) bindIndirect(part, map); });
```

Use the receiver node loaded from GLB as `wall`. Apply once and dispose cloned materials and the texture when unloading. For native Three.js geometry with bottom-up UVs, omit the V inversion. Use the actual exported UV channel if the exporter reordered it.

Cycles' indirect diffuse pass without the color filter is the outgoing radiance for a white Lambertian surface. The standard Three.js physical shader accepts irradiance and divides by π in the diffuse response. Multiplying the EXR by π restores that scale. Keep the same sun and sky. Recreate direct illumination from emissive panels with live lights. Remove any extra ambient fill or global probe contribution that represents the same bounced light.

When [combining with local probes](../three/hybrid.md#combine-with-a-cycles-set), set `includeDirectEmission: false` for the same indirect-only treatment. Check probe positions in the loaded GLB's world coordinates. Native Three.js maps from that helper take intensity 1 and retain their original UV orientation.

## Verify with one local change

For an optional UV check in a test copy, place a temporary colored panel near one end of the receiver. Rebake after changing red to blue. Expect the nearby end of the map to change most and a distant control to change less. A reversed response suggests a UV flip. Bake the final maps from the original set without the panel.

Rebuild the affected maps after changes to static geometry, albedo, lighting or the sky. A door that opens into sunlight may need two bake states or live lighting.
