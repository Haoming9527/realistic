// Drag the terrain directly. The renderer handles projection and drawing.
(() => {
  const canvas = document.getElementById("model-canvas");
  const viewport = canvas.closest(".vista") || canvas;
  const ready = () => canvas.dataset.ready === "true" && !canvas.inert;
  const clamp = n => Math.abs(n) < 1e-8 ? 0 : Math.max(-1, Math.min(1, n));
  let x = 0, y = 0, drag = null;
  canvas.dataset.offset = "0,0";

  function turn(horizontal, vertical) {
    const nextX = clamp(horizontal), nextY = clamp(vertical);
    if (x === nextX && y === nextY) return;
    x = nextX;
    y = nextY;
    canvas.dataset.offset = [x, y].join(",");
    canvas.toggleAttribute("data-moved", x !== 0 || y !== 0);
    // Follow deliberate input directly, without drift or inertial animation.
    canvas.dispatchEvent(new CustomEvent("mountain-camera", {detail: {x, y}}));
  }

  function release() {
    if (!drag) return;
    const {id} = drag;
    drag = null;
    canvas.removeAttribute("data-dragging");
    if (canvas.hasPointerCapture(id)) canvas.releasePointerCapture(id);
  }

  function reset() {
    release();
    turn(0, 0);
  }

  canvas.addEventListener("pointerdown", event => {
    if (!ready() || event.button !== 0) return;
    if (!event.isPrimary || drag) {
      release();
      return;
    }
    // The camera canvas can extend beyond the visible crop during the zoom.
    const {width, height} = viewport.getBoundingClientRect();
    if (!width || !height) return;
    const touch = event.pointerType === "touch";
    canvas.setAttribute("data-pointer", "");
    if (!touch) canvas.focus({preventScroll: true});
    canvas.setPointerCapture(event.pointerId);
    drag = {id: event.pointerId, x: event.clientX, y: event.clientY,
            width, height, touch, active: false};
  });

  canvas.addEventListener("pointermove", event => {
    if (event.pointerId !== drag?.id) return;
    if (!ready()) return release();
    const dx = drag.x - event.clientX, dy = event.clientY - drag.y;
    if (!drag.active) {
      if (Math.max(Math.abs(dx), Math.abs(dy)) < (drag.touch ? 7 : 2)) return;
      // Leave vertical swipes and pinch zoom to the browser.
      if (drag.touch && Math.abs(dy) >= Math.abs(dx)) return release();
      drag.active = true;
      canvas.setAttribute("data-dragging", "");
    }
    drag.x = event.clientX;
    drag.y = event.clientY;
    turn(x + 3 * dx / drag.width, drag.touch ? y : y + 2 * dy / drag.height);
  });

  for (const type of ["pointerup", "pointercancel", "lostpointercapture"]) {
    canvas.addEventListener(type, event => {
      if (event.pointerId === drag?.id) release();
    });
  }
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
      case "ArrowLeft": turn(x - .2, y); break;
      case "ArrowRight": turn(x + .2, y); break;
      case "ArrowUp": turn(x, y + .2); break;
      case "ArrowDown": turn(x, y - .2); break;
      case "End": turn(1, y); break;
      case "Home":
      case "Escape": reset(); break;
      default: return;
    }
    event.preventDefault();
  });
})();
