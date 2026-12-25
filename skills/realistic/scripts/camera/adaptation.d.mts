import type { PerspectiveCamera, ShaderMaterial, Texture, WebGLRenderer, WebGLRenderTarget } from 'three';
export type RGBSample = readonly [red: number, green: number, blue: number] | Float32Array | Float64Array;
export interface ResponseOptions {
    reference?: number;
    limit?: number;
    close?: number;
    openUp?: number;
}
export type ResponseState = [ev: number, x: number, y: number];
export interface LensSample {
    focusM: number;
    fStop?: number;
    sensorMM?: number;
    u: number;
    v: number;
}
export declare function meter(rgb: Iterable<RGBSample> | ArrayLike<RGBSample>): number;
export declare class Response {
    reference: number;
    limit: number;
    close: number;
    openUp: number;
    ev: number;
    phase: number;
    gait: number;
    constructor({ reference, limit, close, openUp }?: ResponseOptions);
    step(luminance: number, dt: number, metres?: number): ResponseState;
}
export declare function withCamera<Result>(renderer: Pick<WebGLRenderer, 'toneMappingExposure'>, camera: PerspectiveCamera, state: Readonly<ResponseState>, draw: () => Result, lens?: LensSample): Result;
export declare function readMeter(T: typeof import('three'), renderer: Pick<WebGLRenderer, 'readRenderTargetPixelsAsync'>, target: WebGLRenderTarget): Promise<number>;
export declare function lensFalloff(T: typeof import('three'), texture: Texture, aspect: number, cornerStops?: number): ShaderMaterial;
