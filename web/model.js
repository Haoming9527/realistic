// The terrain is a smaller copy of the Blender meshes, in metres. The renderer
// has no image input. Even the fine lines follow edges in the exported GLB.
(() => {
  const by = selector => document.querySelector(selector);
  const launch = by(".model-launch");
  const home = by("#model-home");
  const stage = by("#model-stage");
  const dialog = by("#mountain-model");
  const canvas = by("#model-canvas");
  const wire = by(".model-wire");
  const light = by(".model-light");
  const expand = by(".model-expand");
  const back = by(".model-back");
  const reset = by(".model-reset");
  const notice = by(".model-notice");
  const download = by(".model-download");
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");

  // This exporter writes a single GLB buffer, one primitive per mesh, with
  // transforms applied. Convert its indexed triangles once for edge shading.
  function vertices(data) {
    const view = new DataView(data);
    if (view.getUint32(0, true) !== 0x46546c67 || view.getUint32(4, true) !== 2 ||
        view.getUint32(8, true) !== data.byteLength) throw Error("Invalid terrain");
    const end = 20 + view.getUint32(12, true);
    const model = JSON.parse(new TextDecoder().decode(new Uint8Array(data, 20, end - 20)));
    function read(index, type, size, ArrayType) {
      const a = model.accessors[index];
      const b = model.bufferViews[a.bufferView];
      if (a.componentType !== type || b.byteStride || b.buffer !== 0) throw Error("Unexpected layout");
      return new ArrayType(data, end + 8 + (b.byteOffset || 0) + (a.byteOffset || 0), size * a.count);
    }
    const groups = model.meshes.map(mesh => mesh.primitives[0]);
    const count = groups.reduce((n, p) => n + model.accessors[p.indices].count, 0);
    const stream = new ArrayBuffer(count * 16);
    const xyz = new Float32Array(stream);
    const surface = new Uint8Array(stream);
    let j = 0;
    for (const group of groups) {
      const a = group.attributes;
      const p = read(a.POSITION, 5126, 3, Float32Array);
      const n = read(a.NORMAL, 5126, 3, Float32Array);
      const c = read(a.COLOR_0, 5121, 4, Uint8Array);
      const ids = read(group.indices, 5123, 1, Uint16Array);
      for (const id of ids) {
        for (let k = 0; k < 3; k++) {
          xyz[j * 4 + k] = p[id * 3 + k];
          surface[j * 16 + 12 + k] = Math.round(n[id * 3 + k] * 127 + 128);
        }
        surface[j * 16 + 15] = c[id * 4];
        j++;
      }
    }
    return stream;
  }

  const vertex = `#version 300 es
    layout(location=0) in vec3 position;
    layout(location=1) in vec4 surface;
    uniform vec2 size;
    uniform vec2 offset;
    out vec3 bary;
    out vec3 world;
    out vec3 normal;
    out float snow;
    void main(){
      // Translate the eye and keep the central divide in the same place on
      // the sensor. Nearby rocks travel farther than the distant slopes.
      vec3 eye = vec3(185.*offset.x, offset.y > 0. ? 62.*offset.y : 12.*offset.y, -82.*offset.y);
      vec2 ray = (position.xy - eye.xy) / (eye.z - position.z) + eye.xy / (5300. + eye.z);
      float scale = max(size.x/1780., size.y/1240.);
      vec2 sensor = ray * 7160. + vec2(-82.*clamp(1.7-size.x/size.y,0.,1.), -206.);
      float depth = eye.z - position.z;
      const float near = 1250., far = 11000.;
      float z = ((far + near)*depth - 2.*near*far)/(far-near);
      gl_Position = vec4(sensor * (2. * scale / size) * depth, z, depth);
      world = position;
      normal = (surface.xyz * 255. - 128.) / 127.;
      snow = clamp((surface.w * 255. - 148.) / 107., 0., 1.);
      bary = vec3(0.);
      bary[gl_VertexID % 3] = 1.;
    }`;
  const fragment = `#version 300 es
    precision highp float;
    in vec3 bary;
    in vec3 world;
    in vec3 normal;
    in float snow;
    uniform float mesh;
    uniform float side;
    uniform float reveal;
    uniform vec2 size;
    uniform float pixel;
    out vec4 color;
    void main(){
      vec3 face = normalize(cross(dFdx(world), dFdy(world)));
      vec3 n = normalize(gl_FrontFacing ? normal : -normal);
      n = normalize(mix(n,face,.38));
      vec3 lamp = normalize(vec3(side*.88,.53,.22));
      float light = max(0.,dot(n,lamp));
      float ambient = smoothstep(-.55,.75,n.y);
      float air = smoothstep(2900.,9700.,-world.z);
      vec3 shadow = mix(vec3(.055,.13,.19),vec3(.31,.43,.52),ambient);
      vec3 base = mix(shadow,vec3(1.,.83,.63),pow(light,.82));
      base = mix(base,vec3(.72,.82,.88) + light * vec3(.29,.16,.10),snow*.8);
      base = mix(base,vec3(.71,.70,.64),air*.55);
      float low = 1.-smoothstep(-490.,25.,world.y);
      base *= 1.-.43*low;
      // Fade subpixel edges instead of filling dense triangles with solid ink.
      vec3 steps = max(fwidth(bary),vec3(.00001));
      vec3 edge = bary/steps;
      float span = max(max(steps.x,steps.y),steps.z);
      float dist = min(min(edge.x,edge.y),edge.z);
      float line = (1.-smoothstep(.04, .52*pixel+.35,dist)) * min(1.,.20/span);
      vec3 ink = vec3(.035,.105,.16) + base*vec3(.15,.23,.25);
      vec3 grid = mix(ink, mix(vec3(.51,.72,.77),vec3(1.,.80,.54),light),
                      line * (.70+.30*light));
      float curtain = smoothstep(reveal-.08,reveal+.08,gl_FragCoord.x/size.x);
      color = vec4(mix(base,grid,max(mesh,curtain)),1.);
    }`;

  function renderer(gl, data) {
    const program = gl.createProgram();
    for (const [type, text] of [[gl.VERTEX_SHADER,vertex],[gl.FRAGMENT_SHADER,fragment]]) {
      const shader = gl.createShader(type);
      gl.shaderSource(shader, text);
      gl.compileShader(shader);
      if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(shader));
      gl.attachShader(program, shader);
      gl.deleteShader(shader);
    }
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
    gl.useProgram(program);
    const location = name => gl.getUniformLocation(program, name);
    const size = location("size"), eye = location("offset"), mesh = location("mesh"), pixel = location("pixel");
    const side = location("side"), reveal = location("reveal");
    const stream = vertices(data);
    const count = stream.byteLength / 16;
    canvas.dataset.triangles = count / 3;
    const buffer = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    gl.bufferData(gl.ARRAY_BUFFER, stream, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.enableVertexAttribArray(1);
    gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 16, 0);
    gl.vertexAttribPointer(1, 4, gl.UNSIGNED_BYTE, true, 16, 12);
    gl.enable(gl.DEPTH_TEST);
    return (x, y, lines, ratio, sweep) => {
      gl.viewport(0, 0, canvas.width, canvas.height);
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      gl.uniform2f(size, canvas.width, canvas.height);
      gl.uniform2f(eye, x, y);
      gl.uniform1f(mesh, lines);
      gl.uniform1f(side, light.getAttribute("aria-pressed") === "true" ? 1 : -1);
      gl.uniform1f(pixel, ratio);
      gl.uniform1f(reveal, sweep);
      gl.drawArrays(gl.TRIANGLES, 0, count);
    };
  }

  let draw, bytes, frame = 0, intro = 0, pointer, focusBefore;
  let x = 0, y = 0, lines = 0;
  function state(value) {
    stage.dataset.state = dialog.dataset.state = value;
  }
  function refresh() {
    if (!draw || frame || document.hidden) return;
    frame = requestAnimationFrame(time => {
      frame = 0;
      if (!draw) return;
      const {width,height} = stage.getBoundingClientRect();
      if (!width || !height) return;
      const ratio = Math.min(devicePixelRatio, 2, 2280/width, 1720/height);
      const w = Math.ceil(width*ratio), h = Math.ceil(height*ratio);
      if (canvas.width !== w || canvas.height !== h) {
        canvas.width = w;
        canvas.height = h;
      }
      let shift = 0, sweep = 1.1;
      if (intro && !reduced.matches) {
        const t = Math.min(1, (time - intro) / 1750);
        if (t < 1) {
          // Show how the actual triangles meet the shaded surface once.
          sweep = Math.max(-.1, Math.min(1.1, 1.75*t-.12));
          shift = .6 * Math.pow(Math.sin(Math.PI * Math.max(0,t)), 2);
          refresh();
        } else intro = 0;
      }
      draw(x+shift,y,lines,ratio,sweep);
      canvas.dataset.offset = [x,y].join(",");
      state("ready");
    });
  }

  function unavailable() {
    draw = null;
    state("error");
    notice.textContent = "3D view unavailable. Open the GLB in a 3D viewer to explore the terrain.";
  }
  async function load() {
    if (stage.dataset.state !== "idle") return;
    state("loading");
    notice.textContent = "Loading terrain…";
    try {
      const gl = canvas.getContext("webgl2", {alpha:true, antialias:true});
      if (!gl) return unavailable();
      if (!bytes) {
        const res = await fetch(download.href);
        if (!res.ok) throw Error("Model unavailable");
        bytes = await res.arrayBuffer();
      }
      draw = renderer(gl,bytes);
      if (!reduced.matches) intro = performance.now();
      refresh();
    } catch { unavailable(); }
  }
  function move(a,b) {
    intro = 0;
    x = Math.min(1,Math.max(-1,a));
    y = Math.min(1,Math.max(-1,b));
    stage.toggleAttribute("data-moved", x !== 0 || y !== 0);
    refresh();
  }
  canvas.addEventListener("pointerdown",e => {
    if (!e.isPrimary || e.button !== 0) return;
    intro = 0;
    canvas.focus({preventScroll:true});
    canvas.setPointerCapture(e.pointerId);
    pointer = {id:e.pointerId, x:e.clientX,y:e.clientY, a:x, b:y};
  });
  canvas.addEventListener("pointermove",e => {
    if (e.pointerId !== pointer?.id) return;
    move(pointer.a + (pointer.x - e.clientX) * 3 / canvas.clientWidth,
         pointer.b + (e.clientY - pointer.y) * 3 / canvas.clientHeight);
  });
  canvas.addEventListener("lostpointercapture", () => { pointer = null; });
  canvas.addEventListener("keydown",e => {
    const next = {ArrowRight:[x+.2,y],ArrowLeft:[x-.2,y],ArrowUp:[x,y+.2],ArrowDown:[x,y-.2],Home:[0,0]}[e.key];
    if (next) {
      e.preventDefault();
      move(...next);
    }
  });
  wire.addEventListener("click",() => {
    intro = 0;
    lines = 1-lines;
    wire.setAttribute("aria-pressed",String(!!lines));
    refresh();
  });
  light.addEventListener("click",() => {
    intro = 0;
    const on = light.getAttribute("aria-pressed") !== "true";
    light.setAttribute("aria-pressed", String(on));
    stage.toggleAttribute("data-east", on);
    refresh();
  });
  reset.addEventListener("click",() => move(0,0));
  canvas.addEventListener("webglcontextlost",e => {e.preventDefault(); unavailable();});
  canvas.addEventListener("webglcontextrestored",() => {state("idle"); load();});
  new ResizeObserver(refresh).observe(stage);
  document.addEventListener("visibilitychange",refresh);
  const visible = new IntersectionObserver(entries => {
    if (entries.some(e => e.isIntersecting && e.intersectionRatio >= .15)) {
      visible.disconnect();
      load();
    }
  },{threshold:.15});
  visible.observe(home);

  function open(event) {
    focusBefore = event.currentTarget;
    dialog.append(stage);
    dialog.showModal();
    back.focus({preventScroll:true});
    load();
    refresh();
  }
  dialog.addEventListener("close",() => {
    home.append(stage);
    focusBefore?.focus({preventScroll:true});
    refresh();
  });
  reduced.addEventListener("change",() => {intro = 0; refresh();});
  launch.hidden = false;
  launch.addEventListener("click",open);
  expand.addEventListener("click",open);
  // On mobile a drag can consume the synthetic click of a subsequent tap.
  back.addEventListener("pointerup",event => {
    if (event.isPrimary && event.pointerType === "touch" &&
        back.contains(document.elementFromPoint(event.clientX,event.clientY))) {
      dialog.close();
    }
  });
  back.addEventListener("click",() => dialog.close());
})();
