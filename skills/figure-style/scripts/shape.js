// How the drawing sits on its page: how wide against how tall, and the largest place in it, and in each frame of words, where nothing stands.
() => {
  const root = document.querySelector(".fgs"), svg = root.querySelector("svg.draw");
  if (!svg || svg.hasAttribute("hidden")) return null;
  const CELL = 6, f = svg.getBoundingClientRect(), after = root.querySelector(".cap, .credits"), r = root.getBoundingClientRect();
  const cols = Math.ceil(f.width / CELL), rows = Math.ceil(f.height / CELL), used = Array.from({ length: rows }, () => new Uint8Array(cols));
  const cell = (v, most) => Math.min(most - 1, Math.max(0, Math.floor(v / CELL)));
  const use = (x0, y0, x1, y1) => { for (let j = cell(y0, rows); j <= cell(y1, rows); j++) used[j].fill(1, cell(x0, cols), cell(x1, cols) + 1); };
  const marks = [...svg.querySelectorAll("path,rect,circle,image,text,line,ellipse,polygon,polyline")].filter((n) => !n.closest("clipPath,defs") && !n.classList.contains("hit") && !n.classList.contains("reading")).map((n) => {
    const b = n.getBoundingClientRect();
    return { n, tag: n.tagName, s: getComputedStyle(n), key: n.closest("[data-key]")?.getAttribute("data-key"), box: [b.left - f.left, b.top - f.top, b.right - f.left, b.bottom - f.top] };
  });
  const words = marks.filter((m) => m.tag === "text"), frames = [];
  const holds = ([x0, y0, x1, y1]) => words.some(({ box: w }) => w[0] >= x0 && w[2] <= x1 && w[1] >= y0 && w[3] <= y1);
  for (const m of marks) {
    const [x0, y0, x1, y1] = m.box, matrix = m.n.getScreenCTM(), back = matrix.inverse(), on = (x, y, to) => new DOMPoint(x, y).matrixTransform(to);
    // The space between two axes says "nothing here" on its own.
    if (m.tag === "text" || m.tag === "image" || m.n.classList.contains("plot")) { use(...m.box); continue; }
    // What stands behind words is their frame, so only its edge is taken.
    const frame = m.tag === "rect" && x1 - x0 > 4 * CELL && y1 - y0 > 4 * CELL && holds(m.box);
    if (frame) frames.push(m);
    if (m.s.fill !== "none" && !frame) for (let y = (Math.floor(y0 / CELL) + 0.5) * CELL; y < y1; y += CELL) for (let x = (Math.floor(x0 / CELL) + 0.5) * CELL; x < x1; x += CELL) if (m.n.isPointInFill(on(x + f.left, y + f.top, back))) use(x, y, x, y);
    if (m.s.stroke !== "none") for (let d = 0, len = m.n.getTotalLength(), k = Math.hypot(matrix.a, matrix.b) || 1; d <= len; d += CELL / 2 / k) { const p = on(...((q) => [q.x, q.y])(m.n.getPointAtLength(d)), matrix); use(p.x - f.left, p.y - f.top, p.x - f.left, p.y - f.top); }
  }
  // The largest rectangle of unused cells inside a box, as [x0, y0, x1, y1].
  const blank = ([x0, y0, x1, y1]) => {
    const from = cell(x0, cols), to = cell(x1, cols) + 1, high = new Array(cols).fill(0);
    let best = [0, 0, 0, 0], area = 0;
    for (let j = cell(y0, rows); j <= cell(y1, rows); j++) {
      const open = [];
      for (let c = from; c <= to; c++) {
        const h = c < to ? (high[c] = used[j][c] ? 0 : high[c] + 1) : 0;
        let start = c;
        while (open.length && open.at(-1)[1] >= h) { const [at, tall] = open.pop(); if (tall * (c - at) > area) { area = tall * (c - at); best = [at, j + 1 - tall, c, j + 1]; } start = at; }
        open.push([start, h]);
      }
    }
    return best.map((v) => v * CELL);
  };
  return { drawing: [f.width, f.height], whole: [r.width, (after ? after.getBoundingClientRect().top : r.bottom) - r.top], blank: blank([0, 0, f.width - 1, f.height - 1]), frames: frames.map((m) => ({ key: m.key, box: m.box, blank: blank(m.box) })) };
}
