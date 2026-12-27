const mountainDepth = (() => {
  const images = new Map();
  return large => {
    if (!images.has(large)) {
      const depth = new Image();
      depth.src = large ? "media/mountains-depth-4k.png?v=1" : "media/mountains-depth.png?v=2";
      images.set(large, depth);
    }
    return images.get(large);
  };
})();

// A shallow moving layer of water droplets in front of the Cycles inversion.
// The terrain and the air share range.py's level camera and an optical axis along Y.
(() => {
  const view = document.querySelector(".vista");
  const canvas = view.querySelector(".vista-air");
  const plate = view.querySelector("img");
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  let draw, gl, frame = 0, last = null, elapsed = 0;
  let visible = false, loading = false, failed = false;
  let detailed = false, maxUnits = 24;
  // The opening view owns this camera-specific volume. In orbit the
  // terrain shader shades the cloud bank in world space instead.
  const model = document.getElementById("model-canvas");
  model.addEventListener("mountain-camera", () => {
    if (model.hasAttribute("data-moved")) sync();
    else settle();
  });

  // Pack the billows beside the two wind fields so they share the same
  // trilinear sampler. Each rising parcel contributes a rounded front.
  function turbulence() {
    const field = new Uint8Array(4 * 48 ** 3);
    let seed = 142;
    function random() {
      seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
      return seed / 4294967296;
    }
    for (let i = 0; i < field.length; i += 4) {
      field[i] = 256 * random();
      field[i + 1] = 256 * random();
    }

    // Splat the distance to each parcel only as far as its neighbours.
    // All three faces wrap so a curl can cross the tile in any direction.
    const distance = new Float32Array(48 ** 3).fill(64);
    function index(x, y, z) {
      return (x + 48) % 48 + 48 * ((y + 48) % 48 + 48 * ((z + 48) % 48));
    }
    for (let k = 0; k < 48; k += 8) {
      for (let j = 0; j < 48; j += 8) {
        for (let i = 0; i < 48; i += 8) {
          const cx = i + 8 * random(), cy = j + 8 * random(), cz = k + 8 * random();
          const scale = .84 + .32 * random();
          for (let z = Math.floor(cz) - 8; z <= cz + 9; ++z) {
            const dz = (z - cz) ** 2;
            for (let y = Math.floor(cy) - 8; y <= cy + 9; ++y) {
              const dyz = dz + (y - cy) ** 2;
              for (let x = Math.floor(cx) - 8; x <= cx + 9; ++x) {
                const n = index(x, y, z);
                distance[n] = Math.min(distance[n], scale * (dyz + (x - cx) ** 2));
              }
            }
          }
        }
      }
    }
    for (let i = 0; i < distance.length; ++i) distance[i] = Math.sqrt(distance[i]);

    // Convolve over the open western sky once, before any ray is traced.
    // Subtracting the opposite lobe gives zero response in uniform fog.
    function at(x, y, z) {
      return distance[index(x, y, z)];
    }
    for (let z = 0; z < 48; ++z) {
      for (let y = 0; y < 48; ++y) {
        for (let x = 0; x < 48; ++x) {
          const i = index(x, y, z);
          const light = .073 * (at(x-1,y,z+2) - at(x+1,y,z-2))
                      + .045 * (at(x-2,y+1,z+1) - at(x+2,y-1,z-1))
                      + .038 * (at(x-1,y,z+1) - at(x+1,y,z-1));
          field[4*i+2] = Math.round(255 * (1 - distance[i] / 8));
          field[4*i+3] = Math.round(255 * Math.min(1, Math.max(0, .5 + light)));
        }
      }
    }
    return field;
  }

  async function renderer(image, shadow, relief, {vertex, fragment}) {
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
    // Let the browser handle input while the volume shader links.
    while (parallel && !gl.getProgramParameter(program, parallel.COMPLETION_STATUS_KHR)) {
      await new Promise(requestAnimationFrame);
      // Loss invalidates the program even if the context is restored
      // before the next animation frame.
      if (!gl || gl.isContextLost()) return;
      if (!active()) {
        gl.deleteProgram(program);
        return;
      }
    }
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
    gl.useProgram(program);
    gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
    gl.activeTexture(gl.TEXTURE1);
    gl.bindTexture(gl.TEXTURE_3D, gl.createTexture());
    gl.texImage3D(gl.TEXTURE_3D, 0, gl.RGBA8, 48, 48, 48, 0, gl.RGBA, gl.UNSIGNED_BYTE, turbulence());
    gl.texParameteri(gl.TEXTURE_3D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.uniform1i(gl.getUniformLocation(program, "eddies"), 1);
    function map(image, name, unit, internal, format, filter = gl.LINEAR) {
      gl.activeTexture(gl.TEXTURE0 + unit);
      gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
      gl.texImage2D(gl.TEXTURE_2D, 0, internal, format, gl.UNSIGNED_BYTE, image);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, filter);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, filter);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      gl.uniform1i(gl.getUniformLocation(program, name), unit);
    }
    map(image, "terrain", 0, gl.R8, gl.RED, gl.NEAREST);
    map(shadow, "shade", 2, gl.R8, gl.RED);
    map(relief, "valley", 3, gl.RGB8, gl.RGB);
    const time = gl.getUniformLocation(program, "time");
    const camera = gl.getUniformLocation(program, "camera");
    const aim = gl.getUniformLocation(program, "aim");
    if (gl.getError() !== gl.NO_ERROR) throw Error("Cannot initialize air textures");
    return seconds => {
      // On a tall phone most of the wide canvas is outside the viewport.
      // Keep a margin for motion between ticks. Static crops use object-fit,
      // so only scissor a canvas transformed as a whole.
      const {width, height} = canvas;
      let x0 = 0, x1 = width, y0 = 0;
      // At the closest mist sample (3160 m), vertical travel shifts the
      // upper boundary by less than one plate pixel per metre.
      const top = 875;
      const y1 = Math.ceil(height * (1460-top) / 1460);
      if (document.documentElement.classList.contains("travel")) {
        const box = canvas.getBoundingClientRect();
        if (box.width > innerWidth) {
          x0 = Math.max(0, Math.floor(-box.left * width / box.width) - 32);
          x1 = Math.min(width, Math.ceil((innerWidth - box.left) * width / box.width) + 32);
        }
        // Once the arch has cleared, the stage crops the foot of the plate.
        // Use its own bottom edge so scrolling the stage away cannot cut the fog.
        if (width > 1920 && view.style.clipPath === "none") {
          const crop = box.bottom - view.getBoundingClientRect().bottom;
          y0 = Math.max(0, Math.floor(crop * height / box.height) - 32);
        }
      }
      gl.clear(gl.COLOR_BUFFER_BIT);
      gl.enable(gl.SCISSOR_TEST);
      gl.scissor(x0, y0, Math.max(0,x1-x0), Math.max(0,y1-y0));
      gl.uniform1f(time, seconds);
      gl.uniform3f(camera, 0, 0, 1);
      gl.uniform2f(aim, 0, 0);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      gl.disable(gl.SCISSOR_TEST);
    };
  }

  const compact = matchMedia("(max-width: 760px), (pointer: coarse)");

  // Keep at most one draw in flight. Even when the wind clock pauses,
  // the GPU must still finish its outstanding frame.
  let pending = null, misses = 0, timedFrame = false;
  let fastFrames = 0, nativeTrial = false;
  let software = false, readyAt = 0, submitted = 0;

  function tick(now) {
    // sync() cancels this request on pause or failure.
    frame = requestAnimationFrame(tick);
    const interval = compact.matches ? 1000 / 15 : 1000 / 20;
    if (last !== null && now - last < interval - 1) return;
    if (now < readyAt) return;
    if (!active()) return sync();

    // Advance through busy frames, even if the browser skipped several ticks.
    // On resume the null clock excludes the entire hidden interval.
    // A pre-resize or pre-pause draw still owns its fence, but its timing
    // says nothing about the new workload.
    if (last === null) timedFrame = false;
    else elapsed += (now - last) / 1000;
    last = now;
    if (pending) {
      const status = gl.clientWaitSync(pending, 0, 0);
      if (status === gl.TIMEOUT_EXPIRED) {
        ++misses;
        return;
      }
      gl.deleteSync(pending);
      pending = null;
      if (status === gl.WAIT_FAILED) {
        failed = true;
        return sync();
      }
      // Avoid submitting an expensive full-size draw to a slow GPU.
      // Test on the real valley crop, then try native resolution once.
      const previousWidth = canvas.width;
      fastFrames = timedFrame && !misses ? fastFrames + 1 : 0;
      if (fastFrames === 2 && !nativeTrial) {
        nativeTrial = true;
        maxUnits = 40;
        sync();
        last = now;
      } else if (timedFrame && misses >= 2 && canvas.width > 2304) {
        // Draw again immediately after resizing to avoid a blank frame.
        maxUnits = 24;
        sync();
        last = now;
      }
      misses = 0;
      // Software compositing can stall animation callbacks for the entire
      // draw. Give input and scrolling a turn before submitting another.
      if (software && previousWidth === canvas.width && now - submitted > 180) {
        readyAt = now + 220;
        return;
      }
    }

    timedFrame = detailed && canvas.width > 1920;
    submitted = now;
    // Reveal only the new pose. The previous frame may still have been
    // in flight when the user started moving.
    if (canvas.hidden) {
      canvas.hidden = false;
      canvas.animate({opacity: [0, 1]}, 180);
    }
    draw(elapsed);
    pending = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0);
    if (!pending) {
      failed = true;
      return sync();
    }
    gl.flush();
  }

  async function start(large) {
    loading = true;
    try {
      const depth = mountainDepth(large);
      if (draw) {
        // A window moved to a larger display. Update the existing terrain
        // texture on unit zero without recompiling the volume shader.
        await depth.decode();
        if (!draw || !active() || canvas.width <= 1920) return;
        gl.activeTexture(gl.TEXTURE0);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, gl.RED, gl.UNSIGNED_BYTE, depth);
        if (gl.getError() !== gl.NO_ERROR) throw Error("Cannot upgrade terrain depth");
        detailed = true;
        return;
      }
      const shadow = new Image(), relief = new Image();
      shadow.src = "media/mountains-sun.png?v=2";
      relief.src = "media/mountains-wind.png?v=1";
      // Both depth sizes need the same shaders and light maps. Retry at
      // lower resolution only when the depth image itself fails to load.
      const unavailable = () => { failed = true; };
      const [shaders] = await Promise.all([
        import("./air/shaders.js?v=delivery3").catch(unavailable),
        Promise.all([shadow.decode(), relief.decode()]).catch(unavailable),
        depth.decode()
      ]);
      if (!active() || large !== (canvas.width > 1920)) return;
      gl = canvas.getContext("webgl2", {
        alpha: true, antialias: false, depth: false, premultipliedAlpha: true,
        powerPreference: "low-power"
      });
      if (!gl) {
        failed = true;
        return;
      }
      const info = gl.getExtension("WEBGL_debug_renderer_info");
      software = !!info && /swiftshader|llvmpipe|softpipe|software rasterizer/i.test(
        gl.getParameter(info.UNMASKED_RENDERER_WEBGL));
      if (large && gl.getParameter(gl.MAX_TEXTURE_SIZE) < 3840) {
        maxUnits = 20;
        return;
      }
      gl.viewport(0, 0, canvas.width, canvas.height);
      draw = await renderer(depth, shadow, relief, shaders);
      detailed = large;
    } catch {
      // Retry with the smaller map before falling back to the still plate.
      if (large) maxUnits = 20;
      else failed = true;
    } finally {
      loading = false;
      sync();
    }
  }

  // Keep the still inversion during the approach, scroll and camera moves.
  // One quiet period covers both gestures and any trailing camera updates.
  let settling = 0;
  function settle() {
    if (!visible || !view.hasAttribute("data-entered") || reduced.matches || failed) return;
    clearTimeout(settling);
    settling = setTimeout(() => {
      settling = 0;
      sync();
    }, 120);
    if (frame) sync();
  }
  window.addEventListener("scroll", settle, {passive: true});

  function active() {
    return visible && view.hasAttribute("data-entered") && !settling && !document.hidden &&
      !model.hasAttribute("data-moved") &&
      !reduced.matches && !failed && !canvas.hasAttribute("data-obscured") &&
      plate.complete && plate.naturalWidth > 0;
  }

  function sync() {
    if (!active()) {
      canvas.hidden = true;
      cancelAnimationFrame(frame);
      frame = 0;
      last = null;
      return;
    }
    // Keep the exact 96:73 plate ratio during object-fit cropping and zoom.
    // Use extra samples only on large displays with a fine pointer.
    // Allocate once for the fully revealed view, never on a scroll tick.
    const ratio = Math.max(1, window.devicePixelRatio || 1);
    const target = Math.max(view.clientWidth / 96, view.clientHeight / 73);
    const limit = !compact.matches && ratio * target > 20 ? maxUnits : 20;
    const units = Math.min(limit, Math.max(7, Math.ceil(1.16 * ratio * target)));
    if (canvas.width !== 96 * units || canvas.height !== 73 * units) {
      canvas.width = 96 * units;
      canvas.height = 73 * units;
      if (gl) gl.viewport(0, 0, canvas.width, canvas.height);
      last = null;
    }
    if (!loading && (!draw || (units > 20 && !detailed))) start(units > 20);
    if (draw && !frame) {
      readyAt = software ? performance.now() + 250 : 0;
      frame = requestAnimationFrame(tick);
    }
  }

  canvas.addEventListener("webglcontextlost", event => {
    event.preventDefault();
    failed = true;
    pending = null;
    misses = 0;
    fastFrames = 0;
    nativeTrial = false;
    maxUnits = 24;
    detailed = false;
    gl = draw = null;
    sync();
  });
  canvas.addEventListener("webglcontextrestored", () => {
    failed = false;
    sync();
  });
  // A srcset switch can abort img.decode(). Follow the selected image's
  // load state separately from failures of the WebGL maps.
  plate.addEventListener("load", sync);
  plate.addEventListener("error", sync);
  // Moving between monitors can change pixel density without a CSS resize.
  function watchDensity() {
    const density = matchMedia(`(resolution: ${window.devicePixelRatio || 1}dppx)`);
    density.addEventListener("change", () => {
      watchDensity();
      sync();
    }, {once: true});
  }
  watchDensity();
  document.addEventListener("visibilitychange", sync);
  reduced.addEventListener("change", sync);
  compact.addEventListener("change", sync);
  window.addEventListener("resize", sync, {passive: true});
  new MutationObserver(sync).observe(canvas, {attributeFilter: ["data-obscured"]});
  new MutationObserver(() => {
    if (view.hasAttribute("data-entered")) settle();
    else sync();
  }).observe(view, {attributeFilter: ["data-entered"]});
  new IntersectionObserver(entries => {
    const entry = entries[entries.length - 1];
    visible = entry.isIntersecting && entry.intersectionRatio > 0;
    if (visible) settle();
    else sync();
  }, {threshold: 0.001}).observe(view);
})();
