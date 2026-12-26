(() => {
  const find = id => document.getElementById(id);
  const notice = find("notice");
  let timer = 0;
  function announce(message) {
    clearTimeout(timer);
    notice.textContent = message;
    notice.hidden = false;
    timer = setTimeout(() => { notice.hidden = true; }, 2300);
  }
  for (const button of document.querySelectorAll("button[data-target]")) {
    const source = find(button.dataset.target);
    const icon = button.querySelector("use");
    button.addEventListener("click", async () => {
      const text = source.textContent.trim();
      try {
        await navigator.clipboard.writeText(text);
      } catch {
        const selection = window.getSelection();
        selection.selectAllChildren(source);
        let success = false;
        try { success = document.execCommand("copy"); } catch {}
        if (!success) {
          announce("Text selected. Use your device’s copy command.");
          return;
        }
        selection.removeAllRanges();
      }
      icon.setAttribute("href", "#tick");
      announce(source.id === "shared" ? "Prompt copied" : "Install instructions copied");
      setTimeout(() => icon.setAttribute("href", "#copy"), 2000);
    });
  }

  const tabs = [...document.querySelectorAll('[role="tab"]')];
  function installVia(chosen) {
    for (const tab of tabs) {
      const active = tab === chosen;
      tab.setAttribute("aria-selected", active);
      tab.tabIndex = active ? 0 : -1;
      find(tab.getAttribute("aria-controls")).hidden = !active;
    }
  }
  tabs.forEach((tab, i) => {
    tab.addEventListener("click", () => installVia(tab));
    tab.addEventListener("keydown", event => {
      const key = event.key;
      const index = {ArrowLeft: i - 1, ArrowRight: i + 1, Home: 0, End: tabs.length - 1}[key];
      if (index === undefined) return;
      event.preventDefault();
      const chosen = tabs[(index + tabs.length) % tabs.length];
      installVia(chosen);
      chosen.focus();
    });
  });
  installVia(tabs[0]);
  document.querySelector(".tabs").hidden = false;

  const pair = find("pair");
  const reveal = find("reveal");
  const ends = [...pair.querySelectorAll("[data-position]")];
  const frames = find("frames");

  let split = 50;
  function show(amount) {
    // A right-to-left range reveals the right-hand image as the divider moves left.
    // Keep pixel-level drag precision while retaining whole-percent keyboard steps.
    split = Math.max(0, Math.min(100, 100 - amount));
    pair.style.setProperty("--split", split + "%");
    const single = split === 0 || split === 100;
    pair.classList.toggle("single", single);
    reveal.value = single ? 100 - split : Math.max(1, Math.min(99, Math.round(amount)));
    const value = reveal.valueAsNumber;
    ends.forEach(button => button.setAttribute("aria-pressed", button.dataset.position === reveal.value));
    const description = value === 0 ? ends[0].textContent :
      value === 100 ? ends[1].textContent : value + "% " + ends[1].textContent;
    reveal.setAttribute("aria-valuetext", description);
  }

  reveal.addEventListener("input", () => show(reveal.value));
  ends.forEach(button => {
    const choose = () => show(button.dataset.position);
    button.addEventListener("click", choose);
    // A tap that stops a touch fling can deliver pointerup without a click.
    button.addEventListener("pointerup", event => {
      if (!event.isPrimary || event.pointerType !== "touch") return;
      if (button.contains(document.elementFromPoint(event.clientX, event.clientY))) choose();
    });
  });

  const scenes = [...document.querySelectorAll("[data-scene]")];
  const strip = document.querySelector(".scenes");
  const prompt = find("shared");
  const images = [...frames.querySelectorAll("img")];
  const settings = find("benchmark");
  const gallery = {
    demo: {
      prompt: prompt.textContent,
      width: 1500,
      alt: images.map(image => image.alt),
      record: "blender/2026-12-26-station",
    },
    hangar: {
      prompt: "Use Unreal Engine 5 to photograph a Boeing 747-400 in a vast maintenance hangar before dawn, with amber work lamps lighting the nearest engine’s fan blades and exposed piping under raised cowls and the distinctive upper deck rising above service platforms in cool skylight. Save a direct 1280 × 720 capture of the native 3D viewport as view.png.",
      width: 1280,
      alt: ["Without the skill. A Boeing 747-400 with service platforms beside its nose and an open engine lit by amber work lamps.", "With Realistic. A 747 with amber work lights on the open engine, service stairs and cones on a reflective hangar floor."],
      record: "unreal/2026-12-26-night-shift",
    },
    iss: {
      prompt: "Use Godot 4.5 with only native 3D geometry and procedural materials to photograph the International Space Station from an approaching spacecraft at sunrise, its golden solar arrays, long truss and connected modules lit by grazing sunlight above the blue rim and cloud bands of Earth. Save the 1280 × 720 opening view as view.png.",
      width: 1280,
      alt: ["Without the skill. The International Space Station’s golden solar arrays flank white modules above Earth’s blue rim.", "With Realistic. Sunlight catches paired solar arrays around the ISS above a blue arc of Earth."],
      record: "godot/2026-12-26-iss",
    },
    pier: {
      prompt: "Use Three.js to model a realistic working harbor on an overcast morning with an iron mooring bollard, coiled rope and a fishing boat beyond the wet quay, using only 3D geometry and procedural materials.",
      width: 1440,
      alt: ["Without the skill. A rope around an iron bollard and a turquoise fishing boat in front of misty cranes.", "With Realistic. A rusted iron bollard and braided rope on a damp quay facing a blue fishing boat."],
      record: "threejs/2026-12-26-pier",
    },
  };
  let generation = 0, requested = "";
  async function select(id) {
    if (!Object.hasOwn(gallery, id)) return;
    const item = gallery[id];
    const tab = scenes.find(button => button.dataset.scene === id);
    const ticket = ++generation;
    requested = id;
    pair.setAttribute("aria-busy", "true");
    // Decode both files before changing any label, link or visible image.
    let loaded;
    try {
      loaded = await Promise.all(["without", "with"].map(async side => {
        const name = id === "hangar" ? "flight" : id;
        const base = "media/optimized/" + name + "-" + side + "-";
        const image = new Image();
        image.sizes = "min(90vw, 1312px)";
        image.srcset = [320, 640, 960, item.width].map(w => base + w + ".webp " + w + "w").join(", ");
        image.src = base + item.width + ".webp";
        await image.decode();
        return image;
      }));
    } catch {
      if (ticket !== generation) return;
      pair.removeAttribute("aria-busy");
      announce("Couldn’t load this pair. Try again.");
      return;
    }
    if (ticket !== generation) return;
    scenes.forEach(button => button.setAttribute("aria-pressed", button === tab));
    find("pair-title").textContent = tab.querySelector("span").textContent;
    find("chapter").textContent = "0" + (scenes.indexOf(tab) + 1) + " / 0" + scenes.length;
    find("engine").textContent = tab.querySelector("small").textContent;
    frames.style.aspectRatio = `${loaded[0].naturalWidth} / ${loaded[0].naturalHeight}`;
    loaded.forEach((image, i) => {
      images[i].width = image.naturalWidth;
      images[i].height = image.naturalHeight;
      images[i].sizes = image.sizes;
      images[i].srcset = image.srcset;
      images[i].src = image.src;
      images[i].alt = item.alt[i];
    });
    prompt.textContent = item.prompt;
    settings.href = "https://github.com/Haoming9527/realistic/tree/main/benchmarks/" + item.record;
    show(50);
    pair.removeAttribute("aria-busy");
    find("status").textContent = tab.getAttribute("aria-label") || tab.innerText;
  }

  const root = document.documentElement;
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const night = find("top"), stage = document.querySelector(".stage");
  const poster = document.querySelector(".hero-art");
  const vista = document.querySelector(".vista");
  const front = document.querySelector(".front .wrap");
  const caption = document.querySelector(".prologue");
  const range = vista.querySelector("img");
  const terrain = find("model-canvas");
  const air = vista.querySelector(".vista-air");
  const mistRow = 875;
  const journey = document.querySelector(".journey");
  const clamp = x => Math.min(1, Math.max(0, x));
  const smooth = x => x * x * (3 - 2 * x);
  let route, frame = 0, previous = -1, lastTime = 0;

  function measure() {
    const width = root.clientWidth, height = window.innerHeight;
    const moving = !reduced.matches && height >= 540 && (width > 760 || height >= 635);
    const stacked = width <= 900;
    // Short and reduced-motion screens use the very same controls without pinning.
    const pinned = !reduced.matches && height >= (stacked
      ? 534 + Math.min(width * .94, 660) / 1.65 : 670);
    root.classList.toggle("travel", moving);
    root.classList.toggle("chapters", pinned);
    for (const node of [front, poster, vista, range, terrain, air, caption]) node.removeAttribute("style");
    front.inert = false;
    caption.inert = false;
    const box = poster.getBoundingClientRect();
    const scene = stage.getBoundingClientRect();
    route = {
      moving, pinned, width, height: scene.height,
      size: box.width, x: box.left + box.width / 2, y: box.top - scene.top + box.height / 2,
      length: night.offsetHeight - scene.height, step: find("departure").offsetTop,
    };
    if (!moving) {
      // Locate the mist in the static object-fit: cover crop once per resize.
      const h = vista.offsetHeight;
      const scale = Math.max(width / 1920, h / 1460);
      const y = parseFloat(getComputedStyle(range).objectPosition.split(" ")[1]) / 100;
      route.mistHeight = h - (h - 1460 * scale) * y - mistRow * scale;
    }
    if (frame) cancelAnimationFrame(frame);
    previous = -1;
    update();
  }

  function enter(progress) {
    if (progress === previous) return;
    previous = progress;
    const {width, height, x, y, size} = route;
    // The same opaque terrain stays in the doorway throughout the move.
    // Only the warm air between the viewer and the mountain clears.
    vista.style.setProperty("--haze", .30 * (1 - smooth(clamp(progress / .52))));
    const travel = Math.max(0, progress - .12);
    const move = smooth(clamp(travel / .65));
    const dx = (width / 2 - x) * move, dy = (height / 2 - y) * move;
    const end = Math.max(width * 3.4, height * 3.25);
    const side = size + (end - size) * Math.pow(smooth(clamp(travel / .74)), 2.7);
    poster.style.transform = 'translate(' + dx + 'px,' + dy + 'px) scale(' + side / size + ')';
    poster.style.visibility = progress >= .86 ? "hidden" : "visible";

    // The inner rim is centered 4px to the left of the 1254px artwork center.
    const left = x + dx - 272 * side / 1254, top = y + dy - 361 * side / 1254;
    const right = width - left - 536 * side / 1254, bottom = height - top - 684 * side / 1254;
    const radius = 268 * side / 1254;
    vista.style.clipPath = progress >= .86 ? "none" :
      'inset(' + [top, right, bottom, left].join('px ') + 'px round ' + radius + 'px ' + radius + 'px 0 0)';

    // Row 490 in the full Blender image passes through the center of the
    // opening. The 66px solar disk stays fixed relative to the same summit.
    const start = size / (1254 * 1.33);
    // A portrait crop can show more of the pass below the illustrated peak.
    const portrait = smooth(clamp((1.13 - width / height) / .51));
    const finish = Math.max(width / 1860, height / (1140 + 198 * portrait)) *
      (1 + .04 * smooth(progress));
    const zoom = start * (1 - move) + finish * move;
    const cx = x + dx - width / 2 - 4 * size / 1254 * (1 - move)
      - 154 * zoom * portrait * move;
    const offset = Math.max(height / 2 - 729 * finish, 156 * finish - .215 * height);
    const targetY = y + dy - height / 2 + (240 * start - 19 * size / 1254) * (1 - move)
      + offset * move;
    // Keep the bottom edge covered as the near rim crosses the viewport.
    const cy = Math.max(targetY, height / 2 - Math.max(0, bottom) - 729 * zoom);
    range.style.transform = 'translate(' + cx + 'px,' + cy + 'px) scale(' + zoom + ')';
    terrain.style.transform = air.style.transform = range.style.transform;
    // The mist only needs a GPU frame when the opening reaches the valley.
    const mistTop = height / 2 + cy + (mistRow - 730) * zoom;
    air.toggleAttribute("data-obscured", mistTop >= height - Math.max(0, bottom));
    const leaving = smooth(clamp(progress / .23)), arriving = smooth(clamp((progress - .77) / .20));
    front.style.opacity = 1 - leaving;
    front.style.transform = 'translateY(' + -36 * leaving + 'px)';
    if (front.inert !== (leaving === 1)) front.inert = leaving === 1;
    caption.style.opacity = arriving;
    caption.style.transform = 'translateY(' + 18 * (1 - arriving) + 'px)';
    if (caption.inert !== (arriving === 0)) caption.inert = arriving === 0;
  }

  function update(time) {
    frame = 0;
    const offset = -journey.getBoundingClientRect().top;
    const opening = night.getBoundingClientRect();
    // The entrance needs only the arch-sized plate. Upgrade the same view
    // as the visitor starts the approach, before it fills the screen.
    if (opening.top < 0 && !range.dataset.expanded) {
      range.dataset.expanded = "true";
      range.sizes = "max(107.36vw, clamp(150svh, 60vw + 111svh, 175.16svh))";
    }
    if (route.moving) {
      const target = clamp(-opening.top / route.length);
      // Finish the approach when the mountain fills the viewport.
      const interpolate = previous >= 0 && Number.isFinite(time) && opening.bottom > route.height + 1;
      const dt = Math.min(32, (time - lastTime) || 16);
      const delta = target - previous;
      if (interpolate && Math.abs(delta) > .0002) {
        enter(previous + delta * (1 - Math.exp(-dt / 62)));
        frame = requestAnimationFrame(update);
      } else enter(target);
      lastTime = time;
    } else {
      const mistTop = opening.bottom - route.mistHeight;
      air.toggleAttribute("data-obscured", route.mistHeight <= 0 || mistTop >= innerHeight);
    }
    // Rejoin the original camera before the arch comes back into view.
    const entered = !route.moving || previous >= .86;
    if (vista.hasAttribute("data-entered") !== entered) {
      vista.toggleAttribute("data-entered", entered);
      if (!entered) terrain.dispatchEvent(new Event("mountain-reset"));
    }
    if (offset < -innerHeight) return;
    if (!route.pinned) {
      if (!requested) select("pier");
      return;
    }
    const chapter = Math.round(clamp(offset / (route.step * (scenes.length - 1))) * (scenes.length - 1));
    const id = scenes[chapter].dataset.scene;
    if (id !== requested) select(id);
  }

  // Public fragments follow the titles. Nested anchors preserve older links.
  const sceneAnchors = {pier: "harbor", demo: "departure", hangar: "night-shift", iss: "iss"};
  function fromURL() {
    const marker = find(location.hash.slice(1))?.closest(".markers > i");
    if (!marker) return;
    const id = scenes.find(button => sceneAnchors[button.dataset.scene] === marker.id)?.dataset.scene;
    if (!id) return;
    if (location.hash !== "#" + marker.id) history.replaceState(null, "", "#" + marker.id);
    select(id);
  }
  function jump(id) {
    const anchor = sceneAnchors[id];
    if (location.hash !== "#" + anchor) history.pushState(null, "", "#" + anchor);
    find(anchor).scrollIntoView({block: "start", behavior: "instant"});
    select(id);
  }
  scenes.forEach(button => button.addEventListener("click", () => jump(button.dataset.scene)));
  strip.hidden = false;
  pair.classList.add("ready");
  show(reveal.value);
  measure();
  fromURL();
  window.addEventListener("hashchange", fromURL);
  window.addEventListener("resize", event => {
    // Mobile browser chrome can animate innerHeight during a scroll even
    // while the small viewport and hence the whole camera path stay fixed.
    if (event.isTrusted && route.moving && root.clientWidth === route.width &&
        Math.abs(stage.offsetHeight - route.height) < 1) return;
    measure();
  });
  window.addEventListener("pageshow", () => update());
  reduced.addEventListener("change", measure);
  window.addEventListener("scroll", () => {
    if (!frame) frame = requestAnimationFrame(update);
  }, {passive: true});

  // Grab the handle without snapping its center to the edge of a fingertip.
  let grabOffset = 0;
  function scrub(event) {
    const bounds = frames.getBoundingClientRect();
    show(100 * (bounds.right - event.clientX + grabOffset) / bounds.width);
  }
  frames.addEventListener("pointerdown", event => {
    if (!event.isPrimary || event.button !== 0) return;
    frames.setPointerCapture(event.pointerId);
    const bounds = frames.getBoundingClientRect();
    grabOffset = event.target.closest(".divider")
      ? event.clientX - (bounds.left + bounds.width * split / 100) : 0;
    if (event.pointerType !== "touch") scrub(event);
  });
  for (const type of ["pointermove", "pointerup"]) {
    frames.addEventListener(type, event => {
      if (frames.hasPointerCapture(event.pointerId)) scrub(event);
    });
  }
})();

