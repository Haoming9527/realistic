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
  const viewer = find("inspection");
  const expand = find("expand");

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

  show(reveal.value);
  pair.classList.add("ready");

  const home = find("pair-home");
  expand.hidden = !viewer.showModal;
  expand.addEventListener("click", () => {
    // Keep one slider and its current position in both views.
    home.style.height = pair.offsetHeight + "px";
    viewer.append(pair);
    viewer.showModal();
    reveal.focus({preventScroll: true});
  });
  find("dismiss").addEventListener("click", () => viewer.close());
  viewer.addEventListener("click", event => {
    if (event.target !== viewer) return;
    const box = viewer.getBoundingClientRect();
    if (event.clientX < box.left || event.clientX > box.right ||
        event.clientY < box.top || event.clientY > box.bottom) viewer.close();
  });
  viewer.addEventListener("close", () => {
    home.append(pair);
    home.style.removeProperty("height");
    expand.focus({preventScroll: true});
  });
})();
