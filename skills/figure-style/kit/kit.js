// The drawing surface a figure.js receives as `k`. Every mark takes a data-key, "family" or "family:id":
// the family is explained in figure.json, and annotations find the data by the whole key.
const NS = "http://www.w3.org/2000/svg";
const PLAIN = ["ink", "key", "muted", "faint", "paper", "shade", "on-accent", "s1", "s2", "s3", "s4", "s5"];
const HUES = ["accent", "c1", "c2", "c3", "c4", "c5"];
// How far a lit face goes to the page colour, and a turned-away one to the shade.
const SHADES = [-24, -12, 0, 6, 12, 18, 24, 30];
const shaded = (css, n) => (n === 0 ? css : n < 0 ? `color-mix(in oklab,${css} ${100 + n}%,var(--lit,var(--paper)))` : `color-mix(in oklab,${css} ${100 - n}%,var(--shade))`);

// A category is written once; a thin line or dot ("-line") and words ("-text") get the strength that can be seen on white.
function paint(v, strength = "") {
  const [, name, pale] = /^([a-z]+\d?)(-pale)?$/.exec(v) || [];
  if (PLAIN.includes(v)) return `var(--${v})`;
  if (!HUES.includes(name)) return v;
  return `var(--${name}${pale || strength})`;
}
// Every colour the kit can put on a page, for check to compare with.
function paletteOf() {
  const out = {};
  for (const t of PLAIN) out[t] = `var(--${t})`;
  for (const h of HUES) for (const s of ["", "-line", "-text", "-pale"]) out[h + s] = `var(--${h}${s})`;
  for (const [t, css] of Object.entries(out)) for (const n of SHADES) if (n) out[`${t} ${n}`] = shaded(css, n);
  return out;
}

