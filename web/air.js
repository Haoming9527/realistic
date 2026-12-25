// A shallow moving layer of water droplets in front of the Cycles inversion.
// The terrain and the air share range.py's level camera and an optical axis along Y.
(() => {
  const view = document.querySelector(".vista");
  const canvas = view.querySelector(".vista-air");
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  let draw, gl, frame = 0, last = 0, elapsed = 0;
  let visible = false, loading = false, failed = false;

  const vertex = `#version 300 es
    out vec2 uv;
    void main() {
      vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);
      uv = vec2(p.x, 1.0 - p.y);
      gl_Position = vec4(2.0 * p - 1.0, 0.0, 1.0);
    }`;
  const fragment = `#version 300 es
    precision highp float;
    precision highp sampler3D;
    uniform sampler2D terrain;
    uniform sampler3D eddies;
    uniform float time;
    in vec2 uv;
    out vec4 colour;
    uniform sampler2D shade;
    // Smooth the lattice before trilinear sampling. The noise moves in world
    // space. Roll the bank about its long axis as it crosses the pass.
    float field(vec3 q) {
      vec3 f = fract(q);
      return texture(eddies,(floor(q)+f*f*(3.-2.*f)+.5)/48.).r - .5;
    }
    // The wind drives long rolls across the pass. Break their crests into
    // smaller curls. A lean in the vertical axis lets the wisp tops shear.
    float cloud(vec3 p, bool lighting) {
      float speed = 3.6 + .0013*(p.y-3900.);
      float rear = smoothstep(3600.,4680.,p.y);
      float scale = mix(165.,74.,rear);
      vec3 q = vec3((p.x-speed*time+.36*p.z)/scale,(p.y-time*.56)/134.,p.z/63.);
      float swell = field(q);
      q.z += .55*swell - .008*time;
      vec3 v = vec3(q.x+.38*q.y,q.y-.38*q.x,q.z);
      float roll = field(v*2.14 + vec3(4.,.4*swell,0.));
      float ripple = field(v*4.72 + vec3(.71*roll,1.,.58*swell-.01*time));
      float eddy = 89.*swell + 47.*roll + 22.*ripple;
      if (!lighting) {
        float curl = field(q*11.3 + roll + ripple*.53);
        float spray = field(q*24.2 + ripple + curl*.72);
        eddy += 12.*curl + 5.*spray;
      }
      float flank = 62.*smoothstep(93.,348.,-p.x)-57.*smoothstep(128.,310.,p.x);
      return -206. + .081*(p.y-3200.) + flank + eddy*(1.12-.39*rear) - p.z;
    }

    void main() {
      colour = vec4(0.);
      vec2 pixel = uv * vec2(1920.,1460.);
      if (pixel.y < 875.) return;
      float depth = texture(terrain,uv).r*12750.;
      if (depth <= 3160.) return;
      vec2 slope = vec2(pixel.x-960.,956.-pixel.y)/7160.;
      // Sample at world-space intervals to keep the fine droplet
      // structure attached to the air through every zoom level.
      for (int i=0;i<46;++i) {
        float d = 3160.+40.*float(i);
        if (d >= depth || colour.a > .986) break;
        float lengthM = min(40.,depth-d);
        d += .5*lengthM;
        vec3 p = vec3(slope.x*d,d,slope.y*d);
        if (p.z >= 36.) continue;
        float h = cloud(p,false);
        if (h < -12.) continue;
        float edge = smoothstep(-12.,16.,h) * (1.-smoothstep(10.,36.,p.z));
        float body = smoothstep(3160.,3440.,p.y) * (1.-smoothstep(4590.,4990.,p.y));
        float air = 1.-exp(-.0075*lengthM*edge*body);
        // Sample overhead and towards the bright western opening in the
        // valley. The illuminated edges are thinner than the shaded core.
        float close = cloud(p+vec3(-5.,11.,9.),true);
        float far = cloud(p+vec3(-18.,47.,23.),true);
        float occ = .58*smoothstep(-14.,16.,close)+.42*smoothstep(-23.,17.,far);
        float sky = exp(-.011*max(h,0.)-1.69*occ);
        vec2 cell = (p.xy-vec2(-680.,3100.))/vec2(2.,5.);
        float blocker = texture(shade,(cell+.5)/vec2(681.,381.)).r*690.-400.;
        float r = max(1.4,.00465*(5280.-d));
        float sun = smoothstep(-r,r,p.z-blocker);
        float opening = smoothstep(-392.,0.,p.z-blocker);
        vec3 shadow = mix(vec3(.36,.381,.465),vec3(.614,.546,.541),opening);
        vec3 bright = mix(vec3(.896,.81,.764),vec3(1.1,.882,.724),opening);
        vec3 tint = mix(shadow,bright,sky) + sun*vec3(.28,.175,.09);
        colour += (1.-colour.a)*vec4(min(tint,vec3(1.)),1.)*air;
      }
    }`;

  function renderer(gl, image, shadow) {
    const program = gl.createProgram();
    for (const [type, source] of [[gl.VERTEX_SHADER, vertex], [gl.FRAGMENT_SHADER, fragment]]) {
      const shader = gl.createShader(type);
      gl.shaderSource(shader, source);
      gl.compileShader(shader);
      gl.attachShader(program, shader);
      gl.deleteShader(shader);
    }
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
    gl.useProgram(program);
    gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
    gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, gl.RED, gl.UNSIGNED_BYTE, image);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
    const field = new Uint8Array(48 ** 3);
    let seed = 142;
    for (let i = 0; i < field.length; ++i) {
      seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
      field[i] = seed >>> 24;
    }
    gl.activeTexture(gl.TEXTURE1);
    gl.bindTexture(gl.TEXTURE_3D, gl.createTexture());
    gl.texImage3D(gl.TEXTURE_3D, 0, gl.R8, 48, 48, 48, 0, gl.RED, gl.UNSIGNED_BYTE, field);
    gl.texParameteri(gl.TEXTURE_3D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.uniform1i(gl.getUniformLocation(program, "eddies"), 1);
    gl.activeTexture(gl.TEXTURE2);
    gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, gl.RED, gl.UNSIGNED_BYTE, shadow);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.uniform1i(gl.getUniformLocation(program, "shade"), 2);
    const time = gl.getUniformLocation(program, "time");
    if (gl.getError() !== gl.NO_ERROR) throw Error("Cannot initialize air textures");
    return seconds => {
      // On a tall phone most of the wide canvas is outside the viewport.
      // Keep a margin for motion between ticks. Static crops use object-fit,
      // so only scissor horizontally when the canvas is transformed as a whole.
      const {width, height} = canvas;
      let x0 = 0, x1 = width;
      if (document.documentElement.classList.contains("travel")) {
        const box = canvas.getBoundingClientRect();
        if (box.width > innerWidth) {
          x0 = Math.max(0, Math.floor(-box.left * width / box.width) - 32);
          x1 = Math.min(width, Math.ceil((innerWidth - box.left) * width / box.width) + 32);
        }
      }
      gl.clear(gl.COLOR_BUFFER_BIT);
      gl.enable(gl.SCISSOR_TEST);
      gl.scissor(x0, 0, Math.max(0,x1-x0), Math.ceil(height * (1460-875) / 1460));
      gl.uniform1f(time, seconds);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      gl.disable(gl.SCISSOR_TEST);
    };
  }

  const compact = matchMedia("(max-width: 760px), (pointer: coarse)");

  function tick(now) {
    // Wind runs on elapsed visible time. Cap the cadence and never catch
    // up a hidden tab's missing seconds or redraw for every scroll event.
    const dt = now - last;
    const interval = compact.matches ? 1000 / 15 : 1000 / 20;
    if (!last || dt >= interval - 1) {
      if (last) elapsed += Math.min(dt, 250) / 1000;
      last = now;
      draw(elapsed);
    }
    frame = requestAnimationFrame(tick);
  }

  async function start() {
    loading = true;
    try {
      const depth = new Image(), shadow = new Image();
      depth.src = "media/mountains-depth.png?v=1";
      shadow.src = "media/mountains-sun.png?v=1";
      await Promise.all([depth.decode(), shadow.decode(), view.querySelector("img").decode()]);
      if (!active()) return;
      gl = canvas.getContext("webgl2", {
        alpha: true, antialias: false, depth: false, premultipliedAlpha: true,
        powerPreference: "low-power"
      });
      if (!gl) throw Error("WebGL 2 unavailable");
      gl.viewport(0, 0, canvas.width, canvas.height);
      draw = renderer(gl, depth, shadow);
    } catch {
      // The render beneath the transparent layer is always available.
      failed = true;
    } finally {
      loading = false;
      sync();
    }
  }

  function active() {
    return visible && !document.hidden && !reduced.matches && !failed &&
      !canvas.hasAttribute("data-obscured");
  }

  function sync() {
    const running = active();
    canvas.hidden = !draw || !running;
    if (!running) {
      cancelAnimationFrame(frame);
      frame = last = 0;
      return;
    }
    // Keep the exact 96:73 plate ratio during object-fit cropping and zoom.
    const units = compact.matches ? 6 : 9;
    if (canvas.width !== 96 * units || canvas.height !== 73 * units) {
      canvas.width = 96 * units;
      canvas.height = 73 * units;
      if (gl) gl.viewport(0, 0, canvas.width, canvas.height);
      last = 0;
    }
    if (!draw && !loading) start();
    else if (draw && !frame) frame = requestAnimationFrame(tick);
  }

  canvas.addEventListener("webglcontextlost", event => {
    event.preventDefault();
    failed = true;
    gl = draw = null;
    sync();
  });
  canvas.addEventListener("webglcontextrestored", () => {
    failed = false;
    sync();
  });
  document.addEventListener("visibilitychange", sync);
  reduced.addEventListener("change", sync);
  compact.addEventListener("change", sync);
  new MutationObserver(sync).observe(canvas, {attributeFilter: ["data-obscured"]});
  new IntersectionObserver(entries => {
    const entry = entries[entries.length - 1];
    visible = entry.isIntersecting && entry.intersectionRatio > 0;
    sync();
  }, {threshold: 0.001}).observe(view);
})();
