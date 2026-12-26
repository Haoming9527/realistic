import type { ColorRepresentation, MeshPhysicalMaterial, MeshStandardMaterial, Texture } from 'three';

export type PbrMapRole =
  | 'baseColor' | 'orm' | 'ao' | 'roughness' | 'metalness' | 'normal' | 'height' | 'emissive'
  | 'displacement' | 'alpha' | 'clearcoat' | 'clearcoatRoughness' | 'transmission' | 'sheenColor';

// Static UV textures for Three.js WebGLRenderer. The caller owns the source textures.
const channels: Record<PbrMapRole, 'r' | 'g' | 'b' | 'rgb'> = {
  baseColor: 'rgb', orm: 'rgb', ao: 'r', roughness: 'g', metalness: 'b',
  normal: 'rgb', height: 'r', displacement: 'r', emissive: 'rgb', alpha: 'g',
  clearcoat: 'r', clearcoatRoughness: 'g', transmission: 'r', sheenColor: 'rgb',
};

export type PbrMaps = Partial<Record<PbrMapRole, Texture | null>> & ({ normal?: null } | { height?: null });

export interface PbrMaterialOptions {
  color?: ColorRepresentation;
  roughness?: number;
  metalness?: number;
  aoMapIntensity?: number;
  aoChannel?: 0 | 1 | 2 | 3;
  normalScale?: number;
  normalFormat?: 'opengl' | 'directx';
  bumpScale?: number;
  /** Required for displacement. Vertex offset = red * scale + bias in local units. */
  displacementScale?: number;
  displacementBias?: number;
  emissive?: ColorRepresentation;
  emissiveIntensity?: number;
  opacity?: number;
  transparent?: boolean;
  alphaTest?: number;
  clearcoat?: number;
  clearcoatRoughness?: number;
  transmission?: number;
  thickness?: number;
  ior?: number;
  sheen?: number;
  sheenColor?: ColorRepresentation;
  sheenRoughness?: number;
}

// These flags are declared on Texture subclasses, but all inputs need the same checks.
interface TextureWithFlags extends Texture {
  readonly isCubeTexture?: boolean;
  readonly isVideoTexture?: boolean;
  readonly isData3DTexture?: boolean;
  readonly isDepthTexture?: boolean;
  readonly isDataTexture?: boolean;
}

function isMapRole(role: string): role is PbrMapRole {
  return Object.hasOwn(channels, role);
}

function checkUV(channel: number) {
  if (!Number.isInteger(channel) || channel < 0 || channel > 3)
    throw new RangeError('Expected UV channel 0–3');
}

