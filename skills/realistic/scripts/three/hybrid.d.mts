import type { BufferGeometry, Color, DataTexture, DirectionalLight, Mesh, MeshStandardMaterial, PlaneGeometry, SphericalHarmonics3, Vector3 } from 'three';
type Three = typeof import('three');
type StaticMesh<G extends BufferGeometry = BufferGeometry> = Mesh<G> & {
    isInstancedMesh?: never;
    isSkinnedMesh?: never;
};
type Dimensions = readonly [width: number, height: number];
type MapSize = number | Dimensions;
/** Only rectangular planes can receive a lightmap. Other meshes still contribute diffuse light. */
export type HybridSurface = {
    albedo?: Color | number;
    emission?: Color | number;
} & ({
    mesh: StaticMesh<PlaneGeometry>;
    size: MapSize;
} | {
    mesh: StaticMesh;
    size?: never;
});
export interface BakeHybridOptions {
    surfaces: readonly HybridSurface[];
    sun?: DirectionalLight | null;
    blockers?: readonly StaticMesh[];
    probes?: readonly Vector3[];
    samples?: number;
    probeSamples?: number;
    bounces?: number;
    epsilon?: number;
    includeDirectEmission?: boolean;
}
export interface HybridBake {
    maps: Map<Mesh, DataTexture>;
    sample(at: Vector3, target?: SphericalHarmonics3): SphericalHarmonics3;
    dispose(): void;
}
export declare function bakeHybrid(T: Three, { surfaces, sun, blockers, probes, samples, probeSamples, bounces, epsilon, includeDirectEmission, }: BakeHybridOptions): HybridBake;
export declare function probeMaterial<M extends MeshStandardMaterial>(T: Three, source: M, sh: SphericalHarmonics3): M;
export {};
