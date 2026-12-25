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
    const description = value === 0 ? "Without the skill" :
      value === 100 ? "With Realistic" : value + "% with Realistic";
    reveal.setAttribute("aria-valuetext", description);
  }

  reveal.addEventListener("input", () => show(reveal.value));
  ends.forEach(button => button.addEventListener("click", () => show(button.dataset.position)));

  const engines = [...document.querySelectorAll("[data-engine]")];
  const prompt = find("shared");
  const blenderPrompt = prompt.textContent;
  const images = [...frames.querySelectorAll("img")];
  const originals = images.map(img => ({src: img.getAttribute("src"), alt: img.alt}));
  const views = [
    {src: "threejs/without/start.png", alt: "Without the skill. Two suitcases under a clock beside a green locomotive."},
    {src: "threejs/with/start.png", alt: "With Realistic. Sunrise between a black locomotive and a carriage reflected on wet paving."}
  ];
  const settings = document.querySelector(".protocol a");
  const blenderSettings = settings.href;
  const downloads = [...document.querySelectorAll(".downloads a")];
  function selectEngine(three) {
    engines.forEach(button => button.setAttribute("aria-pressed", (button.dataset.engine === "threejs") === three));
    pair.classList.toggle("wide", three);
    images.forEach((img, i) => {
      const view = (three ? views : originals)[i];
      img.src = view.src;
      img.alt = view.alt;
      downloads[i].href = view.src;
    });
    downloads[2].hidden = three;
    find("logs").hidden = three;
    document.querySelector(".walk").hidden = !three;
    prompt.textContent = three ? prompt.dataset.three : blenderPrompt;
    settings.href = three ? blenderSettings.replace("/blender/", "/threejs/") : blenderSettings;
    show(50);
  }
  engines.forEach(button => button.addEventListener("click", () => {
    const three = button.dataset.engine === "threejs";
    history.replaceState(null, "", three ? "#threejs" : "#demo");
    selectEngine(three);
  }));
  window.addEventListener("hashchange", () => {
    if (["#threejs", "#demo"].includes(location.hash)) selectEngine(location.hash === "#threejs");
  });
  if (location.hash === "#threejs") selectEngine(true);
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