// Two renders from one locked camera. Load the second only on request.
(() => {
  const study = document.querySelector(".study");
  const art = study.querySelector(".study-art");
  const caption = study.querySelector("figcaption");
  const buttons = [...caption.querySelectorAll("button")];
  const status = caption.querySelector('[role="status"]');
  const photo = art.querySelector(".study-light");
  const lens = art.querySelector(".study-lens");
  const descriptions = {
    mesh: status.textContent,
    light: "The shadow now falls to the left, and the brass highlight shifts to the right.",
    inspect: "Magnifier on. Drag, tap or use the arrow keys to inspect the scene.",
    plain: "The complete render, lit from the left."
  };
  let x = .63, y = .6;
  function focusAt(u, v) {
    x = Math.min(.86, Math.max(.14, u));
    y = Math.min(.83, Math.max(.17, v));
    lens.style.setProperty("--x", 100 * x + "%");
    lens.style.setProperty("--y", 100 * y + "%");
  }
  function select(view) {
    art.dataset.view = view;
    for (const button of buttons) button.setAttribute("aria-pressed", button.dataset.view === view);
    status.textContent = descriptions[view];
  }
  for (const button of buttons) {
    const view = button.dataset.view;
    function toggle() {
      if (view === art.dataset.view) return select("plain");
      if (view === "light" && !art.querySelector(".study-shade")) {
        const shade = new Image();
        shade.className = "study-shade";
        shade.alt = "";
        shade.onload = () => shade.classList.add("loaded");
        shade.sizes = photo.sizes;
        shade.srcset = "media/optimized/arch-shade-720.webp 720w, media/optimized/arch-shade-1440.webp 1440w";
        shade.src = "media/optimized/arch-shade-720.webp";
        shade.onerror = () => {
          shade.remove();
          if (art.dataset.view !== "light") return;
          select("plain");
          status.textContent = "The second lighting view could not load. Try Relight again.";
        };
        art.append(shade);
      }
      if (view === "inspect") {
        if (!lens.firstChild) {
          const detail = photo.cloneNode();
          detail.sizes = "1440px";
          lens.append(detail);
        }
        focusAt(x, y);
      }
      select(view);
    }
    // Chrome can omit the click immediately after a swipe. Handle touch
    // release once, leaving mouse and keyboard activation on native click.
    let handledTouch = false;
    button.addEventListener("pointerdown", () => { handledTouch = false; });
    button.addEventListener("pointerup", event => {
      if (!event.isPrimary || event.pointerType !== "touch") return;
      handledTouch = true;
      if (button.contains(document.elementFromPoint(event.clientX, event.clientY))) toggle();
    });
    button.addEventListener("click", event => {
      if (!handledTouch || event.detail === 0) toggle();
      handledTouch = false;
    });
  }
  // Let a finger hold the rim without snapping the lens under it.
  let grip = null;
  function inspect(event) {
    if (art.dataset.view !== "inspect" || !event.isPrimary) return;
    const rect = art.getBoundingClientRect();
    const u = (event.clientX - rect.left) / rect.width;
    const v = (event.clientY - rect.top) / rect.height;
    if (event.type === "pointerdown") {
      art.setPointerCapture(event.pointerId);
      const onLens = Math.hypot((u - x) * rect.width, (v - y) * rect.height) <= rect.width * .14;
      grip = {id: event.pointerId, dx: onLens ? u - x : 0, dy: onLens ? v - y : 0};
    }
    if (grip?.id === event.pointerId) focusAt(u - grip.dx, v - grip.dy);
    else if (!grip && event.pointerType === "mouse") focusAt(u, v);
  }
  art.addEventListener("pointerdown", inspect);
  art.addEventListener("pointermove", inspect);
  art.addEventListener("lostpointercapture", event => {
    if (grip?.id === event.pointerId) grip = null;
  });
  caption.querySelector('[data-view="inspect"]').addEventListener("keydown", event => {
    if (art.dataset.view !== "inspect") return;
    const step = {ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1]}[event.key];
    if (!step) return;
    event.preventDefault();
    focusAt(x + step[0] * .05, y + step[1] * .05);
  });
  caption.hidden = false;
})();
