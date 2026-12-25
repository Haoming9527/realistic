import type { PerspectiveCamera } from 'three';
export interface WalkOptions {
    allow: (x: number, z: number, radius: number) => boolean;
    radius?: number;
    speed?: number;
    sensitivity?: number;
}
export interface WalkControls {
    reset(): void;
    setEnabled(value: boolean): void;
    update(seconds: number): number;
    dispose(): void;
}
export declare function walk(camera: PerspectiveCamera, canvas: HTMLCanvasElement, options: WalkOptions): WalkControls;
