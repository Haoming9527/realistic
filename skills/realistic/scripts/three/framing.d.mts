import type { DirectionalLight, Mesh, Object3D, OrthographicCamera, PerspectiveCamera, Plane, Vector3 } from 'three';
type Three = typeof import('three');
type ViewCamera = PerspectiveCamera | OrthographicCamera;
type Subject = Object3D | null | undefined;
export interface FrameOptions {
    width: number;
    height: number;
    margin?: number;
}
export type FrameWarning = 'missing' | 'hidden' | 'no visible geometry' | 'invalid geometry' | 'invalid projection' | 'behind camera' | 'before near plane' | 'beyond far plane' | 'near plane cut' | 'far plane cut' | 'offscreen' | 'cropped' | 'inside margin';
type PixelBounds = [left: number, top: number, right: number, bottom: number];
export type FrameResult = {
    fits: false;
    bounds: null;
    warnings: FrameWarning[];
} | {
    fits: boolean;
    bounds: PixelBounds;
    warnings: FrameWarning[];
};
export declare function frameSubjects<Name extends string>(T: Three, camera: ViewCamera, subjects: Record<Name, Subject>, options: FrameOptions): Record<Name, FrameResult>;
export interface Joint {
    mesh: Mesh;
    point: Vector3;
    tolerance: number;
}
type JointFailure = 'inactive mesh' | 'outside frame' | 'no hit' | 'other mesh' | 'wrong surface';
export type JointResult = {
    visible: false;
    reason: JointFailure;
    hit: string | null;
} | {
    visible: true;
    reason: null;
    hit: string;
};
export declare function inspectJoints<Name extends string>(T: Three, camera: ViewCamera, scene: Object3D, joints: Record<Name, Joint>): Record<Name, JointResult>;
export interface ShadowOptions {
    light: DirectionalLight;
    receiver: Mesh;
    point: Vector3;
    caster: Object3D;
    renderer?: {
        shadowMap: {
            enabled: boolean;
        };
    };
}
export type ShadowWarning = 'shadow map disabled' | 'light disabled' | 'receiveShadow disabled' | 'receiver outside shadow camera' | 'caster missed' | 'caster material or castShadow disabled' | 'caster outside shadow camera' | 'outside view' | 'receiver surface missed' | 'unlit receiver' | 'possible shadow mask';
export interface ShadowResult {
    ok: boolean;
    warnings: ShadowWarning[];
    mask: string | null;
}
export declare function inspectShadow(T: Three, camera: ViewCamera, scene: Object3D, { light, receiver, point, caster, renderer }: ShadowOptions): ShadowResult;
export interface CoverageOptions {
    columns?: number;
    rows?: number;
    through?: readonly Object3D[];
}
export interface CoverageResult<Name extends string = string> {
    samples: number;
    counts: Record<Name, number>;
    background: number;
    other: number;
}
export declare function visibleCoverage<Name extends string>(T: Three, camera: ViewCamera, scene: Object3D, subjects: Record<Name, Object3D>, options?: CoverageOptions): CoverageResult<Name>;
export declare function reflectionPoint(T: Three, camera: PerspectiveCamera, target: Vector3, plane: Plane): {
    point: Vector3;
    inFrame: boolean;
};
export {};