/** Build a shareable material from loaded maps. Dispose after the last mesh releases it. */
export function pbrMaterial(
  T: typeof import('three'), maps: PbrMaps = {}, options: PbrMaterialOptions = {},
): MeshStandardMaterial | MeshPhysicalMaterial {
  for (const [role, t] of Object.entries<TextureWithFlags | null | undefined>(maps)) {
    if (!isMapRole(role)) throw new TypeError('Unknown map: ' + role);
    if (t == null) continue;
    if (!t.isTexture || !t.image || t.isCubeTexture || t.isRenderTargetTexture || t.isVideoTexture ||
        t.isArrayTexture || t.isData3DTexture || t.isDepthTexture || (t.isDataTexture && !t.image.data))
      throw new TypeError(role + ' requires a loaded 2D texture');
    checkUV(t.channel);
    if ((t.format === T.RedFormat && channels[role] !== 'r') ||
        (t.format === T.RGFormat && channels[role].includes('b')))
      throw new TypeError(role + ' requires ' + channels[role] + ' channels');
  }

  const {
    color = 0xffffff, roughness = 1, metalness = maps.metalness || maps.orm ? 1 : 0,
    aoMapIntensity = 1, aoChannel, normalScale = 1, normalFormat = 'opengl', bumpScale = 0.001,
    displacementScale, displacementBias = 0,
    emissive = maps.emissive ? 0xffffff : 0, emissiveIntensity = 1,
    opacity = 1, transparent = opacity < 1, alphaTest = maps.alpha && !transparent ? 0.5 : 0,
    clearcoat = maps.clearcoat || maps.clearcoatRoughness ? 1 : 0,
    clearcoatRoughness = maps.clearcoatRoughness ? 1 : 0,
    transmission = maps.transmission ? 1 : 0, thickness = 0, ior = 1.5,
    sheen = maps.sheenColor ? 1 : 0, sheenColor = 0xffffff, sheenRoughness = 1,
  } = options;

  if (aoChannel !== undefined) checkUV(aoChannel);
  if (maps.normal && maps.height) throw new Error('Choose a tangent normal or bump height');
  if (maps.displacement) {
    if (!Number.isFinite(displacementScale) || !Number.isFinite(displacementBias))
      throw new RangeError('Displacement requires an explicit finite scale and finite bias');
  } else if (displacementScale !== undefined || options.displacementBias !== undefined) {
    throw new Error('Displacement settings require a displacement map');
  }
  if (!['opengl', 'directx'].includes(normalFormat)) throw new TypeError('Unknown normalFormat');
  if (![roughness, metalness, aoMapIntensity, opacity, alphaTest, clearcoat, clearcoatRoughness,
        transmission, sheen, sheenRoughness].every(v => Number.isFinite(v) && v >= 0 && v <= 1))
    throw new RangeError('Expected material factors in [0,1]');
  if (![normalScale, bumpScale, emissiveIntensity, thickness, ior].every(Number.isFinite) ||
      normalScale < 0 || emissiveIntensity < 0 || thickness < 0 || ior < 1 || ior > 2.333)
    throw new RangeError('Invalid relief, emission, thickness or index of refraction');
  if (transmission && (transparent || opacity !== 1))
    throw new Error('Use transmission with opacity 1 and blending disabled');
  if (!transparent && (opacity < 1 || (maps.alpha && !alphaTest)))
    throw new Error('Enable transparency or use an alpha cutoff for the mask');

  // A clone shares image storage but can have its own encoding and UV set.
  const views: [Texture, Texture][] = [];
  function view(texture: Texture | null | undefined, isColor = false, override?: number) {
    if (!texture) return null;
    const channel = override ?? texture.channel;
    const linear = texture.colorSpace === T.LinearSRGBColorSpace ||
      texture.type === T.FloatType || texture.type === T.HalfFloatType;
    const space = isColor ? (linear ? T.LinearSRGBColorSpace : T.SRGBColorSpace) : T.NoColorSpace;
    for (const [source, copy] of views) {
      if (source === texture && copy.colorSpace === space && copy.channel === channel) return copy;
    }
    const copy = texture.clone();
    copy.colorSpace = space;
    copy.channel = channel;
    views.push([texture, copy]);
    return copy;
  }

  const physical = clearcoat || transmission || sheen || options.ior !== undefined;
  const Material = physical ? T.MeshPhysicalMaterial : T.MeshStandardMaterial;
  const material = new Material({
    color, map: view(maps.baseColor, true),
    aoMapIntensity, aoMap: view(maps.ao ?? maps.orm, false, aoChannel),
    roughness, roughnessMap: view(maps.roughness ?? maps.orm),
    metalness, metalnessMap: view(maps.metalness ?? maps.orm),
    normalMap: view(maps.normal),
    normalScale: new T.Vector2(normalScale, normalFormat === 'directx' ? -normalScale : normalScale),
    bumpScale, bumpMap: view(maps.height),
    ...(maps.displacement && {
      displacementMap: view(maps.displacement), displacementScale, displacementBias,
    }),
    emissive, emissiveIntensity, emissiveMap: view(maps.emissive, true),
    opacity, transparent, depthWrite: !transparent, alphaTest, alphaMap: view(maps.alpha),
    ...(physical && {
      clearcoat, clearcoatRoughness, clearcoatMap: view(maps.clearcoat),
      clearcoatRoughnessMap: view(maps.clearcoatRoughness),
      transmission, thickness, ior, transmissionMap: view(maps.transmission),
      sheen, sheenColor, sheenRoughness, sheenColorMap: view(maps.sheenColor, true),
    }),
  });
  material.addEventListener('dispose', () => {
    for (const [, copy] of views) copy.dispose();
    views.length = 0;
  });
  return material;
}
