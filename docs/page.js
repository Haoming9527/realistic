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

  const photos = [...document.querySelectorAll("[data-pair]")];
  const picks = [...document.querySelectorAll("[data-pick]")];
  const viewer = find("inspection");
  let active = 0;
  function choose(index) {
    active = index;
    const picture = photos[index].querySelector("img");
    find("large").src = picture.src;
    find("large").alt = picture.alt;
    find("original").href = photos[index].href;
    find("selection").textContent = (index + 1) + " / 2  ·  " + picks[index].textContent;
    picks.forEach((button, i) => button.setAttribute("aria-pressed", i === index));
  }
  photos.forEach((photo, index) => {
    photo.addEventListener("click", event => {
      if (!viewer.showModal || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      choose(index);
      viewer.showModal();
    });
    picks[index].addEventListener("click", () => choose(index));
  });
  find("dismiss").addEventListener("click", () => viewer.close());
  viewer.addEventListener("click", event => {
    if (event.target !== viewer) return;
    const box = viewer.getBoundingClientRect();
    if (event.clientX < box.left || event.clientX > box.right ||
        event.clientY < box.top || event.clientY > box.bottom) viewer.close();
  });
  viewer.addEventListener("keydown", event => {
    if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
      event.preventDefault();
      choose(1 - active);
    }
  });
})();
