import type { ColorRepresentation, DataTexture, DirectionalLight, Mesh, PlaneGeometry } from 'three';
type Three = typeof import('three');
type Blocker = Mesh & {
    isInstancedMesh?: never;
    isSkinnedMesh?: never;
};
type Dimensions = readonly [width: number, height: number];
export interface BakeBounceOptions {
    donor: Mesh<PlaneGeometry>;
    receiver: Mesh<PlaneGeometry>;
    sun: DirectionalLight;
    blockers?: readonly Blocker[];
    size?: number | Dimensions;
    samples?: number;
    epsilon?: number;
    /** Required when the donor has a color map. */
    albedo?: ColorRepresentation;
}
/** Bake one directional light's diffuse bounce. Attach the returned irradiance map to a unique receiver material. */
export declare function bakeBounce(T: Three, { donor, receiver, sun, blockers, size, samples, epsilon, albedo }: BakeBounceOptions): DataTexture;
export {};
