// The measured Blender camera travels 1.44 metres over 73 poses.
// The fills are illustrative. Only the geometry determines the visible count.
(() => {
  const frame = document.getElementById("frame");
  const focal = 640 * 40 / 36;
  const projectX = (x, y, cameraX) => 320 + focal * (x - cameraX) / (4 + y);
  const projectY = (y, z) => 180 - focal * (z - 1.70) / (4 + y);
  const wallX = x => projectX(x, 0, 0);
  const wallY = z => projectY(0, z);
  const left = -0.65 - 0.045;
  const right = -0.65 + 0.045;

  // Project the bracket along the Sun direction onto the plaster at Y = 0.
  function cast(x, y, z) {
    return [wallX(x - 1.05 * y), wallY(z + 0.8 * y)];
  }
  const shadow = [
    cast(left, 0, 2.28), cast(right, 0, 2.28),
    cast(right, -0.72, 2.28), cast(right, -0.72, 1.77),
    cast(left, -0.72, 1.77), cast(left, -0.64, 1.77),
    cast(left, -0.64, 2.20), cast(left, 0, 2.20)
  ];

  // Three tracks on the arm and hanging leg, as sampled in the Blender check.
  const marks = [];
  for (let i = 1; i <= 8; i++) {
    for (const dx of [-0.01, 0, 0.01]) marks.push(cast(-0.65 + dx, -0.08 * i, 2.24));
  }
  for (let i = 1; i <= 9; i++) {
    for (const dx of [-0.01, 0, 0.01]) marks.push(cast(-0.65 + dx, -0.68, 2.24 - 0.05 * i));
  }

  function bracket(cameraX) {
    const vertex = (x, y, z) => [projectX(x, y, cameraX), projectY(y, z)];
    const section = [
      [-0.72, 1.77], [-0.64, 1.77], [-0.64, 2.20],
      [0, 2.20], [0, 2.28], [-0.72, 2.28]
    ];
    const a = section.map(([y, z]) => vertex(left, y, z));
    const b = section.map(([y, z]) => vertex(right, y, z));
    const side = cameraX < left ? a : b;
    return `
      <path fill="#102532" d="M${a[2]} L${a[3]} ${b[3]} ${b[2]} Z M${a[0]} L${a[1]} ${b[1]} ${b[0]} Z"/>
      ${cameraX > right || cameraX < left
        ? `<polygon points="${side.join(" ")}" fill="${cameraX < left ? "#52777a" : "#183644"}"/>` : ""}
      <polygon points="${[a[0], a[5], b[5], b[0]].join(" ")}" fill="#2b535e"/>
      <path d="M${a[0]} L${a[5]} ${b[5]}" fill="none" stroke="#75938a" stroke-width="1.25"/> `;
  }

  function diagram(name, postX) {
    const svg = document.getElementById(`${name}-plot`);
    const count = document.getElementById(`${name}-num`);
    const id = `shadow-${name}`;
    const grid = focal / 8; // Half-metre divisions on the wall.
    svg.innerHTML = `
      <defs>
        <linearGradient id="${id}-wall" gradientUnits="userSpaceOnUse" x1="50" y1="300" x2="380" y2="-130">
          <stop stop-color="#adc0bc"/>
          <stop offset=".26" stop-color="#dedbc7"/>
          <stop offset=".31" stop-color="#f8d597"/>
          <stop offset=".47" stop-color="#ffeac0"/>
          <stop offset=".67" stop-color="#fcf1d8"/>
          <stop offset=".72" stop-color="#e8e6d6"/>
          <stop offset="1" stop-color="#c3cfca"/>
        </linearGradient>
        <pattern id="${id}-grid" width="${grid}" height="${grid}" x="320" y="${wallY(1.5)}" patternUnits="userSpaceOnUse">
          <path d="M0 ${grid} V0 H${grid}" fill="none" stroke="#264451" stroke-width="1.4" opacity=".15"/>
          <path d="M0 5 V0 H5 M${grid - 5} 0 H${grid} V5 M0 ${grid - 5} V${grid} H5"
                fill="none" stroke="#264451" stroke-width="1.6" opacity=".4"/>
        </pattern>
        <linearGradient id="${id}-post" x2="0" y2="1">
          <stop stop-color="#295361"/>
          <stop offset=".65" stop-color="#1d414e"/>
          <stop offset="1" stop-color="#183745"/>
        </linearGradient>
      </defs>
      <g class="plaster">
        <rect x="-130" width="900" height="360" fill="url(#${id}-wall)"/>
        <rect x="-130" width="900" height="360" fill="url(#${id}-grid)"/>
        <polygon points="${shadow.join(" ")}" fill="#314453" fill-opacity=".86"
                 stroke="#283743" stroke-width="1.5" stroke-opacity=".2" stroke-linejoin="round"/>
        <g fill="#ff923f" stroke="#ffd289" stroke-width=".45">
          ${marks.map(([x, y]) => `<circle cx="${x}" cy="${y}" r="1.48"/>`).join("")}
        </g>
      </g>
      <g class="bracket"></g>
      <g class="post">
        <rect class="edge" height="360"/>
        <rect class="front" height="360" fill="url(#${id}-post)"/>
        <path class="rim" stroke="#8ba8a2" stroke-width="1.5"/>
      </g>`;

    const wall = svg.querySelector(".plaster");
    const arm = svg.querySelector(".bracket");
    const edge = svg.querySelector(".edge");
    const front = svg.querySelector(".front");
    const rim = svg.querySelector(".rim");
    const dots = svg.querySelectorAll("circle");

    return cameraX => {
      const shift = wallX(-cameraX) - 320;
      wall.setAttribute("transform", `translate(${shift} 0)`);
      arm.innerHTML = bracket(cameraX);

      // The post spans the full frame vertically. Both its front and back
      // corners matter at oblique angles, especially at the first crossing.
      const x1 = projectX(postX - 0.10, -2.55, cameraX);
      const x2 = projectX(postX + 0.10, -2.55, cameraX);
      const min = Math.min(x1, projectX(postX - 0.10, -2.45, cameraX));
      const max = Math.max(x2, projectX(postX + 0.10, -2.45, cameraX));
      edge.setAttribute("x", min);
      edge.setAttribute("width", max - min);
      edge.setAttribute("fill", cameraX < postX ? "#507678" : "#102735");
      front.setAttribute("x", x1);
      front.setAttribute("width", x2 - x1);
      rim.setAttribute("d", `M${x1 + 0.75} 0 V360`);

      let visible = 0;
      marks.forEach(([x], i) => {
        const clear = x + shift < min || x + shift > max;
        dots[i].setAttribute("visibility", clear ? "visible" : "hidden");
        if (clear) visible++;
      });
      count.textContent = visible;
    };
  }

  const before = diagram("before", 0.024);
  const after = diagram("after", 0.795);
  function update() {
    const cameraX = (Number(frame.value) - 37) * 0.02;
    document.getElementById("frame-num").textContent = frame.value;
    before(cameraX);
    after(cameraX);
  }
  frame.addEventListener("input", update);
  update();
})();
