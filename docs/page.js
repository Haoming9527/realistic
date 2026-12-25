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

  const play = find("play");
  const frame = find("frame");
  let pending = 0;
  function stop() {
    cancelAnimationFrame(pending);
    pending = 0;
    play.classList.remove("playing");
    play.setAttribute("aria-label", "Play camera move");
  }
  function go(value) {
    frame.value = value;
    frame.dispatchEvent(new Event("input"));
  }
  frame.addEventListener("input", event => {
    if (event.isTrusted) stop();
    frame.setAttribute("aria-valuetext", "Frame " + frame.value + " of 73");
    const pct = (Number(frame.value) - 1) / 72 * 100;
    frame.style.setProperty("--progress", pct + "%");
  });
  frame.addEventListener("pointerdown", stop);
  play.addEventListener("click", () => {
    if (pending) return stop();
    const first = frame.valueAsNumber === 73 || frame.valueAsNumber === 37 ? 1 : frame.valueAsNumber;
    const start = performance.now();
    play.classList.add("playing");
    play.setAttribute("aria-label", "Pause camera move");
    function advance(time) {
      const value = Math.min(73, first + Math.floor(Math.max(0, time - start) * .024));
      if (value !== frame.valueAsNumber) go(value);
      if (value === 73) stop();
      else pending = requestAnimationFrame(advance);
    }
    pending = requestAnimationFrame(advance);
  });
  document.addEventListener("visibilitychange", () => { if (document.hidden) stop(); });
})();
