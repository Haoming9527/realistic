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

// Match adaptation.py. Input is scene-linear sRGB before exposure and tone mapping.
export function meter(rgb: Iterable<RGBSample> | ArrayLike<RGBSample>): number {
  const values = Array.from(rgb, ([r, g, b]) => {
    if (![r, g, b].every(Number.isFinite)) throw new Error('Use finite RGB samples');
    return Math.max(0, 0.2126 * r + 0.7152 * g + 0.0722 * b);
  }).sort((a, b) => a - b);
  if (!values.length) throw new Error('Meter a visible surface');
  const i = Math.floor(values.length / 2);
  return values.length % 2 ? values[i] : (values[i - 1] + values[i]) / 2;
}

export class Response {
  declare reference: number;
  declare limit: number;
  declare close: number;
  declare openUp: number;
  declare ev: number;
  declare phase: number;
  declare gait: number;

  constructor({ reference = 0.18, limit = 2, close = 0.22, openUp = 0.95 }: ResponseOptions = {}) {
    if (![reference, close, openUp].every((v) => Number.isFinite(v) && v > 0))
      throw new Error('Choose a positive reference and response times');
    if (!Number.isFinite(limit) || limit < 0 || limit > 10)
      throw new Error('Exposure limit must be between 0 and 10 stops');
    Object.assign(this, { reference, limit, close, openUp, ev: 0, phase: 0, gait: 0 });
  }
  step(luminance: number, dt: number, metres = 0): ResponseState {
    if (![luminance, dt, metres].every((v) => Number.isFinite(v) && v >= 0) || (!dt && metres))
      throw new Error('Use nonnegative finite light, elapsed seconds and distance');
    if (dt) {
      const stops = luminance ? Math.log2(this.reference) - Math.log2(luminance) : this.limit;
      const target = Math.max(-this.limit, Math.min(this.limit, stops));
      const tau = target < this.ev ? this.close : this.openUp;
      this.ev += (target - this.ev) * -Math.expm1(-dt / tau);
      this.phase += (Math.PI * metres) / 0.75;
      this.gait += (Math.min(1, metres / dt / 1.35) - this.gait) * -Math.expm1(-dt / 0.12);
    }
    return [this.ev, this.gait * 0.007 * Math.sin(this.phase), this.gait * 0.011 * Math.sin(2 * this.phase)];
  }
}

// Synchronous draw. Optional thin-lens sample at a point on a unit disk.
// Average multiple aperture samples in linear HDR before the display transform.
export function withCamera<Result>(
  renderer: Pick<WebGLRenderer, 'toneMappingExposure'>,
  camera: PerspectiveCamera,
  state: Readonly<ResponseState>,
  draw: () => Result,
  lens?: LensSample,
): Result {
  const [ev, x, y] = state;
  if (!camera.isPerspectiveCamera || ![ev, x, y].every(Number.isFinite))
    throw new Error('Expected a perspective camera and a finite response');
  let dx = 0,
    dy = 0;
  if (lens) {
    const { focusM, fStop = 5.6, sensorMM = 36, u, v } = lens;
    if (
      ![focusM, fStop, sensorMM].every((n) => Number.isFinite(n) && n > 0) ||
      ![u, v].every(Number.isFinite) ||
      Math.hypot(u, v) > 1
    )
      throw new Error('Use a positive focus, f-number, sensor width and a unit disk sample');
    const radius = (camera.projectionMatrix.elements[0] * sensorMM) / (4000 * fStop);
    dx = u * radius;
    dy = v * radius;
  }
  const exposure = renderer.toneMappingExposure;
  const position = camera.position.clone();
  const projection = camera.projectionMatrix.clone();
  try {
    renderer.toneMappingExposure = exposure * 2 ** ev;
    camera.translateX(x + dx);
    camera.translateY(y + dy);
    if (lens) {
      const e = camera.projectionMatrix.elements;
      e[8] -= (e[0] * dx) / lens.focusM;
      e[9] -= (e[5] * dy) / lens.focusM;
      camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
    }
    camera.updateMatrixWorld();
    return draw();
  } finally {
    renderer.toneMappingExposure = exposure;
    camera.position.copy(position);
    camera.projectionMatrix.copy(projection);
    camera.projectionMatrixInverse.copy(projection).invert();
    camera.updateMatrixWorld();
  }
}

// Consume a reduced, scene-linear RGBA FloatType render target at a low cadence.
// Let a single read finish before starting another. Keep the last reading meanwhile.
export async function readMeter(
  T: typeof import('three'),
  renderer: Pick<WebGLRenderer, 'readRenderTargetPixelsAsync'>,
  target: WebGLRenderTarget,
): Promise<number> {
  const { width, height, texture } = target;
  if (
    !target.isWebGLRenderTarget ||
    texture.type !== T.FloatType ||
    texture.format !== T.RGBAFormat ||
    texture.colorSpace === T.SRGBColorSpace ||
    width * height > 4096 ||
    width * height < 1
  )
    throw new Error('Supply a small linear RGBA FloatType target of at most 4096 pixels');
  const pixels = new Float32Array(width * height * 4);
  await renderer.readRenderTargetPixelsAsync(target, 0, 0, width, height, pixels);
  const samples: Float32Array[] = [];
  for (let i = 0; i < pixels.length; i += 4) {
    if (pixels[i + 3] > 0) samples.push(pixels.subarray(i, i + 3));
  }
  return meter(samples);
}

// Fullscreen, square pixels. Apply once to a linear texture before the display transform.
export function lensFalloff(
  T: typeof import('three'),
  texture: Texture,
  aspect: number,
  cornerStops = 0,
): ShaderMaterial {
  if (
    !Number.isFinite(cornerStops) ||
    cornerStops < 0 ||
    cornerStops > 4 ||
    !Number.isFinite(aspect) ||
    aspect <= 0
  ) {
    throw new Error('Supply a positive width/height and 0 to 4 stops of falloff');
  }
  return new T.ShaderMaterial({
    depthTest: false,
    depthWrite: false,
    uniforms: {
      source: { value: texture },
      aspect: { value: aspect },
      coefficient: { value: 2 ** (cornerStops / 2) - 1 },
    },
    vertexShader: `
      varying vec2 screenUV;
      void main() {
        screenUV = uv;
        gl_Position = vec4(position.xy, 0., 1.);
      }`,
    fragmentShader: `
      varying vec2 screenUV;
      uniform sampler2D source;
      uniform float aspect;
      uniform float coefficient;
      void main() {
        vec2 gate = vec2(aspect, 1.);
        vec2 p = (screenUV * 2. - 1.) * gate;
        float divisor = 1. + coefficient * dot(p, p) / dot(gate, gate);
        gl_FragColor = texture2D(source, screenUV);
        gl_FragColor.rgb /= divisor * divisor;
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
}
