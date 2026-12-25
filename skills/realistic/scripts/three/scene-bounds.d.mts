import type { Object3D } from 'three';
type Metres = [x: number, y: number, z: number];
export interface SceneBounds {
    objects: {
        id: string;
        min: Metres;
        max: Metres;
    }[];
}
/** Read named Three.js objects in their current pose. Convert Y-up to Z-up metres. */
export declare function sceneBounds(T: typeof import('three'), parts: Readonly<Record<string, Object3D>>, metresPerUnit?: number): SceneBounds;
export {};
