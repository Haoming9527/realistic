// Full azimuth orbit around the doorway summit. The opening still belongs to
// the scroll transition only. Every turned view is shaded from world positions.
(() => {
  const canvas = document.getElementById("model-canvas");
  const vista = canvas.closest(".vista");
  const compact = matchMedia("(max-width: 760px), (pointer: coarse)");
  const restrained = navigator.connection?.saveData ||
    ["slow-2g", "2g", "3g"].includes(navigator.connection?.effectiveType) ||
    navigator.deviceMemory <= 2;
  const small = compact.matches || restrained;
  const common = `
    precision highp float;
    precision highp sampler2D;
    uniform mat3 basis;
    uniform vec3 eye;
    uniform vec2 extent;
    uniform vec2 shift;
    uniform sampler2D heights;
    uniform bool sky;
    float heightAt(vec2 uv) {
      return dot(textureLod(heights, uv, 0.).rg, vec2(6528., 25.5)) - 3000.;
    }
    vec2 ground(vec2 t) {
      vec2 square = t*t;
      return t*(1770. + 11500.*square*square*square);
    }`;
  const vertex = `#version 300 es
    ${common}
    uniform vec2 tile;
    uniform int divisions;
    out vec3 position;
    out vec2 coord;
    void main() {
      if (sky) {
        vec2 corner = vec2(gl_VertexID & 1, gl_VertexID >> 1)*2.-1.;
        gl_Position = vec4(corner, 1., 1.);
        position = basis * vec3((corner-shift)*extent, 1.);
        coord = vec2(0.);
        return;
      }
      int width = divisions + 1;
      vec2 p = vec2(gl_VertexID % width, gl_VertexID / width);
      vec2 t = (tile + p/float(divisions)) * .125 - 1.;
      float n = float(textureSize(heights, 0).x);
      coord = .5 + .5 * t * (n-1.)/n;
      position = vec3(ground(t), heightAt(coord));
      vec3 camera = (position-eye) * basis;
      const float near = 25., far = 26000.;
      float z = ((far+near)*camera.z-2.*near*far)/(far-near);
      gl_Position = vec4(camera.xy/extent + camera.z*shift, z, camera.z);
    }`;
  const fragment = `#version 300 es
    ${common}
    in vec3 position;
    in vec2 coord;
    uniform sampler2D mineral, weather;
    uniform highp sampler3D billows;
    uniform bool fine;
    out vec4 color;
    const vec3 sun = vec3(.0088,.99822,.059);
    float noise2(vec2 p) {
      vec2 f = fract(p);
      return textureLod(weather,(floor(p)+f*f*(3.-2.*f)+.5)/256.,0.).r;
    }
    float cloud(vec2 p) {
      mat2 r = mat2(1.63,1.23,-1.23,1.63);
      float a = .50*noise2(p);
      p = r*p; a += .25*noise2(p);
      p = r*p; a += .14*noise2(p);
      p = r*p; a += .07*noise2(p);
      if (fine) a += .04*noise2(r*p);
      return a;
    }
    vec3 atmosphere(vec3 ray, float glow) {
      float h = smoothstep(-.095,.224,ray.z);
      vec3 low = mix(vec3(.78,.79,.82),vec3(1.,.72,.48),glow);
      vec3 high = mix(vec3(.15,.36,.61),vec3(.72,.49,.40),glow);
      vec3 col = mix(low,high,pow(h,.73));
      col += vec3(.16,.025,-.057) * exp(-40.*abs(ray.z+.004)) * (1.-glow);
      float angle = length(ray-sun);
      // The cloud layer and solar disk stay in the same compass direction.
      vec2 skyUV = ray.xy / max(.05,ray.z+.093);
      float ice = cloud(skyUV*vec2(10.,6.)+1.35*cloud(skyUV*6.));
      col += (ice-.47)*mix(vec3(.12),vec3(.38,.32,.23),glow)*smoothstep(-.016,.08,ray.z);
      col += vec3(1.,.68,.34)*(.43*exp(-angle*17.) + .67*exp(-angle*116.));
      col += (1.-smoothstep(.00435,.00475,angle))*vec3(.56,.72,.81);
      return col;
    }
    // Trace only the portion of a ray inside the inversion. The solid
    // terrain ends the integral, even when two ridges overlap in the view.
    vec3 valley(vec3 ray, float distanceToEye, float glow, vec3 behind) {
      float start = max(0., (eye.z - 2.)/max(.003,-ray.z));
      float end = min(distanceToEye, (eye.z + 620.)/max(.003,-ray.z));
      if (end <= start) return behind;
      // Use camera-centred distance shells. Changing the endpoint on
      // a steep slope must not slide every other sample along the ray.
      float stride = clamp(13./max(.01,-basis[2].z),35.,135.)*(fine ? 1. : 3.);
      float origin = floor(start/stride)*stride;
      // Filter density at the ray step footprint. Unfiltered octaves here
      // alias into rows of dashes when the eye grazes the cloud deck.
      float lod = clamp(log2(max(.01,stride/185.)),0.,2.);
      float opacity = 0.;
      vec3 scattered = vec3(0.);
      for (int i=0; i<88; ++i) {
        float edge = origin + float(i)*stride;
        if (edge >= end || opacity > .992) break;
        float lo = max(start,edge), hi = min(end,edge+stride);
        float dist = .5*(lo+hi);
        vec3 pt = eye+dist*ray;
        vec3 p = pt/vec3(18300.,15600.,10900.);
        p += .010*textureLod(billows, p.zyx*1.83,lod).r;
        float density = .62*textureLod(billows,p,lod).r + .26*textureLod(billows,p.yzx*2.73,lod+.52).r
                      + .12*textureLod(billows,p*6.32,lod+1.17).r;
        if (fine) {
          density += .08*(textureLod(billows,p*11.24,lod+1.35).r-.5);
          density += .045*(textureLod(billows,p.zxy*25.1,lod+1.8).r-.5);
        }
        float q = smoothstep(-.108,.12,density-.55-(pt.z+287.)*.00125);
        float a = (1.-opacity)*(1.-exp(-q*(hi-lo)*.0017));
        float high = smoothstep(-520.,-85.,pt.z);
        float lit = high*(.50+.58*density) + .14*glow;
        vec3 light = mix(vec3(.23,.29,.385),vec3(.71,.73,.80)+vec3(.13,.02,-.09)*glow,lit);
        scattered += a*light;
        opacity += a;
      }
      return behind*(1.-opacity)+scattered;
    }
    vec3 walls(vec3 ray,float glow) {
      float n = float(textureSize(heights,0).x);
      vec2 t = (coord-.5)*2.*n/(n-1.);
      vec2 spacing = ground(t+2./(n-1.))-ground(t-2./(n-1.));
      vec2 stepUV = vec2(1./n,0.);
      vec2 slope = vec2(heightAt(coord+stepUV)-heightAt(coord-stepUV),
                        heightAt(coord+stepUV.yx)-heightAt(coord-stepUV.yx))/spacing;
      vec3 normal = normalize(vec3(-slope, 1.));
      // Blend within a single elevation cell at cast shadow edges. The
      // rock normal stays sharp and snow cover is independent of light.
      vec2 texel = vec2(1./n);
      float shade = textureLod(heights,coord,0.).b;
      if (fine) {
        vec2 d = texel*.74;
        shade = .52*shade + .12*(textureLod(heights,coord+d,0.).b +
          textureLod(heights,coord-d,0.).b + textureLod(heights,coord+vec2(d.x,-d.y),0.).b +
          textureLod(heights,coord+vec2(-d.x,d.y),0.).b);
      }
      float direct = smoothstep(.18,.79,shade);
      float exposure = clamp(shade*3.11,.0,1.);
      // Project the survey into the rock's three principal planes. Fractures
      // follow the face through steep gullies and across the lip of the summit.
      vec3 w = pow(abs(normal),vec3(4.));
      w /= dot(w,vec3(1.));
      vec3 p = position/102.4;
      p.z += .16*p.y - .19*p.x;
      p += .065*vec3(noise2(p.xy),noise2(p.yz),noise2(p.xz));
      float bias = fine ? -.46 : 0.;
      vec3 grain = texture(mineral,p.xy,bias).rgb*w.z + texture(mineral,p.xz,bias).rgb*w.y
        + texture(mineral,p.yz,bias).rgb*w.x - .5;
      vec3 beds = texture(mineral,vec2(p.x-.66*p.y,p.z+.31*p.y)*.257).rgb-.5;
      // Larger striae break up the projected sediment on the distant faces.
      float flecks = cloud(position.xy*.029 + vec2(.03,-.052)*position.z) - .5;
      float seam = grain.r*1.30 + beds.r*.73 + .47*flecks;
      float variation = cloud(position.xy/148. + position.z*.014);
      vec2 d = grain.gb + beds.gb*.62;
      vec3 rockNormal = normalize(normal-2.15*vec3(d.x*(w.y+w.z), d.x*w.x+d.y*w.z, d.y*(w.x+w.y)));
      // Snow survives on shelves and collects inside recessed drainage lines.
      float high = smoothstep(-390.,290.,position.z);
      float snowline = .26 + .265*high + .29*smoothstep(1280.,2700.,length(position.xy))
        + .44*(variation-.46);
      float lip = heightAt(coord+stepUV) + heightAt(coord-stepUV)
                + heightAt(coord+stepUV.yx) + heightAt(coord-stepUV.yx)-4.*heightAt(coord);
      float pocket = clamp(lip/(spacing.x+spacing.y),-.4,.4);
      // Test the bearing slope over a whole drift. A change in a single
      // triangle must not carve teeth along the edge of a snow bank.
      vec2 span = stepUV * 2.6;
      vec2 slopeWide = vec2(heightAt(coord+span)-heightAt(coord-span),
                           heightAt(coord+span.yx)-heightAt(coord-span.yx))/(2.6*spacing);
      float shelf = normalize(vec3(-slopeWide,1.)).z;
      float far = smoothstep(1600.,5000.,length(position.xy));
      float retention = snowline + mix(shelf,normal.z,.37+.22*far) + .36*pocket
        + mix(.25,.075,far)*seam + (.35-.22*far)*flecks;
      float edge = .063 + min(.10,.65*fwidth(retention));
      float snow = smoothstep(1.38-edge,1.38+edge,retention);
      vec3 snowNormal = normalize(vec3(-mix(slope,slopeWide,.64),1.));
      vec3 normalLit = normalize(mix(rockNormal,snowNormal,.84*snow));
      float incidence = max(0., dot(normalLit,sun))*(.11 + .89*direct);
      // Exposed ledges receive warm skylight from the pass. Split the
      // penumbra at the finer bed breaks without cutting into the bank.
      incidence *= clamp(1. - .86*pocket + .21*seam,.56,1.2);
      incidence += .055*max(0.,dot(normalLit,vec3(-.91,-.3,.25)));
      float skylight = (.43+.57*normalLit.z) * (.27+.89*exposure);
      skylight *= 1. - .84*max(0.,pocket)*(1.-.7*snow);
      vec3 rock = vec3(.365,.34,.33)*max(.36,1.+1.21*seam+.55*(variation-.5));
      vec3 base = mix(rock,vec3(.88,.91,.97)*(1.+seam*.21),snow);
      vec3 diffuse = vec3(.20,.28,.41)*skylight + vec3(1.,.48,.19)*incidence*1.82;
      vec3 c = base*sqrt(max(vec3(.001),diffuse));
      // Soft shoulder for bright snow under direct light.
      vec3 over = max(vec3(0.),c-.76);
      c = min(c,vec3(.76)) + over/(1.+over*4.);
      float distanceToEye = length(position-eye);
      float depth = max(0.,distanceToEye-1800.) + max(0.,distanceToEye-6700.)*.90;
      vec3 haze = mix(vec3(.57,.68,.83),vec3(.97,.64,.46),glow);
      c = mix(c,haze,1.-exp(-depth*(.000038+.000030*glow)));
      if (position.z < 2.) c = valley(ray,distanceToEye,glow,c);
      float border = smoothstep(.91,1.,max(abs(t.x),abs(t.y)));
      return mix(c,mix(vec3(.78,.79,.82),vec3(1.,.72,.48),glow),border);
    }
    void main() {
      vec3 ray = normalize(sky ? position : position-eye);
      float glow = exp(-length(ray-sun)*3.5);
      vec3 rgb = sky ? atmosphere(ray,glow) : walls(ray,glow);
      float grain = fract(52.982 * fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));
      color = vec4(rgb+(grain-.5)/255.,1.);
    }`;

  // Reuse one small index buffer per level of detail. Each block has the
  // same spacing along a shared edge, including when changing detail levels.
  function patch(gl, divisions) {
    const indices = new Uint16Array(divisions*divisions*6);
    let i = 0;
    for (let y = 0; y < divisions; y++) for (let x = 0; x < divisions; x++) {
      const a = y*(divisions+1)+x, b = a+divisions+1;
      indices[i++] = a;
      indices[i++] = a+1;
      indices[i++] = b;
      indices[i++] = b;
      indices[i++] = a+1;
      indices[i++] = b+1;
    }
    const buffer = gl.createBuffer();
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, buffer);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, indices, gl.STATIC_DRAW);
    return {buffer, count: indices.length};
  }
  function ground(i) {
    const t = i/8-1;
    return t*(1770+11500*t**6);
  }
  const tiles = Array.from({length:256}, (_, i) => {
    const x = i%16, y = i>>4;
    const dx = (ground(x+1)-ground(x))/2, dy = (ground(y+1)-ground(y))/2;
    return {x,y, cx:ground(x)+dx, cy:ground(y)+dy, dx,dy};
  });

  function orbit({yaw, pitch, zoom}) {
    // Start near the long lens at the arch, then clear the surrounding
    // passes. The right vector rotates with the eye around world Z.
    const turn = Math.min(1, Math.hypot(Math.sin(yaw/2)*2, pitch)*2.45);
    const move = turn*turn*(3-2*turn);
    const clearance = .104 + .052*Math.pow(Math.max(0,-Math.cos(yaw)),10);
    const elevation = Math.max(pitch + clearance*move - .0316, move*.115-.078);
    const c = Math.cos(yaw), s = Math.sin(yaw), a = Math.cos(elevation), b = Math.sin(elevation);
    const right = [c,-s,0], up = [s*b,c*b,a], forward = [s*a,c*a,-b];
    const target = [34 - 124*(1-move)/zoom, 0, 173 - 82*move + (46+49*move)*(1-1/zoom)];
    const eye = target.map((v,i)=>v-5300*forward[i]);
    const focal = 7160*zoom/(1+.52*move);
    const extent = [960/focal,730/focal];
    // Account for the off-centre portrait crop.
    const box = canvas.getBoundingClientRect(), frame = vista.getBoundingClientRect();
    const fill = Math.max(box.width/1920,box.height/1460);
    const [u,v] = getComputedStyle(canvas).objectPosition.split(" ").map(t=>parseFloat(t)/100);
    const cx = (frame.left+frame.width/2-box.left-u*(box.width-1920*fill))/fill-960;
    const cy = (frame.top+frame.height/2-box.top-v*(box.height-1460*fill))/fill-730;
    const shift = [cx/960,-cy/730].map(x=>x*(1-(1-move)/zoom));
    return {eye, right, up, forward, extent, shift};
  }

  function visibleTiles({eye, right, up, forward, extent, shift}) {
    // Reject whole blocks outside the frustum. Include the entire vertical
    // range of the terrain in the bounds to keep silhouettes intact.
    const planes = [];
    for (const [axis, i] of [[right,0],[up,1]]) for (const sign of [-1,1]) {
      const k = (1+sign*shift[i])*extent[i];
      planes.push(axis.map((v,j)=>sign*v+k*forward[j]));
    }
    const visible = [];
    for (const tile of tiles) {
      const x = tile.cx-eye[0], y = tile.cy-eye[1], z = -550-eye[2];
      if (planes.some(([a,b,c])=>a*x+b*y+c*z+Math.abs(a)*tile.dx+
          Math.abs(b)*tile.dy+Math.abs(c)*1500 < 0)) continue;
      tile.depth = x*forward[0]+y*forward[1]+z*forward[2];
      visible.push(tile);
    }
    return visible.sort((a,b)=>a.depth-b.depth);
  }

  async function renderer(gl, relief, rock) {
    const parallel = gl.getExtension("KHR_parallel_shader_compile");
    const program = gl.createProgram();
    for (const [type, source] of [[gl.VERTEX_SHADER,vertex],[gl.FRAGMENT_SHADER,fragment]]) {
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
    const u = {};
    for (const name of ["tile","basis","extent","shift","eye","divisions","sky","fine"])
      u[name] = gl.getUniformLocation(program, name);
    function texture(name, unit, wrap, mips) {
      gl.uniform1i(gl.getUniformLocation(program,name),unit);
      gl.activeTexture(gl.TEXTURE0 + unit);
      gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mips ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, wrap);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, wrap);
    }
    gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
    texture("heights", 0, gl.CLAMP_TO_EDGE, false);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, relief);
    texture("mineral", 1, gl.REPEAT, true);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, rock);
    gl.generateMipmap(gl.TEXTURE_2D);
    const aniso = gl.getExtension("EXT_texture_filter_anisotropic");
    if (aniso && !restrained) {
      const limit = gl.getParameter(aniso.MAX_TEXTURE_MAX_ANISOTROPY_EXT);
      gl.texParameterf(gl.TEXTURE_2D,aniso.TEXTURE_MAX_ANISOTROPY_EXT,Math.min(limit,small ? 2 : 4));
    }
    texture("weather", 2, gl.REPEAT, false);
    const noise = new Uint8Array(256*256);
    let seed = 321;
    for (let i=0; i<noise.length; i++) {
      seed = (Math.imul(1664525,seed)+1013904223)>>>0;
      noise[i] = seed>>>24;
    }
    gl.texImage2D(gl.TEXTURE_2D,0,gl.R8,256,256,0,gl.RED,gl.UNSIGNED_BYTE,noise);
    gl.uniform1i(gl.getUniformLocation(program,"billows"),3);
    gl.activeTexture(gl.TEXTURE3);
    gl.bindTexture(gl.TEXTURE_3D,gl.createTexture());
    gl.texParameteri(gl.TEXTURE_3D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
    const volume = new Uint8Array(64**3);
    for (let i=0; i<volume.length; i++) {
      seed = (Math.imul(1664525,seed)+1013904223)>>>0;
      volume[i] = seed>>>24;
    }
    gl.texImage3D(gl.TEXTURE_3D,0,gl.R8,64,64,64,0,gl.RED,gl.UNSIGNED_BYTE,volume);
    gl.generateMipmap(gl.TEXTURE_3D);
    if (gl.getError() !== gl.NO_ERROR) throw Error("Terrain texture unavailable");
    gl.enable(gl.DEPTH_TEST);
    gl.depthFunc(gl.LEQUAL);
    gl.enable(gl.CULL_FACE);
    const patches = new Map();
    for (const n of [1,16,32,64,128]) if (n <= (relief.width-1)/16) patches.set(n,patch(gl,n));
    const maxGrid = (relief.width-1)/16;
    const info = gl.getExtension("WEBGL_debug_renderer_info");
    const software = info && /swiftshader|llvmpipe|softpipe|software rasterizer/i.test(
      gl.getParameter(info.UNMASKED_RENDERER_WEBGL));
    const maxLevel = software || restrained ? 0 : small ? 1 : 2;
    let pending, missed = 0, clear = 0, level = maxLevel;
    function draw(camera, fine) {
      // Coalesce input while the GPU is busy. Drop a level on repeated
      // fence misses. Require sustained headroom before increasing load.
      if (pending) {
        if (gl.clientWaitSync(pending,0,0) === gl.TIMEOUT_EXPIRED) {
          clear = 0;
          if (++missed >= 2) { level = Math.max(0,level-1); missed = 0; }
          return false;
        }
        gl.deleteSync(pending);
        if (!fine && ++clear >= 20) {
          level = Math.min(maxLevel,level+1);
          clear = missed = 0;
        }
      }
      const pose = orbit(camera);
      const box = canvas.getBoundingClientRect(), view = vista.getBoundingClientRect();
      const density = Math.max(1,devicePixelRatio);
      const needed = Math.max(box.width/96,box.height/73)*density;
      const cap = restrained || software ? 16 : compact.matches ? 26 : 40;
      const units = Math.min(cap,Math.ceil(needed*(fine ? 1.45 : 1)),fine ? cap : [8,13,20][level]);
      if (canvas.width !== units*96) {
        canvas.width = units*96;
        canvas.height = units*73;
      }
      const div = fine ? Math.min(maxGrid, maxLevel && (units>14 || camera.zoom>1.5) ? 128 : 64)
        : [16,32,64][level];
      gl.viewport(0,0,canvas.width,canvas.height);
      // Do not shade pixels outside the visible portion of a portrait crop.
      if (document.documentElement.classList.contains("travel")) {
        gl.enable(gl.SCISSOR_TEST);
        const scale = canvas.width / box.width;
        gl.scissor(Math.floor((view.left-box.left)*scale)-4,Math.floor((box.bottom-view.bottom)*scale)-4,
                   Math.ceil(view.width*scale)+8, Math.ceil(view.height*scale)+8);
      }
      gl.clear(gl.DEPTH_BUFFER_BIT);
      gl.uniform3fv(u.eye,pose.eye);
      gl.uniformMatrix3fv(u.basis,false,[...pose.right,...pose.up,...pose.forward]);
      gl.uniform2fv(u.extent,pose.extent);
      gl.uniform2fv(u.shift,pose.shift);
      gl.uniform1i(u.sky,0);
      gl.uniform1i(u.fine,fine);
      gl.uniform1i(u.divisions,div);
      const mesh = patches.get(div);
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,mesh.buffer);
      for (const tile of visibleTiles(pose)) {
        gl.uniform2f(u.tile,tile.x,tile.y);
        gl.drawElements(gl.TRIANGLES,mesh.count,gl.UNSIGNED_SHORT,0);
      }
      gl.uniform1i(u.sky,1);
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,patches.get(1).buffer);
      gl.drawElements(gl.TRIANGLES,6,gl.UNSIGNED_SHORT,0);
      gl.disable(gl.SCISSOR_TEST);
      pending = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE,0);
      gl.flush();
      return true;
    }
    return draw;
  }

  let scene, loading, frame = 0, camera, settled, fine = false;
  function redraw() {
    if (frame || !scene || !camera || canvas.inert || document.hidden) return;
    frame = requestAnimationFrame(() => {
      frame = 0;
      if (!scene || !camera || canvas.inert) return;
      if (!scene(camera,fine)) return redraw();
      canvas.setAttribute("data-painted","");
      if (fine) canvas.setAttribute("data-settled","");
    });
  }
  canvas.addEventListener("mountain-camera", ({detail}) => {
    camera = canvas.hasAttribute("data-moved") ? detail.view : null;
    clearTimeout(settled);
    canvas.removeAttribute("data-settled");
    if (!camera) {
      canvas.removeAttribute("data-painted");
      return;
    }
    fine = false;
    redraw();
    settled = setTimeout(() => { fine = true; redraw(); },140);
  });

  function sync() {
    const active = vista.hasAttribute("data-entered") && !!scene;
    canvas.inert = !active;
    canvas.tabIndex = active ? 0 : -1;
    canvas.dataset.ready = String(!!scene);
  }
  function fallback(error) {
    if (error) console.warn("Mountain using still view",error);
    canvas.dispatchEvent(new Event("mountain-reset"));
    scene = null;
    sync();
  }
  function image(url) {
    const source = new Image();
    source.decoding = "async";
    source.src = url;
    return source.decode().then(()=>source);
  }
  async function prepare() {
    const maps = await assets;
    if (!maps || !nearby || !vista.hasAttribute("data-entered")) {
      loading = null;
      return;
    }
    const gl = canvas.getContext("webgl2",{alpha:false,antialias:false});
    if (!gl || gl.isContextLost()) return;
    scene = await renderer(gl,...maps);
    sync();
  }
  // No GPU initialization during the scroll through the arch. Keep the
  // original render visible until the first real orbit frame reaches the GPU.
  let assets, nearby = false, timer;
  function schedule() {
    clearTimeout(timer);
    if (loading || !nearby || !vista.hasAttribute("data-entered")) return;
    timer = setTimeout(()=>{ loading = prepare().catch(fallback); },100);
  }
  canvas.addEventListener("webglcontextlost", e=>{e.preventDefault(); fallback();});
  canvas.addEventListener("webglcontextrestored", ()=>{loading=null; schedule();});
  new MutationObserver(()=>{sync(); schedule();}).observe(vista,{attributeFilter:["data-entered"]});
  window.addEventListener("scroll",schedule,{passive:true});
  document.addEventListener("visibilitychange",redraw);
  sync();
  // The marker spans the final mountain view. On shorter screens and with
  // reduced motion it starts directly below the hero. Wait for a real part
  // of that view before fetching the elevation data and rock texture.
  const approach = .2;
  new IntersectionObserver(entries=>{
    nearby = entries[entries.length-1].intersectionRatio >= approach;
    if (nearby && !assets) {
      const low = "media/mountain-orbit-small.png";
      const relief = small ? image(low) : image("media/mountain-orbit.png").catch(()=>image(low));
      assets = Promise.all([relief,image("media/mountain-rock.jpg")]).catch(fallback);
    }
    schedule();
  },{threshold:approach}).observe(document.getElementById("mountains"));
})();
