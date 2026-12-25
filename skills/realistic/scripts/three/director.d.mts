import type { PerspectiveCamera } from 'three';
type Coordinates = readonly [x: number, y: number, z: number];
type Anchors = Record<string, Coordinates | null>;
export interface CameraFrame {
    frame: number;
    eye: Coordinates;
    target: Coordinates;
    up?: Coordinates;
    lens_mm: number;
    cut?: boolean;
    anchors?: Anchors;
}
export interface CameraTrack {
    sensor_width_mm: number;
    frames: readonly CameraFrame[];
    size?: readonly [width: number, height: number];
    anchors?: Anchors;
}
export declare function director(THREE: typeof import('three'), camera: PerspectiveCamera, track: CameraTrack, fps?: number): (seconds: number) => number;
export {};
