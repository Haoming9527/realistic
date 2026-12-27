// Optional offline integration test. Install playwright-core and Chromium after npm ci --ignore-scripts.
import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

function threeBuild(name) {
  const path = fileURLToPath(new URL(`../../../node_modules/three/build/${name}`, import.meta.url));
  assert.ok(existsSync(path), `Missing ${path}. Run npm ci --ignore-scripts in the repository root.`);
  return path;
}
const files = new Map([
  ['/three.module.js', threeBuild('three.module.js')],
  ['/three.core.js', threeBuild('three.core.js')],
  ['/adaptation.mjs', fileURLToPath(new URL('../../../skills/realistic/scripts/camera/adaptation.mjs', import.meta.url))],
]);
const { chromium } = await import(process.argv[2] ?? 'playwright-core');
const browser = await chromium.launch({
  chromiumSandbox: true,
  executablePath: chromium.executablePath(),
  args: ['--enable-gpu', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
});
try {
  const page = await browser.newPage();
  await page.route('**/*', (route) => {
    const url = new URL(route.request().url());
    if (url.origin !== 'https://scene.invalid') return route.abort();
    if (url.pathname === '/') return route.fulfill({ body: '<html></html>', contentType: 'text/html' });
    const path = files.get(url.pathname);
    return path ? route.fulfill({ path, contentType: 'text/javascript' }) : route.abort();
  });
  await page.goto('https://scene.invalid/');
  const rows = await page.evaluate(async () => {
    const T = await import('/three.module.js'),
      { readMeter, withCamera, Response, lensFalloff } = await import('/adaptation.mjs');
    const camera = new T.PerspectiveCamera(55, 1, 0.1, 10);
    const renderer = new T.WebGLRenderer({ preserveDrawingBuffer: true });
    const scene = new T.Scene(),
      gl = renderer.getContext();
    renderer.setSize(32, 32);
    renderer.toneMapping = T.ACESFilmicToneMapping;
    const target = new T.WebGLRenderTarget(16, 16, { type: T.FloatType });
    const mat = new T.MeshBasicMaterial();
    const plane = new T.Mesh(new T.PlaneGeometry(8, 8), mat);
    plane.position.z = -3;
    scene.add(plane);
    const rows = [];
    for (const y of [0.03, 0.18, 1.0]) {
      mat.color.setRGB(y, y, y);
      renderer.setRenderTarget(target);
      renderer.render(scene, camera);
      renderer.setRenderTarget(null);
      const level = await readMeter(T, renderer, target);
      const capture = () => {
        renderer.render(scene, camera);
        const p = new Uint8Array(4);
        gl.readPixels(16, 16, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, p);
        return p[0];
      };
      const before = capture();
      const after = withCamera(renderer, camera, new Response().step(level, 1), capture);
      rows.push({ y, level, before, after });
    }
    const input = new T.DataTexture(new Float32Array([2, 1, 0.5, 0.75]), 1, 1, T.RGBAFormat, T.FloatType);
    input.needsUpdate = true;
    const test = new T.WebGLRenderTarget(9, 5, { type: T.FloatType });
    const quad = new T.Scene(),
      mesh = new T.Mesh(new T.PlaneGeometry(2, 2), lensFalloff(T, input, 9 / 5, 2));
    mesh.frustumCulled = false;
    quad.add(mesh);
    renderer.setRenderTarget(test);
    renderer.render(quad, camera);
    const pixels = new Float32Array(9 * 5 * 4);
    renderer.readRenderTargetPixels(test, 0, 0, 9, 5, pixels);
    const expected = 2 / (1 + (8 ** 2 + 4 ** 2) / (9 ** 2 + 5 ** 2)) ** 2;
    if (Math.abs(pixels[0] - expected) > 1e-5 || Math.abs(pixels[22 * 4] - 2) > 1e-5 || pixels[3] !== 0.75)
      throw new Error('Falloff changed center exposure, alpha or corner calibration');
    return rows;
  });
  console.log(rows);
  assert.ok(rows.every(({ y, level }) => Math.abs(y - level) < 0.001));
  assert.ok(
    rows[0].before < rows[0].after && rows[1].before === rows[1].after && rows[2].before > rows[2].after,
  );
} finally {
  await browser.close();
}
