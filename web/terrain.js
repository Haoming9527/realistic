// Project the original Cycles light and color onto the survey meshes. The eye
// can move within the photographed slopes while the arch keeps its exact view.
(() => {
  const canvas = document.getElementById("model-canvas");
  const vista = canvas.closest(".vista");
  const plate = vista.querySelector("img");

  // export_model.py writes one packed primitive per surface in camera space.
  // Keep the vertex and index blocks indexed, including the smaller rock beds.
  function terrain(gl, data) {
    const header = new DataView(data);
    if (header.getUint32(0, true) !== 0x46546c67 || header.getUint32(4, true) !== 2 ||
        header.getUint32(8, true) !== data.byteLength) throw Error("Invalid terrain");
    const end = 20 + header.getUint32(12, true);
    const model = JSON.parse(new TextDecoder().decode(new Uint8Array(data, 20, end - 20)));
    function block(index, type, stride, ArrayType) {
      const a = model.accessors[index], b = model.bufferViews[a.bufferView];
      if (a.componentType !== type || b.byteStride || b.buffer !== 0) throw Error("Unexpected layout");
      return new ArrayType(data, end + 8 + (b.byteOffset || 0) + (a.byteOffset || 0), stride * a.count);
    }
    const meshes = model.meshes.map(mesh => {
      const {attributes, indices} = mesh.primitives[0];
      const vertices = block(attributes.POSITION, 5126, 3, Float32Array);
      const triangles = block(indices, 5123, 1, Uint16Array);
      const vao = gl.createVertexArray();
      gl.bindVertexArray(vao);
      gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
      gl.bufferData(gl.ARRAY_BUFFER, vertices, gl.STATIC_DRAW);
      gl.enableVertexAttribArray(0);
      gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer());
      gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, triangles, gl.STATIC_DRAW);
      return {vao, count: triangles.length, nearest: model.accessors[attributes.POSITION].max[2]};
    });
    gl.bindVertexArray(null);
    // Full-screen background behind the terrain, at optical infinity.
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array([0, 1, 2, 2, 1, 3]), gl.STATIC_DRAW);
    // Let the depth buffer reject hidden surfaces before evaluating the
    // expensive searches behind the nearer ridges. Camera looks down -Z.
    return meshes.sort((a, b) => b.nearest - a.nearest);
  }

  const optics = `
    precision highp float;
    const vec2 center = vec2(960., 730.);
    const float lens = 7160., pivot = 5300.;
    uniform vec2 eye;
    uniform vec2 aim;
    uniform float zoom;
    uniform bool sky;`;

  const vertex = `#version 300 es
    ${optics}
    out vec3 point;
    layout(location=0) in vec3 position;
    void main() {
      if (sky) {
        vec2 corner = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 2. - 1.;
        gl_Position = vec4(corner, 1., 1.);
        point = vec3((corner * center - aim) / zoom - lens * eye / pivot, 0.);
        return;
      }
      float d = -position.z;
      // The original principal point is 226 px below the center of the plate.
      vec2 pixel = lens * ((position.xy - eye) / d + eye / pivot) - vec2(0., 226.);
      vec2 clip = (zoom * pixel + aim) / center;
      const float near = 1000., far = 12500.;
      float z = ((far + near) * d - 2. * near * far) / (far - near);
      gl_Position = vec4(clip * d, z, d);
      point = position;
    }`;

  const fragment = `#version 300 es
    ${optics}
    in vec3 point;
    uniform sampler2D colorMap, depthMap;
    out vec4 color;
    const vec2 size = 2. * center;
    float depth(vec2 p) { return texture(depthMap, p / size).r * 12750.; }

    // The color plate has a wider filter than the first-hit depth map.
    // Keep samples on the far slope clear of the old foreground silhouette.
    bool visible(vec2 p, float d) {
      return depth(p) > d - 220. && depth(p + vec2(0., 3.)) > d - 220.
        && depth(p + vec2(-2., 1.)) > d - 220. && depth(p + vec2(2., 1.)) > d - 220.;
    }
    vec2 exposed(vec2 p, float d) {
      if (visible(p, d)) return p;
      if (depth(p) == 0.) return p + vec2(0., 2.);
      // Follow the newly exposed strip along the direction of travel.
      // Search a little uphill too, even when the eye moves horizontally.
      vec2 stepDir = vec2(eye.x, -eye.y);
      float width = max(1., length(stepDir));
      vec2 stride = stepDir / width * max(1., width * .035) - vec2(0., 1.);
      for (int i = 1; i <= 24; i++) {
        vec2 offset = float(i) * stride;
        if (visible(p + offset, d)) {
          vec2 next = p + 1.8 * offset;
          if (abs(depth(next) - d) < 250. && visible(next, d)) return next;
          return p + offset;
        }
      }
      // At a saddle the only exposed part of a distant face can be sideways.
      vec2 side = vec2(p.x > center.x ? 3. : -3., 0.);
      for (int i = 1; i <= 20; i++) {
        vec2 q = p + side * float(i);
        if (visible(q, d)) return q;
      }
      return p;
    }
    // The two distant snowfields are separated from the rest of the
    // survey by more than a kilometre. At their narrow tips, one mirrored
    // texel can land on the opposite skyline. Reconstruct these margins
    // from a distance-weighted footprint entirely inside the snowfield.
    bool distant(vec2 p) {
      return depth(p) > 6200. && depth(p + vec2(0., 3.)) > 6200.
          && depth(p - vec2(0., 3.)) > 6200. && depth(p - vec2(2., 0.)) > 6200.
          && depth(p + vec2(2., 0.)) > 6200.;
    }
    vec3 farColor(vec2 p) {
      if (distant(p)) return texture(colorMap, p / size).rgb;
      vec4 sum = vec4(0.);
      // Anchor samples to the original sensor to keep them still as
      // the visitor moves. Expand the footprint only in hidden areas.
      for (int ring = 0; ring < 4; ring++) {
        float stepSize = exp2(float(ring)) * 2.;
        vec2 anchor = round(p / stepSize) * stepSize;
        for (int j = -3; j <= 3; ++j) {
          for (int i = -3; i <= 3; ++i) {
            vec2 q = anchor + vec2(i, j) * stepSize;
            if (!distant(q)) continue;
            vec2 delta = q - p;
            float r2 = dot(delta, delta);
            float w = 1. / (1. + r2 * r2);
            sum += w * vec4(texture(colorMap, q / size).rgb, 1.);
          }
        }
        if (sum.a > 0.) return sum.rgb / sum.a;
      }
      return texture(colorMap, exposed(p, 7200.) / size).rgb;
    }
    void main() {
      vec2 p;
      if (sky) {
        p = center + vec2(point.x, -point.y);
        // Continue horizontal cloud bands past a moving slope at the same
        // elevation. Near a summit, sample the clear sky just above it.
        if (p.y > 584. && depth(p + vec2(0., 5.)) > 0.) {
          vec2 delta = vec2(eye.x, -eye.y) * lens / pivot;
          vec2 start = p + vec2(0., 5.);
          vec2 end = start + delta * 1.3;
          if (depth(end) > 0.) end = vec2(p.x, 583.);
          for (int i = 0; i < 8; i++) {
            vec2 mid = (start + end) * .5;
            if (depth(mid) == 0.) end = mid;
            else start = mid;
          }
          p = end - vec2(0., 6.);
        }
      } else {
        float d = -point.z;
        p = vec2(960., 956.) + lens * vec2(point.x, -point.y) / d;
        if (d > 6200.) {
          color = vec4(farColor(p), 1.);
          return;
        }
        p = exposed(p, d);
      }
      color = vec4(texture(colorMap, p / size).rgb, 1.);
    }`;

  async function renderer(gl, data) {
    const parallel = gl.getExtension("KHR_parallel_shader_compile");
    const program = gl.createProgram();
    for (const [type, source] of [[gl.VERTEX_SHADER, vertex], [gl.FRAGMENT_SHADER, fragment]]) {
      const shader = gl.createShader(type);
      gl.shaderSource(shader, source);
      gl.compileShader(shader);
      gl.attachShader(program, shader);
      gl.deleteShader(shader);
    }
    gl.linkProgram(program);
    while (parallel && !gl.getProgramParameter(program, parallel.COMPLETION_STATUS_KHR)) {
      if (gl.isContextLost()) return;
      await new Promise(requestAnimationFrame);
    }
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
    gl.useProgram(program);
    const meshes = terrain(gl, data);
    const uniform = name => gl.getUniformLocation(program, name);
    const eye = uniform("eye"), aim = uniform("aim"), zoom = uniform("zoom"), sky = uniform("sky");
    function texture(name, unit, format, filter) {
      gl.uniform1i(uniform(name), unit);
      gl.activeTexture(gl.TEXTURE0 + unit);
      const map = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, map);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, filter);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, filter);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      return image => {
        gl.activeTexture(gl.TEXTURE0 + unit);
        gl.texImage2D(gl.TEXTURE_2D, 0, format === gl.RED ? gl.R8 : gl.RGBA, format, gl.UNSIGNED_BYTE, image);
      };
    }
    const color = texture("colorMap", 0, gl.RGBA, gl.LINEAR);
    const depth = texture("depthMap", 1, gl.RED, gl.NEAREST);
    // Promote the texture and canvas together if srcset switches to 4K.
    function update(large, map) {
      canvas.width = large ? 3840 : 1920;
      canvas.height = large ? 2920 : 1460;
      color(plate);
      depth(map);
      if (gl.getError() !== gl.NO_ERROR) throw Error("Terrain texture unavailable");
    }
    gl.enable(gl.DEPTH_TEST);
    gl.depthFunc(gl.LEQUAL);
    // Never queue a backlog of old camera poses on a busy GPU.
    let pending;
    function render(camera) {
      if (pending) {
        const status = gl.clientWaitSync(pending, 0, 0);
        if (status === gl.TIMEOUT_EXPIRED) return false;
        gl.deleteSync(pending);
        pending = null;
      }
      gl.viewport(0, 0, canvas.width, canvas.height);
      gl.uniform2fv(eye, camera.eye);
      gl.uniform1f(zoom, camera.zoom);
      gl.uniform2f(aim, camera.pan, -camera.lift);
      // Shade only the visible part of the sensor, including the portrait
      // crop. In the static layout object-fit crops inside the canvas box.
      if (document.documentElement.classList.contains("travel")) {
        const crop = canvas.getBoundingClientRect(), box = vista.getBoundingClientRect();
        const scale = canvas.width / crop.width;
        gl.enable(gl.SCISSOR_TEST);
        gl.scissor(Math.floor((box.left - crop.left) * scale) - 20,
                   Math.floor((crop.bottom - box.bottom) * scale) - 20,
                   Math.ceil(box.width * scale) + 40, Math.ceil(box.height * scale) + 40);
      } else gl.disable(gl.SCISSOR_TEST);
      gl.clear(gl.DEPTH_BUFFER_BIT);
      gl.uniform1i(sky, 0);
      for (const {vao, count} of meshes) {
        gl.bindVertexArray(vao);
        gl.drawElements(gl.TRIANGLES, count, gl.UNSIGNED_SHORT, 0);
      }
      gl.uniform1i(sky, 1);
      gl.bindVertexArray(null);
      gl.drawElements(gl.TRIANGLES, 6, gl.UNSIGNED_SHORT, 0);
      pending = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0);
      gl.flush();
      return true;
    }
    return {render, update, color};
  }

  let scene, source, loading, frame = 0, camera;
  function redraw() {
    if (!frame && camera) frame = requestAnimationFrame(() => {
      frame = 0;
      if (!scene || !source || !camera) return;
      if (!scene.render(camera)) return redraw();
      canvas.setAttribute("data-painted", "");
    });
  }
  // A standard-density screen can still resolve the 4K source close up.
  // Only upgrade its color texture on a sustained zoom, without allocating
  // a larger framebuffer or changing the still used by the arch.
  let detailTimer, fine, sharpened = false;
  async function sharpen() {
    if (!fine) {
      fine = new Image();
      fine.sizes = "3840px";
      fine.srcset = plate.srcset;
      fine.src = plate.src;
    }
    try {
      await fine.decode();
    } catch {
      return; // The existing texture is still usable.
    }
    if (!scene || !camera || camera.zoom < 1.25 || source.includes("-4k")) return;
    if (fine.currentSrc.includes("-4k")) {
      scene.color(fine);
      sharpened = true;
      redraw();
    }
  }

  canvas.addEventListener("mountain-camera", ({detail}) => {
    camera = canvas.hasAttribute("data-moved") ? detail.view : null;
    if (!camera) canvas.removeAttribute("data-painted");
    clearTimeout(detailTimer);
    if (camera && detail.zoom >= 1.25 && !sharpened && !navigator.connection?.saveData)
      detailTimer = setTimeout(sharpen, 180);
    canvas.dispatchEvent(new CustomEvent("mountain-view", {detail: detail.view}));
    redraw();
  });

  function sync() {
    const active = vista.hasAttribute("data-entered") && !!source;
    canvas.inert = !active;
    canvas.tabIndex = active ? 0 : -1;
    canvas.dataset.ready = String(!!source);
  }

  async function surface() {
    const next = plate.currentSrc;
    if (!scene || source === next || !plate.complete || !plate.naturalWidth) return;
    const large = next.includes("-4k");
    let depth = mountainDepth(large);
    try {
      await depth.decode();
    } catch (error) {
      if (!large) throw error;
      depth = mountainDepth(false);
      await depth.decode();
    }
    if (!scene || plate.currentSrc !== next) return;
    scene.update(large, depth);
    sharpened = large;
    source = next;
    sync();
    redraw();
  }

  async function prepare(data) {
    // Use hardware edge coverage at standard resolution. Avoid a 4x
    // multisample buffer on high-density and touch displays.
    const antialias = matchMedia("(pointer: fine)").matches && !plate.currentSrc.includes("-4k");
    const gl = canvas.getContext("webgl2", {alpha: false, antialias});
    if (!gl) return;
    scene = await renderer(gl, data);
    await surface();
  }

  function fallback(error) {
    if (error) console.warn("Mountain using still view", error);
    canvas.dispatchEvent(new Event("mountain-reset"));
    scene = source = null;
    sync();
  }
  // Download on approach, but leave the scroll path free of context creation,
  // shader compilation, and large texture uploads. Defer them until the
  // mountain fills the screen and the scroll gesture has settled.
  let mesh, nearby = false, timer;
  function schedule() {
    clearTimeout(timer);
    if (loading || !nearby || !vista.hasAttribute("data-entered")) return;
    timer = setTimeout(() => {
      if (mesh) loading = prepare(mesh).catch(fallback);
    }, 80);
  }
  async function download() {
    const response = await fetch("media/mountain.glb");
    if (!response.ok) throw Error("Terrain unavailable");
    mesh = await response.arrayBuffer();
    schedule();
  }
  canvas.addEventListener("webglcontextlost", event => {
    event.preventDefault();
    fallback();
  });
  canvas.addEventListener("webglcontextrestored", () => {
    loading = null;
    schedule();
  });
  plate.addEventListener("load", () => surface().catch(fallback));
  new MutationObserver(() => {
    sync();
    schedule();
  }).observe(vista, {attributeFilter: ["data-entered"]});
  sync();
  window.addEventListener("scroll", schedule, {passive: true});
  let requested = false;
  const proximity = new IntersectionObserver(entries => {
    nearby = entries[entries.length - 1].isIntersecting;
    if (nearby && !requested) {
      requested = true;
      download().catch(fallback);
    }
    schedule();
  }, {rootMargin: "0px 0px 120px 0px"});
  proximity.observe(document.getElementById("mountains"));
})();
