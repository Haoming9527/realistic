# Use supplied PBR maps

Copy [pbr-maps.mjs](../../scripts/three/pbr-maps.mjs) beside the application. Use your project's Three.js namespace and loaded 2D textures. Record the source and physical size of each set. For a 2 m scan on a 6 × 4 m surface with unit UVs, set repeat to (3, 2) and enable repeat wrapping on the inputs before building the material.

```js
import { pbrMaterial } from './pbr-maps.mjs';
const loader = new T.TextureLoader();
const [baseColor, normal, orm] = await Promise.all(
  ['color.jpg', 'normal.png', 'orm.png'].map(file => loader.loadAsync('./assets/' + file))
);
const finish = pbrMaterial(T, { baseColor, normal, orm }, {
  normalScale: 0.65, aoMapIntensity: 0.6
});
mesh.material = finish;
```

| Input | What to check |
| --- | --- |
| `baseColor`, `emissive`, `sheenColor` | sRGB for ordinary images. Float and explicitly linear inputs stay linear. Use `emissiveIntensity` to scale glow. Light nearby objects separately. |
| `orm` | Linear occlusion R, roughness G, metalness B. Separate `ao`, `roughness` or `metalness` overrides its slot. Use RGB grayscale masks. Factors multiply the samples. For a packed G/B pair without AO, supply the same texture to both slots. |
| `ao` | Preserve authored UVs or select `aoChannel: 1` for a bake on `uv1`. Verify that attribute exists. Reduce `aoMapIntensity` if creases are already dark. |
| `normal` or `height` | Choose one. Tangent normals default to OpenGL. Use `normalFormat: 'directx'` to invert green. Height R drives bump with `bumpScale` in scene units. Model silhouette changes. |
| `alpha` | Green mask with `alphaTest: 0.5` by default. For base color alpha alone set the cutoff explicitly. Use `transparent: true` for soft blending and check sorting. |

For glass try options `{ transmission: 1, thickness: 0.006, ior: 1.5, roughness: 0.08 }` in metres. Keep opacity at one. For lacquer use `clearcoat` and `clearcoatRoughness`. For fabric set `sheen`, `sheenColor` and `sheenRoughness`. Optional maps modulate transmission R, coat R, coat roughness G and sheen color RGB.

Check a glancing highlight and a shaded patch in the [browser](browser-check.md). Move sideways. Grain should hold to the mesh, relief should face the light and polished areas should reflect the surroundings. Check cutouts against a light background. Share the material across meshes. Call `finish.dispose()` once done. It releases its texture views. Dispose the original textures separately after their last use.

## Silhouette displacement

Tessellate the mesh before using a displacement map. For a 1 m square tile with 4 cm ridges and 8 mm total relief, use a grid with 64 segments per side. Increase density only where the outline or cast shadow visibly needs it.

```js
const displacement = await loader.loadAsync('./assets/stone-height.png');
const stone = pbrMaterial(T, { baseColor, displacement }, {
  displacementScale: 0.008, displacementBias: -0.004
});
const grid = new T.PlaneGeometry(1, 1, 64, 64);
grid.computeBoundingSphere();
grid.boundingSphere.radius += 0.004;
const tile = new T.Mesh(grid, stone);
```

Each vertex moves along its normal by red × scale + bias in local units. A linear value of 0.5 is neutral here. The material does not create vertices. Keep object scale in mind and expand culling bounds by the largest absolute offset. CPU raycasts and collision still see the original mesh. Check the profile at grazing angles. Supply a matching normal map for the lighting or use `height` alone for cheap bump on distant surfaces.

## Alpha masking

For leaves or intricate cutouts, set `alphaTest: 0.5` on the material with an RGBA base color or pass a separate grayscale `alpha` map. Leave blending off so overlapping leaves write depth. For a thin leaf card, set `finish.side = T.DoubleSide` before first render. Check the reverse side, cast shadow and distant mip levels against bright sky. Extend leaf color past the mask edge to prevent dark fringes.
