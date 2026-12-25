import type { Reflector } from 'three/addons/objects/Reflector.js';
export interface PuddlesOptions {
    size?: number;
    coverage?: number;
    feather?: number;
    strength?: number;
    seed?: number;
}
type WebGLReflector = Reflector & {
    readonly isReflector?: boolean;
};
/** A transparent XZ overlay for the WebGL Reflector addon. Keep the opaque floor below it. */
export declare function puddles<R extends WebGLReflector>(reflector: R, { size, coverage, feather, strength, seed }?: PuddlesOptions): R;
export {};
