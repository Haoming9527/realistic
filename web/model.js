// Orbit angles are radians relative to the opening shot. Keep yaw continuous
// across full turns so crossing the back of the mountain never reverses a drag.
(() => {
  const canvas = document.getElementById("model-canvas");
  const viewport = canvas.closest(".vista");
  const ready = () => canvas.dataset.ready === "true" && !canvas.inert;
  const clamp = (n, lo, hi) => Math.min(hi, Math.max(lo, n));
  const degree = Math.PI / 180;
  const pointers = new Map();
  let yaw = 0, pitch = 0, zoom = 1, gesture;
  canvas.dataset.offset = "0,0";
  canvas.dataset.zoom = "1";

  function publish() {
    const moved = yaw !== 0 || pitch !== 0 || zoom !== 1;
    canvas.dataset.offset = [yaw, pitch].join(",");
    canvas.dataset.zoom = zoom;
    canvas.toggleAttribute("data-moved", moved);
    canvas.toggleAttribute("data-zoomed", zoom > 1);
    const view = {yaw, pitch, zoom};
    canvas.dispatchEvent(new CustomEvent("mountain-camera", {detail: {x: yaw, y: pitch, zoom, view}}));
  }

  function orbit(horizontal, vertical) {
    yaw += horizontal;
    pitch = clamp(pitch + vertical, -.05, 1);
    publish();
  }

  function magnify(factor) {
    const next = clamp(zoom * factor, 1, 4);
    // Undo any rounding left by a reversed pinch so page scrolling resumes.
    zoom = next < 1.001 && factor < 1 ? 1 : next;
    publish();
  }

  function fingers() {
    const [a, b] = pointers.values();
    if (!b) return a;
    return {span: Math.max(2, Math.hypot(a.x - b.x, a.y - b.y))};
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
    if (!yaw && !pitch && zoom === 1) return;
    yaw = pitch = 0;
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
    gesture = {box: viewport.getBoundingClientRect(), last: fingers(), touch, active: pointers.size === 2};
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
    if (next.span) {
      magnify(next.span / last.span);
    } else {
      // Drag the foreground down to raise the camera. Shorten each turn
      // as the field of view narrows for finer control of a close-up.
      orbit((next.x - last.x) / box.width * (touch ? 180 : 160) * degree / zoom,
            (next.y - last.y) / box.height * 90 * degree / zoom);
    }
    gesture.last = next;
  });

  for (const type of ["pointerup", "pointercancel", "lostpointercapture"]) {
    canvas.addEventListener(type, event => {
      if (!pointers.delete(event.pointerId)) return;
      if (!pointers.size || type === "pointercancel") release();
      else {
        gesture.last = fingers();
        gesture.active = false;
      }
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
    const box = viewport.getBoundingClientRect();
    // Don't intercept visitors scrolling through the page. The wheel controls
    // the camera while the scene is in view, and hands back at either limit.
    if (!event.ctrlKey && (performance.now() - lastScroll < 100 ||
        Math.abs(box.top + box.height / 2 - innerHeight / 2) > innerHeight * .12 ||
        (event.deltaY > 0 && zoom === 1) || (event.deltaY < 0 && zoom === 4))) return;
    event.preventDefault();
    const unit = event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? innerHeight : 1;
    const delta = event.deltaY * unit * (event.ctrlKey ? .01 : .002);
    magnify(Math.exp(-clamp(delta, -.65, .65)));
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
    switch (event.key) {
      case "ArrowLeft": orbit(-15 * degree, 0); break;
      case "ArrowRight": orbit(15 * degree, 0); break;
      case "ArrowUp": orbit(0, 7.5 * degree); break;
      case "ArrowDown": orbit(0, -7.5 * degree); break;
      case "End": yaw = Math.PI; publish(); break;
      case "+": case "=": case "-":
        magnify(event.key === "-" ? .8 : 1.25);
        break;
      case "Home": case "Escape": reset(); break;
      default: return;
    }
    event.preventDefault();
  });
  new ResizeObserver(() => {
    if (ready() && (yaw || pitch || zoom !== 1)) publish();
  }).observe(viewport);
})();
