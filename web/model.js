// The visible rectangle is only a crop of the camera's 1920 x 1460 sensor.
// Express aim in that sensor's pixels, so a pinch can keep its subject in place.
(() => {
  const canvas = document.getElementById("model-canvas");
  const viewport = canvas.closest(".vista");
  const image = viewport.querySelector("img");
  const ready = () => canvas.dataset.ready === "true" && !canvas.inert;
  const clamp = (n, lo, hi) => Math.min(hi, Math.max(lo, n));
  const pointers = new Map();
  let x = 0, y = 0, zoom = 1, gesture;
  canvas.dataset.offset = "0,0";
  canvas.dataset.zoom = "1";

  function crop() {
    const box = viewport.getBoundingClientRect(), plate = image.getBoundingClientRect();
    const scale = Math.max(plate.width / 1920, plate.height / 1460);
    const [u, v] = getComputedStyle(image).objectPosition.split(" ").map(n => parseFloat(n) / 100);
    const mx = box.left + box.width / 2, my = box.top + box.height / 2;
    return {
      scale, mx, my, halfW: box.width / (2 * scale), halfH: box.height / (2 * scale),
      cx: (mx - plate.left - u * (plate.width - 1920 * scale)) / scale - 960,
      cy: (my - plate.top - v * (plate.height - 1460 * scale)) / scale - 730,
    };
  }

  // Reserve enough texture for the nearest crag as the eye travels 54 m
  // sideways and 16 m vertically. A wide shot can tighten slightly at its
  // limits. At longer focal lengths, the visitor can pan to either edge.
  function reach(box, horizontal, vertical) {
    const room = Math.max(1.4, zoom);
    return {
      width: 960 - 152 - box.halfW / room - Math.sign(horizontal) * box.cx,
      height: 730 - 46 - box.halfH / room + Math.sign(vertical) * box.cy,
    };
  }
  function pose(box) {
    const {cx, cy, halfW, halfH} = box;
    const {width, height} = reach(box, x, y);
    const dx = x * width, dy = y * height;
    const lens = Math.max(zoom,
      halfW / (960 - Math.abs(cx + dx) - 152 * Math.abs(x)),
      halfH / (730 - Math.abs(cy - dy) - 46 * Math.abs(y)));
    return {
      eye: [54 * x, 16 * y], zoom: lens,
      pan: cx - (cx + dx) * lens, lift: cy - (cy - dy) * lens,
      dx, dy
    };
  }

  function publish(box) {
    const moved = x !== 0 || y !== 0 || zoom !== 1;
    canvas.dataset.offset = [x, y].join(",");
    canvas.dataset.zoom = zoom;
    canvas.toggleAttribute("data-moved", moved);
    canvas.toggleAttribute("data-zoomed", zoom > 1);
    const view = moved ? pose(box) : {eye: [0, 0], zoom: 1, pan: 0, lift: 0};
    canvas.dispatchEvent(new CustomEvent("mountain-camera", {detail: {x, y, zoom, view}}));
  }

  // Move the point under the previous pointer or pinch midpoint to its new
  // screen location. Clamp only after combining the pan and focal length.
  function navigate(box, from, to, factor = 1) {
    const current = pose(box);
    const next = clamp(zoom * factor, 1, 4);
    if (next < 1.001 && factor < 1) {
      x = y = 0;
      zoom = 1;
    } else {
      const lens = factor === 1 ? current.zoom : next;
      const dx = current.dx + ((from.x - box.mx) / current.zoom - (to.x - box.mx) / lens) / box.scale;
      const dy = current.dy + ((to.y - box.my) / lens - (from.y - box.my) / current.zoom) / box.scale;
      zoom = next;
      const {width, height} = reach(box, dx, dy);
      x = clamp(dx / width, -1, 1);
      y = clamp(dy / height, -1, 1);
    }
    publish(box);
  }

  function fingers() {
    const [a, b] = pointers.values();
    if (!b) return a;
    return {x: (a.x + b.x) / 2, y: (a.y + b.y) / 2,
      span: Math.max(2, Math.hypot(a.x - b.x, a.y - b.y))};
  }

  function release() {
    gesture = null;
    for (const id of pointers.keys()) {
      if (canvas.hasPointerCapture(id)) canvas.releasePointerCapture(id);
    }
    pointers.clear();
    canvas.removeAttribute("data-dragging");
  }

  function reset() {
    release();
    if (!x && !y && zoom === 1) return;
    x = y = 0;
    zoom = 1;
    publish();
  }

  canvas.addEventListener("pointerdown", event => {
    if (!ready() || event.button !== 0 || pointers.size >= 2) return;
    const touch = event.pointerType === "touch";
    if (pointers.size && !touch) return;
    canvas.setAttribute("data-pointer", "");
    if (!touch) canvas.focus({preventScroll: true});
    canvas.setPointerCapture(event.pointerId);
    pointers.set(event.pointerId, {x: event.clientX, y: event.clientY});
    gesture = {box: crop(), last: fingers(), touch, active: pointers.size === 2};
  });

  canvas.addEventListener("pointermove", event => {
    if (!gesture || !pointers.has(event.pointerId)) return;
    if (!ready()) return release();
    pointers.set(event.pointerId, {x: event.clientX, y: event.clientY});
    const next = fingers();
    const {last, box, touch} = gesture;
    if (!gesture.active) {
      const dx = Math.abs(next.x - last.x), dy = Math.abs(next.y - last.y);
      if (Math.max(dx, dy) < (touch ? 6 : 2)) return;
      if (touch && zoom === 1 && dy >= dx) return release();
      gesture.active = true;
    }
    canvas.setAttribute("data-dragging", "");
    navigate(box, last, next, next.span ? next.span / last.span : 1);
    gesture.last = next;
  });

  for (const type of ["pointerup", "pointercancel", "lostpointercapture"]) {
    canvas.addEventListener(type, event => {
      if (!pointers.delete(event.pointerId)) return;
      if (!pointers.size || type === "pointercancel") release();
      else gesture.last = fingers();
    });
  }
  // At the opening scale a vertical swipe still belongs to the page.
  canvas.addEventListener("touchmove", event => {
    if (ready() && event.touches.length === 2 && event.cancelable) event.preventDefault();
  }, {passive: false});

  // Passing through the mountain on the way back up must not hijack
  // an ongoing wheel gesture. A trackpad pinch is always intentional.
  let lastScroll = -Infinity;
  window.addEventListener("scroll", () => { lastScroll = performance.now(); }, {passive: true});
  canvas.addEventListener("wheel", event => {
    if (!ready() || !event.cancelable || !event.deltaY || event.metaKey) return;
    const box = crop();
    // Don't intercept visitors scrolling through the page. The wheel controls
    // the camera while the scene is in view, and hands back at either limit.
    if (!event.ctrlKey && (performance.now() - lastScroll < 100 ||
        Math.abs(box.my - innerHeight / 2) > innerHeight * .12 ||
        (event.deltaY > 0 && zoom === 1) || (event.deltaY < 0 && zoom === 4))) return;
    event.preventDefault();
    const unit = event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? innerHeight : 1;
    const delta = event.deltaY * unit * (event.ctrlKey ? .01 : .002);
    const point = {x: event.clientX, y: event.clientY};
    navigate(box, point, point, Math.exp(-clamp(delta, -.65, .65)));
  }, {passive: false});

  window.addEventListener("blur", release);
  canvas.addEventListener("mountain-reset", reset);
  canvas.addEventListener("dblclick", event => {
    if (!ready() || event.button !== 0) return;
    event.preventDefault();
    reset();
  });
  canvas.addEventListener("blur", () => canvas.removeAttribute("data-pointer"));
  canvas.addEventListener("keydown", event => {
    canvas.removeAttribute("data-pointer");
    if (!ready() || event.altKey || event.ctrlKey || event.metaKey) return;
    const box = crop(), center = {x: box.mx, y: box.my};
    switch (event.key) {
      case "ArrowLeft": x = Math.max(-1, x - .15); break;
      case "ArrowRight": x = Math.min(1, x + .15); break;
      case "ArrowUp": y = Math.min(1, y + .15); break;
      case "ArrowDown": y = Math.max(-1, y - .15); break;
      case "End": x = 1; break;
      case "+": case "=": case "-":
        event.preventDefault();
        return navigate(box, center, center, event.key === "-" ? .8 : 1.25);
      case "Home": case "Escape":
        event.preventDefault();
        return reset();
      default: return;
    }
    event.preventDefault();
    publish(box);
  });
  new ResizeObserver(() => {
    if (ready() && (x || y || zoom !== 1)) publish(crop());
  }).observe(viewport);
})();