const GREEK = Object.fromEntries("alpha α beta β gamma γ delta δ epsilon ε zeta ζ eta η theta θ iota ι kappa κ lambda λ mu μ nu ν xi ξ pi π rho ρ sigma σ tau τ phi φ chi χ psi ψ omega ω Gamma Γ Delta Δ Theta Θ Lambda Λ Pi Π Sigma Σ Phi Φ Psi Ψ Omega Ω".split(" ").reduce((a, v, i, l) => (i % 2 ? a : [...a, [v, l[i + 1]]]), []));
const SIGNS = { times: "×", cdot: "·", pm: "±", le: "≤", leq: "≤", ge: "≥", geq: "≥", neq: "≠", ne: "≠", approx: "≈", to: "→", rightarrow: "→", leftarrow: "←", infty: "∞", sum: "∑", in: "∈", ell: "ℓ", partial: "∂", nabla: "∇", sim: "∼", propto: "∝", ldots: "…", dots: "…", "%": "%", ",": "\u2009", ";": "\u2005", " ": "\u00a0", "{": "{", "}": "}" };
const NAMED = ["log", "ln", "exp", "max", "min", "argmax", "argmin", "softmax", "sin", "cos"];
// Signs that stand between two things, and so take a little room; at the start of a formula, a minus is only a sign.
const BETWEEN = "=<>≤≥≠≈∼∝→←∈+−×·±";
// The small part of TeX math a label or a cell needs, as runs {t, it, up}: letters slant, digits do not, up is 1 or -1 for a script.
function mathRuns(tex) {
  const out = [], put = (t, it, up) => { const last = out.at(-1); if (last && last.it === it && last.up === up) last.t += t; else out.push({ t, it, up }); };
  const group = (s) => {
    if (s[0] !== "{") { const m = /^\\([a-zA-Z]+|.)|^./u.exec(s); if (!m) throw new Error(`math $${tex}$ ends after ^ or _`); return [m[0], s.slice(m[0].length)]; }
    let depth = 0;
    for (let i = 0; i < s.length; i++) { if (s[i] === "{") depth++; if (s[i] === "}" && !--depth) return [s.slice(1, i), s.slice(i + 1)]; }
    throw new Error(`math $${tex}$ has an open {`);
  };
  const walk = (s, up, upright) => {
    // What came last: nothing, a thing, a sign between things, or a name such as log that wants a gap before its argument.
    let last = "";
    const sign = (c) => { const joins = BETWEEN.includes(c) && !up && !upright && last && last !== "between"; put(joins ? `\u2009${c}\u2009` : c, false, up); last = BETWEEN.includes(c) ? "between" : "thing"; };
    const thing = (c, it) => { if (last === "name" && c !== "(") put("\u2009", false, up); put(c, it, up); last = "thing"; };
    while (s) {
      let m;
      if ((m = /^\\(mathrm|text|operatorname|mathbf)(?=\{)/.exec(s))) { const [a, rest] = group(s.slice(m[0].length)); if (last === "name") put("\u2009", false, up); walk(a, up, true); last = "thing"; s = rest; }
      else if ((m = /^\\([a-zA-Z]+|.)/.exec(s))) {
        const w = m[1];
        if (GREEK[w]) thing(GREEK[w], !upright);
        else if (NAMED.includes(w)) { if (last === "thing") put("\u2009", false, up); put(w, false, up); last = "name"; }
        else if (SIGNS[w]) sign(SIGNS[w]);
        else throw new Error(`math $${tex}$: \\${w} is not supported here; use plain words or a simpler form`);
        s = s.slice(m[0].length);
      } else if (s[0] === "^" || s[0] === "_") { const [a, rest] = group(s.slice(1)); walk(a, s[0] === "^" ? 1 : -1, upright); s = rest; }
      else if (s[0] === "{") { const [a, rest] = group(s); walk(a, up, upright); last = "thing"; s = rest; }
      else {
        const c = String.fromCodePoint(s.codePointAt(0));
        if (c === " ") { if (upright) put(" ", false, up); } else if (!upright && (c === "-" || BETWEEN.includes(c))) sign(c === "-" ? "−" : c); else thing(c, !upright && /\p{L}/u.test(c));
        s = s.slice(c.length);
      }
    }
  };
  walk(tex, 0, false);
  return out;
}
const MATH = /\$(?=\S)([^$]*?\S)\$(?!\d)/gu;
// "a **b** `c` $d$" as runs. A price such as $5 stays a price: math neither opens before nor closes after a space, and no digit follows it.
function runsOf(str) {
  const out = [], re = new RegExp(`\\*\\*(.+?)\\*\\*|\`([^\`]+)\`|${MATH.source}`, "gu"), text = String(str);
  let at = 0;
  for (const m of text.matchAll(re)) {
    if (m.index > at) out.push({ t: text.slice(at, m.index) });
    if (m[1] != null) out.push(...runsOf(m[1]).map((r) => ({ ...r, b: true })));
    else if (m[2] != null) out.push({ t: m[2], code: true });
    else out.push({ tex: m[3], math: mathRuns(m[3]) });
    at = m.index + m[0].length;
  }
  if (at < text.length) out.push({ t: text.slice(at) });
  return out;
}
const plainOf = (str) => runsOf(str).map((r) => (r.math ? r.math.map((m) => m.t).join("") : r.t)).join("");
const escaped = (s) => s.replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" })[c]);
const mathHtml = (runs) => runs.map((m) => { const t = m.it ? `<span class="var">${escaped(m.t)}</span>` : escaped(m.t); return m.up ? (m.up > 0 ? `<sup>${t}</sup>` : `<sub>${t}</sub>`) : t; }).join("");
const htmlOf = (str) => runsOf(str).map((r) => { const t = r.math ? mathHtml(r.math) : r.code ? `<code>${escaped(r.t)}</code>` : escaped(r.t); return r.b ? `<b>${t}</b>` : t; }).join("");

// A text element's words, with "$x_i$" set as math.
function setWords(n, str, paper) {
  const runs = /[$`*]/.test(str) ? runsOf(str) : null;
  if (!runs?.some((r) => r.math || r.b || r.code)) { n.textContent = str; return; }
  n.textContent = "";
  let shift = 0;
  const span = (t, cls, up) => {
    const s = document.createElementNS(NS, "tspan"), to = up ? (up > 0 ? -5 : 3) * (paper ? 0.8 : 1) : 0;
    if (cls) s.setAttribute("class", cls);
    if (to !== shift) s.setAttribute("dy", to - shift);
    shift = to;
    s.textContent = t;
    n.appendChild(s);
  };
  for (const r of runs) {
    if (r.math) for (const m of r.math) span(m.t, m.up ? "script" + (m.it ? " slant" : "") : m.it ? "var" : null, m.up);
    else span(r.t, r.b ? "bold" : null, 0);
  }
}

// Gradient ids are shared by a whole page, which may hold several figures. A redraw must give the same ids again,
// or a figure that stands still reads as one that moved, so they are numbered within the drawing they are in.
const gradientSpaces = new WeakMap();
let drawings = 0;
const gradientSpace = (svg) => gradientSpaces.get(svg) || gradientSpaces.set(svg, `fgs${++drawings}`).get(svg);
const gradient = (g, tag, id, at) => {
  const n = document.createElementNS(NS, tag);
  n.setAttribute("id", id);
  n.setAttribute("gradientUnits", "userSpaceOnUse");
  for (const a in at) n.setAttribute(a, fixed(at[a]));
  g.appendChild(n);
  return n;
};
const stopAt = (grad, offset, colour, opacity) => {
  const n = document.createElementNS(NS, "stop");
  n.setAttribute("offset", fixed(offset));
  n.setAttribute("style", `stop-color:${colour}${opacity == null ? "" : `;stop-opacity:${opacity}`}`);
  grad.appendChild(n);
};

// A dash cut short at an arrow's head or at a corner reads as a slip, so the gaps give way until a line begins and ends with a whole dash.
function wholeDashes(n, d, paper) {
  if ((d.match(/m/gi) || []).length > 1) return;
  const on = paper ? 2.4 : 3, long = n.getTotalLength(), steps = Math.round((long - on) / (2 * on));
  if (steps > 0) n.style.strokeDasharray = `${on} ${((long - on) / steps - on).toFixed(3)}`;
}

function makeKit(svg, env) {
  const k = { W: env.width, paper: env.paper, value: env.value, values: env.values, tab: env.tab, pointer: env.pointer, data: env.data,
    time: env.time, now: env.now ?? env.value, turn: env.turn, suffix: env.suffix, follows: [], said: null, may: [], pictures: [], charts: [], curves: [], whiskers: [], arrows: [], faults: [], marked: [],
    // For the reading (read.js): charts, names a value can stand beside, and paths figure.js drew by hand; `inside` counts the parts now drawing.
    reads: [], places: [], loose: [], inside: 0 };
  const put = (tag, attrs, key, text) => {
    const n = document.createElementNS(NS, tag);
    for (const a in attrs) if (attrs[a] != null && attrs[a] !== false) n.setAttribute(a, attrs[a]);
    if (key != null) n.setAttribute("data-key", key + env.suffix);
    if (text != null) n.textContent = text;
    env.parent.appendChild(n);
    return n;
  };
  k.put = put;
  // What a mark stands for, read by the annotation layer. `note: false` keeps a pointer highlight out of notes.
  const means = (n, o) => {
    if (o.note === false) n.fgs = { skip: true };
    else if (o.data) n.fgs = o.data;
    // Said outright, never guessed from where a mark lies or what it carries: a knob or a labelled guess lies on a curve too.
    if (o.measured) k.marked.push({ node: n, at: o.measured, key: n.getAttribute("data-key") });
    return n;
  };
  // A mark is outlined or filled; asking for one leaves the other off.
  const look = (o, solid) => {
    const fill = o.fill ?? (solid && o.stroke === undefined ? "ink" : "none"), stroke = o.stroke ?? (fill === "none" ? "ink" : "none");
    return {
      class: [stroke === "none" ? "" : o.line || "main", o.dashed && "dashed", o.class].filter(Boolean).join(" ") || null,
      style: `fill:${paint(fill, o.point ? "-line" : "")};stroke:${paint(stroke, "-line")}` + (o.opacity != null ? `;opacity:${o.opacity}` : ""),
      "data-hit": o.hit,
    };
  };

  // Print's panels are several kits in one drawing, so each numbers its own.
  let gradientCount = 0;
  k.gradientId = () => `${gradientSpace(svg)}p${env.panel || 0}g${gradientCount++}`;
  // A reading figure.js draws by hand is made once and then moved by fn, at once and again inside each event of the
  // pointer: a redraw comes a frame later and trails the hand.
  k.follow = (fn) => { k.follows.push(fn); fn(k.pointer); };
  // Strings live in figure.json under "text": {key: "… {name} …"}.
  k.t = (key, vars = {}) => {
    const table = env.text || {};
    if (!(key in table)) throw new Error(`figure.json has no text.${key}`);
    return table[key].replace(/\{(\w+)\}/g, (_, v) => { if (vars[v] == null) throw new Error(`text.${key} needs {${v}}: call k.t("${key}", { ${v}: … })`); return vars[v]; });
  };
  const path = (key, d, o) => {
    const n = put("path", { d, "stroke-linecap": "round", "stroke-linejoin": "round", ...look(o) }, key);
    if (o.dashed) wholeDashes(n, d, env.paper);
    if (o.fade) {
      const a = n.getPointAtLength(0), b = n.getPointAtLength(n.getTotalLength()), id = k.gradientId(), grad = gradient(env.parent, "linearGradient", id, { x1: a.x, y1: a.y, x2: b.x, y2: b.y }), tone = paint(o.stroke || "ink", "-line");
      const ways = { start: [[0, 0], [0.45, 1]], end: [[0.55, 1], [1, 0]], both: [[0, 0], [0.3, 1], [0.7, 1], [1, 0]] }, stops = ways[o.fade === true ? "end" : o.fade];
      if (!stops) throw new Error(`${key}: fade is "start", "end" or "both", not "${o.fade}"`);
      // A PDF keeps a see-through gradient as a bitmap, so in print the line goes over into the colour of the page instead.
      for (const [at, seen] of stops) env.paper ? stopAt(grad, at, seen ? tone : paint("paper")) : stopAt(grad, at, tone, seen);
      n.style.stroke = `url(#${id})`;
    }
    return means(n, o);
  };
  k.path = (key, d, o = {}) => {
    const n = path(key, d, o);
    // What figure.js strokes by hand may be a curve of a chart; a level, a scale or a thin lead is not.
    if (!k.inside && o.note !== false && !["ref", "dots", "measure", "sub"].includes(o.line) && (o.fill ?? "none") === "none") k.loose.push({ node: n, key: key + env.suffix });
    return n;
  };
  k.line = (key, x1, y1, x2, y2, o = {}) => path(key, `M${x1} ${y1}L${x2} ${y2}`, o);
  // o.round names the one side whose corners are round ("left", "right", "top", "bottom"), or "none", for a block that meets others at its square sides.
  k.rect = (key, x, y, w, h, o = {}) => {
    if (!o.rx || !o.round) return means(put("rect", { x, y, width: w, height: h, rx: o.rx, ...look(o, true) }, key), o);
    const r = Math.min(o.rx, w / 2, h / 2), at = (...sides) => (sides.includes(o.round) ? r : 0), [tl, tr, br, bl] = [at("left", "top"), at("right", "top"), at("right", "bottom"), at("left", "bottom")], turn = (c, dx, dy) => (c ? `a${c} ${c} 0 0 1 ${dx * c} ${dy * c}` : "");
    return means(put("path", { d: `M${x + tl} ${y}H${x + w - tr}${turn(tr, 1, 1)}V${y + h - br}${turn(br, -1, 1)}H${x + bl}${turn(bl, -1, -1)}V${y + tl}${turn(tl, 1, -1)}Z`, ...look(o, true) }, key), o);
  };
  k.circle = (key, x, y, r, o = {}) => means(put("circle", { cx: x, cy: y, r, ...look(o, true) }, key), o);
  // "$x_i$" inside a label is set as math.
  k.text = (key, x, y, str, o = {}) => {
    const n = put("text", { x, y, "text-anchor": o.anchor, class: o.class, style: o.tone ? `fill:${paint(o.tone, "-text")}` : null, "data-hit": o.hit }, key);
    if (str != null) setWords(n, str, env.paper);
    if (o.halo) {
      // A patch of page colour behind the letters; stroking them instead prints as a Type 3 font.
      const b = n.getBBox();
      const patch = k.rect(`${key}:halo`, b.x - 2, b.y, b.width + 4, b.height, { fill: o.halo === true ? "paper" : o.halo, note: false });
      // What read.js leaves its grey line out of.
      patch.classList.add("halo");
      env.parent.insertBefore(patch, n);
    }
    // The pieces and lines one sentence is broken into carry its name, so a copy puts them together again.
    if (o.of) n.setAttribute("data-of", o.of);
    return means(n, o);
  };
  // An icon of figure.json "icons", its middle at x, y. Its lines are as thick as the figure's own, whatever its size.
  k.icon = (key, name, x, y, o = {}) => {
    if (!env.icons?.[name]) throw new Error(`figure.json has no icons.${name}`);
    const size = o.size || (k.paper ? 17 : 24), scale = size / 24, tone = paint(o.tone || "ink", "-line"), was = env.parent;
    const g = put("g", { transform: `translate(${fixed(x - size / 2)} ${fixed(y - size / 2)}) scale(${+scale.toFixed(4)})`, "data-hit": o.hit, opacity: o.opacity, class: "icon", "stroke-linecap": "round", "stroke-linejoin": "round" }, key);
    env.parent = g;
    for (const part of env.icons[name]) {
      const [tag, { fill, ...attrs }] = typeof part === "string" ? ["path", { d: part }] : part;
      put(tag, { ...attrs, style: `fill:${fill ? tone : "none"};stroke:${fill === 1 ? "none" : tone};stroke-width:calc(var(--lw)*${(0.9 / scale).toFixed(3)}px)` });
    }
    env.parent = was;
    return means(g, { data: { kind: "part", part: name, value: "" }, ...o });
  };
  // An invisible target: not a mark, so it carries no key and no explanation.
  k.hit = (id, x, y, w, h) => put("rect", { x, y, width: w, height: h, class: "hit", "data-hit": id });
  // Room that says something while empty, such as the space between two axes; scripts/shape.js does not count it as blank.
  // It is held to the shape of a chart; `chart` gives its name and its size where names stand beside the space, or null where its shape is the thing's own.
  k.plot = (x, y, w, h, chart = {}) => {
    if (chart) k.charts.push({ name: chart.name ?? `the chart at ${Math.round(x)},${Math.round(y)}`, w: chart.w ?? w, h: chart.h ?? h, inset: !!chart.inset });
    return put("rect", { x, y, width: w, height: h, class: "plot" });
  };
  // An invisible handle: dragging inside it sets the slider to toValue(x, y).
  k.drag = (id, x, y, w, h, toValue, cursor = "ew-resize") => {
    const n = put("rect", { x, y, width: w, height: h, class: "hit", "data-hit": id, style: `cursor:${cursor};touch-action:none` });
    n.fgsDrag = toValue;
    return n;
  };

  // The one thing in the drawing a hand moves: a knob in the accent, taken hold of within 15 of its middle. It moves on a page being marked up too, where a stroke from anywhere else is a mark.
  k.grip = (id, x, y, toValue, cursor) => {
    const knob = k.circle(`${id}:grip`, x, y, 5, { fill: "accent", note: false }), hold = k.drag(`${id}:grip`, x - 15, y - 15, 30, 30, toValue, cursor);
    hold.fgsGrip = true;
    for (const n of [knob, hold]) n.classList.add("grip");
  };

  // The mark drawn last, so a part can put something under what it is about to draw.
  k.last = () => env.parent.lastElementChild;

  k.measure = (str, cls) => {
    const n = k.text(null, 0, 0, str, { class: cls }), w = n.getComputedTextLength();
    n.remove();
    return w;
  };
  // Where a sentence may break: at spaces, never inside $math$ or `code`.
  // A name too long for a box, such as a model's, may also break after its hyphens, slashes and underscores.
  k.pieces = (str) => (str.match(/(?:\$(?=\S)[^$]*?\S\$(?!\d)|`[^`]+`|[\S\u00a0])+|[^\S\u00a0]+/g) || [""]).flatMap((p) => (p.length > 16 && !/[$`]/.test(p) ? p.match(/[^-/_]*[-/_]+|[^-/_]+/g) : [p]));
  // The lines a sentence takes in width w.
  k.lines = (str, w, cls) => {
    const rows = [];
    for (const piece of String(str).split("\n")) {
      let row = "";
      for (const word of k.pieces(piece)) {
        if (row.trim() && k.measure((row + word).trimEnd(), cls) > w) { rows.push(row.trimEnd()); row = word.trimStart(); } else row += word;
      }
      rows.push(row.trimEnd());
    }
    return rows;
  };
  k.leading = (cls) => (k.paper ? 12.5 : cls === "head" ? 20 : 18);
  // The same, drawn. Returns the height.
  k.wrap = (key, x, y, w, str, o = {}) => {
    const rows = k.lines(str, w, o.class), step = o.leading || k.leading(o.class);
    rows.forEach((r, i) => r && k.text(rows.length > 1 ? `${key}:l${i}` : key, x, y + i * step, r, { of: key, ...o }));
    return rows.length * step;
  };

  const small = (name, w, h) => {
    const id = `${name} ${w}x${h}`;
    if (!env.cache.has(id)) {
      const c = document.createElement("canvas");
      c.width = w; c.height = h;
      const g = c.getContext("2d");
      g.imageSmoothingQuality = "high";
      g.drawImage(env.images[name], 0, 0, w, h);
      env.cache.set(id, c);
    }
    return env.cache.get(id);
  };
  // o.pixels [w,h]: the picture as it is at that many pixels. o.crop [x,y,w,h] as fractions of it.
  k.image = (key, name, x, y, w, h, o = {}) => {
    if (!env.images[name]) throw new Error(`figure.json has no images.${name}`);
    const im = env.images[name], [pw, ph] = o.pixels || [im.naturalWidth, im.naturalHeight], [cx, cy, cw, ch] = o.crop || [0, 0, 1, 1];
    const id = `${name} ${pw}x${ph} ${cx},${cy},${cw},${ch} ${w}x${h}`;
    if (!env.cache.has(id)) {
      // Cut to what shows, at no more than 600 dpi, so a PDF carries only the pixels it prints.
      const src = o.pixels ? small(name, pw, ph) : im, c = document.createElement("canvas");
      // A picture "at so many pixels" is enlarged here in whole blocks: PDF viewers smooth a small bitmap whatever it asks for.
      const zoom = o.pixels ? Math.max(1, Math.floor((w * 6.25) / (cw * pw))) : 1;
      c.width = Math.max(1, Math.round(Math.min(cw * pw * zoom, w * 6.25))); c.height = Math.max(1, Math.round(Math.min(ch * ph * zoom, h * 6.25)));
      const g = c.getContext("2d");
      g.imageSmoothingEnabled = c.width < cw * pw;
      g.imageSmoothingQuality = "high";
      g.drawImage(src, cx * pw, cy * ph, cw * pw, ch * ph, 0, 0, c.width, c.height);
      env.cache.set(id, c.toDataURL(o.pixels ? "image/png" : "image/jpeg", 0.86));
    }
    return means(put("image", { href: env.cache.get(id), x, y, width: w, height: h, preserveAspectRatio: "none", class: o.pixels ? "pixels" : null, "data-hit": o.hit }, key), o);
  };
  // A computed picture, such as light or a field: fn(u, v) gives [r, g, b] from 0 to 1 at each point of the box.
  k.raster = (key, x, y, w, h, fn, o = {}) => {
    const px = o.px || (k.paper ? 3 : 1.5), c = document.createElement("canvas"), g = c.getContext("2d");
    c.width = Math.max(1, Math.round(w * px)); c.height = Math.max(1, Math.round(h * px));
    const im = g.createImageData(c.width, c.height);
    for (let j = 0, i = 0; j < c.height; j++) for (let n = 0; n < c.width; n++) {
      const [r, gr, b, a = 1] = fn((n + 0.5) / c.width, (j + 0.5) / c.height);
      im.data[i++] = r * 255; im.data[i++] = gr * 255; im.data[i++] = b * 255; im.data[i++] = a * 255;
    }
    g.putImageData(im, 0, 0);
    return means(put("image", { href: c.toDataURL("image/png"), x, y, width: w, height: h, preserveAspectRatio: "none", "data-hit": o.hit }, key), o);
  };
  // Mean colour of each cell, read off the picture itself: a measured value, not a chosen one.
  k.sample = (name, cols, rows) => {
    const id = `sample ${name} ${cols}x${rows}`;
    if (!env.cache.has(id)) {
      const px = small(name, cols * 8, rows * 8).getContext("2d").getImageData(0, 0, cols * 8, rows * 8).data, out = [];
      for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
        const sum = [0, 0, 0];
        for (let y = r * 8; y < r * 8 + 8; y++) for (let x = c * 8; x < c * 8 + 8; x++) for (let i = 0; i < 3; i++) sum[i] += px[(y * cols * 8 + x) * 4 + i];
        out.push("#" + sum.map((v) => Math.round(v / 64).toString(16).padStart(2, "0")).join(""));
      }
      env.cache.set(id, out);
    }
    return env.cache.get(id);
  };
  // A measured value from 0 to 1 as a step of the ramp, for a heat map; its mark says "data": true.
  k.ramp = (t) => {
    const at = Math.min(1, Math.max(0, t)) * 4, i = Math.min(3, Math.floor(at));
    return `color-mix(in oklab,var(--s${i + 1}) ${((1 - (at - i)) * 100).toFixed(1)}%,var(--s${i + 2}))`;
  };
  // Glides to a target a click has changed, within 0.2 s; a hand on the figure, paper and reduced motion go straight there.
  k.ease = (name, target, o) => env.ease(name, target, o);
  // Kept between redraws, for a part that must not flip back and forth, such as which side a label is on.
  k.memo = env.cache;
  // Draws inside a moved, faded group; keys stay unique across the figure.
  k.group = (x, y, fn, o = {}) => {
    const g = put("g", { transform: `translate(${x} ${y})`, opacity: o.opacity }), was = env.parent;
    env.parent = g;
    try { return fn(k); } finally { env.parent = was; }
  };
  // Counted by check: a figure has one main picture, and anything else is an inset of at most a sixth of it.
  k.picture = (name, x, y, w, h, o = {}) => {
    if (!k.quiet) k.pictures.push({ name, box: [x, y, x + w, y + h], inset: !!o.inset });
  };
  // The sentence under the figure, as HTML that may hold $math$. Paper has none.
  // Words from the data, for k.say: a name such as <s> would be taken for HTML there.
  k.html = (str) => htmlOf(str);
  // All that k.say may come to say, so its line is given the room of the longest at once and nothing below it moves.
  k.sayings = (list) => { k.may = list; };
  k.say = (html) => { k.said = html.replace(MATH, (_, tex) => mathHtml(mathRuns(tex))); };
  const own = new Set(Object.keys(k));
  addParts(k);
  addThings(k);
  addScene(k);
  for (const name of Object.keys(k)) if (!own.has(name) && typeof k[name] === "function") {
    const part = k[name];
    k[name] = (...args) => { k.inside++; try { return part(...args); } finally { k.inside--; } };
  }
  window.fgsWatch?.(k);
  return k;
}
