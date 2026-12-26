import type { ColorRepresentation, MeshPhysicalMaterial, MeshStandardMaterial, Texture } from 'three';
export type PbrMapRole = 'baseColor' | 'orm' | 'ao' | 'roughness' | 'metalness' | 'normal' | 'height' | 'emissive' | 'displacement' | 'alpha' | 'clearcoat' | 'clearcoatRoughness' | 'transmission' | 'sheenColor';
export type PbrMaps = Partial<Record<PbrMapRole, Texture | null>> & ({
    normal?: null;
} | {
    height?: null;
});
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
/** Build a shareable material from loaded maps. Dispose after the last mesh releases it. */
export declare function pbrMaterial(T: typeof import('three'), maps?: PbrMaps, options?: PbrMaterialOptions): MeshStandardMaterial | MeshPhysicalMaterial;
