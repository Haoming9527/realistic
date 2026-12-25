import type { ColorRepresentation, DataTexture, DirectionalLight, Mesh, MeshBasicMaterial, MeshStandardMaterial, PlaneGeometry, Scene, WebGLRenderer } from 'three';
type Three = typeof import('three');
type Pair = readonly [number, number];
type Triple = readonly [number, number, number];
export type LightingLook = 'morning' | 'overcast' | 'dusk' | 'interior';
export interface LightSceneOptions {
    look?: LightingLook;
    radius?: number;
    target?: Triple;
    sun?: Triple;
    shadowSize?: number;
    cloudCover?: number;
    sunPower?: number;
    skyPower?: number;
    background?: boolean;
    haze?: number;
    exposure?: number;
}
export interface LightingRig {
    sun: DirectionalLight;
    map: DataTexture;
    dispose(): void;
}
/** Install one lighting rig. Dispose before replacing it. Shadow bounds cover the subject. */
export declare function lightScene(T: Three, renderer: WebGLRenderer, scene: Scene, options?: LightSceneOptions): LightingRig;
export interface ContactShadeOptions {
    point?: Triple;
    normal?: Triple;
    radii?: Pair;
    spread?: number;
    opacity?: number;
}
/** Soft occlusion under an elliptical foot on a flat receiver. Dimensions in metres. */
export declare function contactShade(T: Three, { point, normal, radii, spread, opacity, }?: ContactShadeOptions): Mesh<PlaneGeometry, MeshBasicMaterial>;
export type SurfaceKind = 'stone' | 'concrete' | 'wood' | 'paint' | 'metal' | 'brass' | 'iron' | 'terracotta' | 'glaze';
export interface SurfaceOptions {
    kind?: SurfaceKind;
    color?: ColorRepresentation;
    roughness?: number;
    metalness?: number;
    bump?: number;
    seed?: number;
    size?: number;
    tile?: Pair;
    variation?: number;
    wet?: number;
    wetMask?: (u: number, v: number) => number;
    wear?: number;
    wearMask?: (u: number, v: number) => number;
}
/** UV-mapped material with independent albedo and packed relief, roughness and metalness. */
export declare function surface(T: Three, options?: SurfaceOptions): MeshStandardMaterial;
export {};
