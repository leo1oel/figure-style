// Reads every element of the drawing as the browser shows it, after transforms and the cascade.
() => {
  const svg = document.querySelector(".fgs svg.draw"), out = { records: [], palette: {}, text: "", points: [], bare: [], images: 0, icons: 0, broken: [], contrast: [], words: [],
    overflow: document.documentElement.scrollWidth > window.innerWidth };
  const one = document.createElement("canvas").getContext("2d", { willReadFrequently: true }), known = (window.fgsColours ||= new Map());
  one.canvas.width = one.canvas.height = 1;
  // Any CSS colour as [r, g, b, alpha], as a screen shows it.
  const rgba = (value) => {
    if (!known.has(value)) { one.clearRect(0, 0, 1, 1); one.fillStyle = "#000"; one.fillStyle = value; one.fillRect(0, 0, 1, 1); const [r, g, b, a] = one.getImageData(0, 0, 1, 1).data; known.set(value, [r, g, b, a / 255]); }
    return known.get(value);
  };
  const name = ([r, g, b]) => `rgb(${r}, ${g}, ${b})`;
  const root = document.querySelector(".fgs"), probe = root.appendChild(document.createElement("i")), palette = window.paletteOf ? paletteOf() : {};
  for (const tone in palette) { probe.style.color = palette[tone]; out.palette[tone] = name(rgba(getComputedStyle(probe).color)); }
  probe.remove();
  out.text = root.innerText;
  for (const n of root.querySelectorAll(".live, .cap, .says")) if (n.textContent) out.words.push({ where: n.className, text: n.textContent, lines: Math.round(n.getBoundingClientRect().height / parseFloat(getComputedStyle(n).lineHeight)) });
  if (!svg || svg.hasAttribute("hidden")) return out;

  const frame = svg.getBoundingClientRect(), hits = new Map();
  const colours = (value, alpha) => {
    if (value === "none" || +alpha === 0) return [];
    const link = /^url\("?#([^"]+)"?\)/.exec(value);
    if (link) { const g = document.getElementById(link[1]); return g ? [...g.querySelectorAll("stop")].map((s) => name(rgba(getComputedStyle(s).stopColor))) : [value]; }
    const c = rgba(value);
    return c[3] === 0 ? [] : [name(c)];
  };
  const faded = (n) => { let o = 1; for (; n && n !== svg; n = n.parentElement) o *= +getComputedStyle(n).opacity; return o; };
  const seen = [];
  for (const n of svg.querySelectorAll("*:not(.plot):not(.reading, .reading *)")) {
    for (const a of n.attributes) if (/\bNaN\b|\bundefined\b|Infinity/.test(a.value)) out.broken.push(`${n.closest("[data-key]")?.getAttribute("data-key") ?? n.tagName}: ${a.name} holds ${a.value.slice(0, 40)}`);
    const s = getComputedStyle(n), m = n.getScreenCTM?.(), sx = m ? Math.hypot(m.a, m.b) : 1, sy = m ? Math.hypot(m.c, m.d) : 1, b = n.getBoundingClientRect(), hitId = n.getAttribute("data-hit");
    if (hitId && !hits.has(hitId)) hits.set(hitId, { hit: hitId, key: n.closest("[data-key]")?.getAttribute("data-key") ?? null, x: b.x + b.width / 2 - frame.x, y: b.y + b.height / 2 - frame.y });
    const hidden = s.visibility === "hidden", fill = hidden ? [] : colours(s.fill, s.fillOpacity), stroke = hidden ? [] : colours(s.stroke, s.strokeOpacity), tag = n.tagName.toLowerCase();
    const r = {
      tag, key: n.closest("[data-key]")?.getAttribute("data-key") ?? null, owner: n.hasAttribute("data-key"), hit: n.classList.contains("hit"), hushed: n.hasAttribute("data-hushed"), hitId, clip: !!n.closest("clipPath"),
      dashed: s.strokeDasharray !== "none", names: n.getAttribute("data-names"), series: n.fgs?.series ?? null,
      text: tag === "text" || tag === "tspan" ? n.textContent : "", fill: fill[0] ?? null, fills: fill, stroke: stroke[0] ?? null,
      strokeWidth: parseFloat(s.strokeWidth) * (s.vectorEffect === "non-scaling-stroke" ? 1 : sx), fontSize: parseFloat(s.fontSize) * sx, stretched: Math.abs(sx - sy) > 0.01 * sx,
      corner: tag === "rect" ? parseFloat(s.rx) || 0 : 0, font: s.fontFamily.split(",")[0].replace(/["']/g, "").trim(), box: [b.left - frame.left, b.top - frame.top, b.right - frame.left, b.bottom - frame.top], canvas: [frame.width, frame.height],
    };
    out.records.push(r);
    if (!r.hit && !r.clip && !["g", "defs", "stop", "lineargradient", "radialgradient", "tspan", "clippath"].includes(tag)) seen.push({ n, r, s, m });
  }
  const all = [...hits.values()], step = Math.max(1, Math.floor(all.length / 8));
  out.points = all.filter((_, i) => i % step === 0);
  // A figure may answer the pointer by where it is alone, so two bare places on its first picture are tried as well.
  const [p] = window.fig?.pictures?.() ?? [];
  if (p) out.bare = [0.3, 0.7].map((f) => ({ hit: null, key: null, x: p.box[0] + (p.box[2] - p.box[0]) * f, y: (p.box[1] + p.box[3]) / 2 }));
  out.images = svg.querySelectorAll("image").length;
  // The sizes print sets side by side, told apart by what follows the @, hold the same icons.
  out.icons = new Set([...svg.querySelectorAll("g.icon")].map((n) => n.dataset.key.split("@")[0])).size;

  // What lies under each piece of text, for its contrast. What presses on it is clash.js's.
  const inFill = (e, x, y) => {
    const b = e.n.getBoundingClientRect();
    if (x < b.left || x > b.right || y < b.top || y > b.bottom) return false;
    if (e.r.tag === "image" || e.r.tag === "rect") return true;
    return !!e.n.isPointInFill?.(new DOMPoint(x, y).matrixTransform(e.m.inverse()));
  };
  const lum = (c) => c.slice(0, 3).map((v) => { v /= 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }).reduce((s, v, i) => s + v * [0.2126, 0.7152, 0.0722][i], 0);
  const over = (top, a, under) => top.slice(0, 3).map((v, i) => v * a + under[i] * (1 - a));
  const page = rgba(getComputedStyle(root).getPropertyValue("--paper"));
  seen.forEach((t, i) => {
    if (t.r.tag !== "text" || !t.r.text.trim()) return;
    const b = t.n.getBoundingClientRect(), x = (b.left + b.right) / 2, y = (b.top + b.bottom) / 2, who = t.r.key ?? t.r.text;
    // A patch may reach only the first or the last letter.
    const ends = [b.left + 1.5, b.right - 1.5];
    let ground = page.slice(0, 3), photo = false;
    seen.forEach((e, j) => {
      if (j >= i || e.r.tag === "text" || !e.r.fill && e.r.tag !== "image" || !inFill(e, x, y) && !ends.some((v) => inFill(e, v, y))) return;
      const a = faded(e.n) * +e.s.fillOpacity;
      if (e.r.tag === "image") { photo = true; return; }
      if (!inFill(e, x, y)) return;
      ground = over(e.r.fills.length > 1 ? e.r.fills.map(rgba).reduce((s, c) => s.map((v, q) => v + c[q] / e.r.fills.length), [0, 0, 0]) : rgba(e.r.fill), a, ground);
      if (a > 0.9) photo = false;
    });
    // Words that are hidden have no fill, and would be read as black ones.
    if (!photo && t.r.fill) {
      const c = over(rgba(t.r.fill), faded(t.n), ground), [p, q] = [lum(c), lum(ground)].sort((u, v) => v - u), ratio = (p + 0.05) / (q + 0.05);
      out.contrast.push([who, +ratio.toFixed(2), t.r.fontSize]);
    }
  });
  return out;
}
