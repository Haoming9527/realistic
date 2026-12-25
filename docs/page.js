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
      announce(source.id === "command" ? "Install command copied" : "Prompt copied");
      setTimeout(() => icon.setAttribute("href", "#copy"), 2000);
    });
  }

  const pair = find("pair");
  const reveal = find("reveal");
  const ends = [...pair.querySelectorAll("[data-position]")];
  const frames = find("frames");

  function show(amount) {
    // A right-to-left range reveals the right-hand image as the divider moves left.
    reveal.value = amount;
    const value = reveal.valueAsNumber;
    pair.style.setProperty("--split", (100 - value) + "%");
    pair.classList.toggle("single", value === 0 || value === 100);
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
  const settings = document.querySelector(".protocol a");
  const downloads = [...document.querySelectorAll(".downloads a")];
  const gallery = {
    demo: {
      prompt: prompt.textContent,
      files: images.map(image => image.getAttribute("src")),
      alt: images.map(image => image.alt),
      record: "blender/2026-12-25-station",
      note: find("method-note").textContent,
    },
    hangar: {
      prompt: "Use Three.js to create a realistic 3D scene of a vintage silver propeller plane in an open hangar after rain, with morning sunlight catching its rivets and its red nose reflected in a puddle.",
      files: ["media/gallery/hangar/without.webp", "media/gallery/hangar/with.webp"],
      alt: ["Without the skill. A red-striped silver plane beside drums and an open hangar door, reflected in a broken puddle.", "With Realistic. A silver plane with a red cowling and framed canopy reflected beneath hangar windows."],
      record: "threejs/2026-12-25-hangar",
      note: "Neither session could preview its build in Chromium. We captured both opening views afterward in Chrome at 1280 × 720.",
    },
    studio: {
      prompt: "Use Three.js to create a realistic sunlit pottery studio with a teal glazed jug, terracotta vessels and brushes on a worn workbench beside a divided window.",
      files: ["media/gallery/studio/without.webp", "media/gallery/studio/with.webp"],
      alt: ["Without the skill. A teal jug and brushes in front of a divided window and a shelf of pottery.", "With Realistic. Side light catches the jug, terracotta pots and brushes, casting long shadows on the bench."],
      record: "threejs/2026-12-25-studio",
      note: "This pair uses an earlier skill revision. Neither session could launch Chromium. We captured the opening views afterward in Chrome at 1280 × 720.",
    },
    pier: {
      prompt: "Use Three.js to model a realistic working harbor on an overcast morning with an iron mooring bollard, coiled rope and a fishing boat beyond the wet quay, using only 3D geometry and procedural materials.",
      files: ["media/gallery/pier/without.webp", "media/gallery/pier/with.webp"],
      alt: ["Without the skill. A rope loops around an iron bollard, with a blue fishing boat and cranes in mist.", "With Realistic. A rusted bollard and coiled rope in front of a red fishing boat and a row of warehouses."],
      record: "threejs/2026-12-25-pier",
      note: "This pair uses an earlier skill revision. Neither session could launch Chromium. We captured the opening views afterward in Chrome at 1280 × 720.",
    },
  };
  let generation = 0;
  async function select(id, navigate = false) {
    if (!Object.hasOwn(gallery, id)) return;
    const item = gallery[id];
    const tab = scenes.find(button => button.dataset.scene === id);
    const ticket = ++generation;
    const requestedFrom = location.href;
    pair.setAttribute("aria-busy", "true");
    // Decode both files before changing any label, link or visible image.
    let loaded;
    try {
      loaded = await Promise.all(item.files.map(async src => {
        const image = new Image();
        image.src = src;
        await image.decode();
        return image;
      }));
    } catch {
      if (ticket !== generation) return;
      pair.removeAttribute("aria-busy");
      announce("Couldn’t load this pair. Try again.");
      return;
    }
    if (ticket !== generation || location.href !== requestedFrom) return;
    scenes.forEach(button => button.setAttribute("aria-pressed", button === tab));
    const box = tab.getBoundingClientRect(), rail = strip.getBoundingClientRect();
    if (box.left < rail.left || box.right > rail.right) {
      strip.scrollLeft += box.left + box.width / 2 - rail.left - rail.width / 2;
    }
    // Preserve the whole image when the two sessions choose different aspect ratios.
    const ratios = loaded.map(image => image.naturalWidth / image.naturalHeight);
    frames.style.aspectRatio = Math.sqrt(ratios[0] * ratios[1]);
    loaded.forEach((image, i) => {
      images[i].src = image.src;
      images[i].alt = item.alt[i];
      downloads[i].href = image.src;
      const format = item.files[i].split(".").pop().toUpperCase();
      downloads[i].firstChild.textContent = ends[i].textContent + " · " + format + " ";
    });
    downloads[2].hidden = id !== "demo";
    find("logs").hidden = id !== "demo";
    document.querySelector(".models").hidden = id !== "hangar";
    prompt.textContent = item.prompt;
    find("method-note").textContent = item.note;
    settings.href = "https://github.com/Haoming9527/realistic/tree/main/benchmarks/" + item.record;
    show(50);
    pair.removeAttribute("aria-busy");
    find("status").textContent = tab.innerText;
    if (navigate && location.hash !== "#" + id) history.pushState(null, "", "#" + id);
  }

  strip.hidden = false;
  scenes.forEach(button => button.addEventListener("click", () => select(button.dataset.scene, true)));
  function fromURL() {
    generation++;
    pair.removeAttribute("aria-busy");
    select(location.hash === "#threejs" ? "hangar" : location.hash.slice(1));
  }
  window.addEventListener("hashchange", fromURL);
  fromURL();
  show(reveal.value);
  pair.classList.add("ready");

  // Track the entire image, even when a drag continues past its edges.
  function scrub(event) {
    const bounds = frames.getBoundingClientRect();
    show(100 * (bounds.right - event.clientX) / bounds.width);
  }
  frames.addEventListener("pointerdown", event => {
    if (!event.isPrimary || event.button !== 0) return;
    frames.setPointerCapture(event.pointerId);
    if (event.pointerType === "mouse") scrub(event);
  });
  for (const type of ["pointermove", "pointerup"]) {
    frames.addEventListener(type, event => {
      if (frames.hasPointerCapture(event.pointerId)) scrub(event);
    });
  }
})();
