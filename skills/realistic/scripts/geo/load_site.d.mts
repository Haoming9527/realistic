import type { Group, Line, Mesh, Points } from 'three';
export type ENU = readonly [east: number, north: number, up: number];
export type SiteObject = {
    name: string;
    vertices: readonly ENU[];
} & ({
    kind: 'points';
    faces?: readonly [];
} | {
    kind: 'line';
    faces?: readonly [];
} | {
    kind: 'mesh';
    faces: readonly (readonly number[])[];
});
export interface SiteData {
    units: 'ENU metres';
    origin: readonly [longitude: number, latitude: number, height: number];
    objects: readonly SiteObject[];
}
export declare function loadSite(T: typeof import('three'), data: SiteData): Group;
export declare function checkControl(object: Points | Line | Mesh, vertex: number, expectedENU: ENU, tolerance: number): number;
