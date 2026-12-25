import type { ShaderMaterial } from 'three';
import type { Reflector } from 'three/addons/objects/Reflector.js';

export interface PuddlesOptions {
  size?: number;
  coverage?: number;
  feather?: number;
  strength?: number;
  seed?: number;
}

// The r180 declarations omit the runtime flag and inherit Mesh's general material type.
type WebGLReflector = Reflector & { readonly isReflector?: boolean };

/** A transparent XZ overlay for the WebGL Reflector addon. Keep the opaque floor below it. */
export function puddles<R extends WebGLReflector>(reflector: R, {
  size = 1.5, coverage = 0.5, feather = 0.08, strength = 0.32, seed = 7
}: PuddlesOptions = {}): R {
  const m = reflector?.material as ShaderMaterial;
  if (!reflector?.isReflector || !m?.uniforms?.tDiffuse || !m.vertexShader.includes('varying vec4 vUv;') ||
      m.uniforms.wetSize) throw new Error('Expected an unmodified Three.js WebGL Reflector');
  if (![size, coverage, feather, strength, seed].every(Number.isFinite) ||
      size <= 0 || feather <= 0 || feather > 0.5 || coverage < 0 || coverage > 1 ||
      strength < 0 || strength > 1) throw new Error('Invalid puddle settings');
  Object.assign(m.uniforms, {
    wetSize: { value: size }, wetCoverage: { value: coverage }, wetFeather: { value: feather },
    wetStrength: { value: strength }, wetSeed: { value: seed }
  });
  m.vertexShader = 'varying vec3 wetWorld;\n' + m.vertexShader.replace('void main() {',
    'void main() { wetWorld = (modelMatrix * vec4(position, 1.0)).xyz;');
  m.fragmentShader = /* glsl */`
    varying vec3 wetWorld;
    uniform sampler2D tDiffuse;
    uniform vec3 color;
    uniform float wetSize, wetCoverage, wetFeather, wetStrength, wetSeed;
    varying vec4 vUv;
    #include <logdepthbuf_pars_fragment>
    float wetHash(vec2 p) {
      vec3 q = fract(p.xyx * vec3(0.1031, 0.1030, 0.0973));
      q += dot(q, q.yzx + 33.33);
      return fract((q.x + q.y) * q.z);
    }
    float wetNoise(vec2 p) {
      vec2 i = floor(p), f = fract(p);
      f = f*f*(3.0-2.0*f);
      return mix(mix(wetHash(i), wetHash(i+vec2(1,0)), f.x),
                 mix(wetHash(i+vec2(0,1)), wetHash(i+1.0), f.x), f.y);
    }
    void main() {
      #include <logdepthbuf_fragment>
      vec2 p = wetWorld.xz / wetSize + vec2(wetSeed, -wetSeed*0.71);
      float field = 0.63*wetNoise(p) + 0.25*wetNoise(p*2.83) + 0.12*wetNoise(p*8.9);
      float w = max(wetFeather, fwidth(field));
      float water = smoothstep(-w, w, field + mix(-1.0-w, w, wetCoverage));
      if (water <= 0.0) discard;
      vec2 uv = vUv.xy/vUv.w;
      vec2 r = vec2(2.5*(1.0-water)) / vec2(textureSize(tDiffuse, 0));
      vec3 reflection = texture2D(tDiffuse, uv).rgb * 0.4;
      reflection += 0.15*(texture2D(tDiffuse,uv+r).rgb + texture2D(tDiffuse,uv-r).rgb
        + texture2D(tDiffuse,uv+vec2(r.x,-r.y)).rgb + texture2D(tDiffuse,uv-vec2(r.x,-r.y)).rgb);
      float grazing = 1.0 - abs(normalize(cameraPosition-wetWorld).y);
      float alpha = water * wetStrength * (0.3 + 0.7*pow(grazing, 3.0));
      gl_FragColor = vec4(reflection * color, alpha);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }`;
  m.transparent = true;
  m.depthWrite = false;
  m.needsUpdate = true;
  return reflector;
}
