// What a schematic is drawn of: a few real objects seen from the side, and the parts that tell what happens to them
// over time. parts.md is their reference; keep the two in step.

// Fills this dark carry a word in the page colour.
const DARK = ["ink", "key", "accent", "c1", "c2", "c3", "c4", "c5", "s4", "s5"];

function addThings(k) {
  const P = (x, y) => `${fixed(x)} ${fixed(y)}`;
  const scaleOf = (o) => o.scale ?? 1;
  const body = { fill: "s3", stroke: "muted" };
  const joint = (key, x, y, r) => k.circle(key, x, y, r, { fill: "paper", stroke: "muted" });
  // A rounded piece that narrows from one joint to the next.
  const limb = (key, a, b, r1, r2) => {
    const d = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, t = Math.atan2(b[1] - a[1], b[0] - a[0]), s = Math.acos(clamp((r1 - r2) / d, -1, 1));
    const p = (c, r, g) => P(c[0] + r * Math.cos(g), c[1] + r * Math.sin(g));
    k.path(key, `M${p(a, r1, t + s)}A${r1} ${r1} 0 1 1 ${p(a, r1, t - s)}L${p(b, r2, t - s)}A${r2} ${r2} 0 0 1 ${p(b, r2, t + s)}Z`, { fill: "s1", stroke: "muted" });
  };
  // Two fingers pointing down from (x, y), their tips 22 lower; open is the room between them.
  const hand = (key, x, y, u, open) => {
    const gap = open * u, palm = Math.max(18 * u, gap + 8 * u);
    k.rect(`${key}:palm`, x - palm / 2, y + 4 * u, palm, 6 * u, { ...body, rx: 1.5 * u });
    for (const side of [-1, 1]) {
      const f = x + (side * gap) / 2;
      k.path(`${key}:finger${side}`, `M${P(f, y + 10 * u)}L${P(f + side * 4 * u, y + 10 * u)}L${P(f + side * 4 * u, y + 17 * u)}L${P(f + side * 1.5 * u, y + 22 * u)}L${P(f, y + 22 * u)}Z`, body);
    }
    joint(`${key}:wrist`, x, y + 2 * u, 4.4 * u);
  };

  // A robot arm standing on (x, y), its hand's tips at tip: it works out its own two joints.
  k.arm = (key, x, y, tip, o = {}) => {
    const u = scaleOf(o), a = [x, y - 17 * u], w = [tip[0], tip[1] - 22 * u], L = 42 * u;
    const dx = w[0] - a[0], dy = w[1] - a[1], far = Math.hypot(dx, dy), d = clamp(far, 1, 2 * L - 0.5);
    if (far > 2 * L + 0.5) k.faults.push(`arm ${key}: the hand is ${Math.round(far - 2 * L)} units past what the arm reaches; move the arm nearer or give it a larger scale`);
    const g = Math.atan2(dy, dx) - Math.acos(clamp(d / (2 * L), -1, 1)), e = [a[0] + L * Math.cos(g), a[1] + L * Math.sin(g)];
    k.path(`${key}:base`, `M${P(x - 13 * u, y)}L${P(x - 13 * u, y - 5 * u)}L${P(x - 7 * u, y - 7 * u)}L${P(x - 6 * u, y - 17 * u)}L${P(x + 6 * u, y - 17 * u)}L${P(x + 7 * u, y - 7 * u)}L${P(x + 13 * u, y - 5 * u)}L${P(x + 13 * u, y)}Z`, body);
    limb(`${key}:upper`, a, e, 7 * u, 5.4 * u);
    limb(`${key}:fore`, e, [w[0], w[1] + 2 * u], 5.4 * u, 4 * u);
    joint(`${key}:shoulder`, ...a, 3 * u);
    joint(`${key}:elbow`, ...e, 2.5 * u);
    hand(key, ...w, u, o.open ?? 18);
  };
  // The hand alone, its tips at (x, y), on a straight link that comes down from the height `from`.
  k.gripper = (key, x, y, o = {}) => {
    const u = scaleOf(o), top = y - 22 * u, from = o.from ?? top - 20 * u;
    k.rect(`${key}:link`, x - 4.5 * u, from, 9 * u, Math.max(1, top - from + 1), { fill: "s1", stroke: "muted" });
    hand(key, x, top, u, o.open ?? 18);
  };
  // A mug standing on (x, y), its handle to the right.
  k.cup = (key, x, y, o = {}) => {
    const u = scaleOf(o);
    k.path(`${key}:handle`, `M${P(x + 6.5 * u, y - 13 * u)}C${P(x + 13 * u, y - 14 * u)} ${P(x + 13 * u, y - 4 * u)} ${P(x + 5.5 * u, y - 4 * u)}`, { stroke: "muted" });
    k.path(`${key}:body`, `M${P(x - 7 * u, y - 17 * u)}L${P(x + 7 * u, y - 17 * u)}L${P(x + 5.5 * u, y)}L${P(x - 5.5 * u, y)}Z`, { fill: o.fill ?? "s2", stroke: "muted" });
  };
  // A shallow tray standing on (x, y).
  k.tray = (key, x, y, o = {}) => {
    const u = scaleOf(o);
    k.path(key, `M${P(x - 18 * u, y - 6 * u)}L${P(x - 14 * u, y)}L${P(x + 14 * u, y)}L${P(x + 18 * u, y - 6 * u)}`, { stroke: "muted" });
  };
  // A parcel, 26 by 19, standing on (x, y); the accent marks it as the thing the sentence is about.
  k.parcel = (key, x, y, o = {}) => {
    const u = scaleOf(o), tone = o.tone ?? "c1";
    k.rect(`${key}:box`, x - 13 * u, y - 19 * u, 26 * u, 19 * u, { fill: `${tone}-pale`, stroke: tone, rx: 1.5 * u });
    k.line(`${key}:tape`, x, y - 19 * u, x, y - 11 * u, { stroke: tone });
    k.line(`${key}:seam`, x - 13 * u, y - 11 * u, x + 13 * u, y - 11 * u, { stroke: tone, line: "measure" });
  };
  // A conveyor belt whose top is at y and left end at x; it has run `moved` units to the right.
  k.belt = (key, x, y, w, o = {}) => {
    const u = scaleOf(o), h = 9 * u, step = 13 * u, rollers = Math.max(2, Math.floor(w / (26 * u))), off = (((o.moved ?? 0) % step) + step) % step;
    k.rect(`${key}:band`, x, y, w, h, { fill: "s2", stroke: "muted", rx: h / 2 });
    for (let c = x + 5 * u + off, i = 0; c < x + w - 4 * u; c += step, i++) k.line(`${key}:cleat${i}`, c, y, c, y - 2.4 * u, { stroke: "muted", note: false });
    for (let i = 0; i < rollers; i++) joint(`${key}:roller${i}`, x + h / 2 + (i * (w - h)) / (rollers - 1), y + h / 2, 2.6 * u);
  };
  // The frame of a camera's picture, with its name over it. What the camera sees is drawn inside afterwards.
  k.view = (key, x, y, w, h, o = {}) => {
    k.rect(`${key}:frame`, x, y, w, h, { stroke: o.tone ?? "faint", rx: 4 });
    if (o.word) k.text(`${key}:word`, x, y - (k.paper ? 6 : 8), o.word, { class: "say", tone: "muted" });
  };

  // Stretches along one scale of time or of anything else, to that scale. A stretch says the first of its words that
  // fits inside it, and none where none does. o.now draws how far the clock has come, above the strip.
  k.strip = (key, x, y, w, parts, o = {}) => {
    const [from, to] = o.span ?? [Math.min(...parts.map((p) => p.from)), Math.max(...parts.map((p) => p.to))];
    const h = o.h ?? (k.paper ? 14 : 18), gap = o.gap ?? 0, at = (v) => x + ((clamp(v, from, to) - from) / (to - from || 1)) * w;
    for (const p of parts) {
      const a = at(p.from), b = at(p.to), wide = Math.max(0, b - a - gap), fill = p.fill ?? "s2";
      if (!wide) continue;
      const data = { kind: "stretch", part: p.id, from: p.from, to: p.to };
      // A dashed outline is a stretch in which nothing goes on.
      if (p.dashed) k.rect(`${key}:${p.id}`, a + 0.5, y + 0.5, Math.max(0.5, wide - 1), h - 1, { stroke: "muted", dashed: true, data });
      else k.rect(`${key}:${p.id}`, a, y, wide, h, { fill, data });
      const word = [p.words ?? []].flat().find((s) => k.measure(s, "say") + 11 < wide);
      if (word) k.text(`${key}:${p.id}:said`, a + 6, y + h / 2 + (k.paper ? 3 : 4), word, { class: "say", tone: p.tone ?? (p.dashed ? "muted" : DARK.includes(fill) ? "paper" : "key") });
    }
    // Over the strip, not on it, so it crosses no word. Print has no clock.
    if (o.now != null && !k.paper) {
      k.line(`${key}:now`, x, y - 4, at(o.now), y - 4, { stroke: "key", note: false });
      k.circle(`${key}:now:dot`, at(o.now), y - 4, 3, { fill: "key", note: false });
    }
    return h;
  };

  // Lines of code in the mono, their spaces kept. o.typed is the share of all letters written so far, the rest
  // standing pale; o.run lights the line that runs.
  k.code = (key, x, y, lines, o = {}) => {
    const step = o.leading ?? (k.paper ? 14 : 18), size = k.paper ? 9.4 : 11, all = lines.join("").length;
    let left = k.paper || o.typed == null ? all : Math.round(clamp(o.typed, 0, 1) * all), widest = 0;
    lines.forEach((line, i) => {
      // SVG drops a space at the start of a text and folds several into one.
      const whole = line.replace(/ /g, "\u00a0"), done = whole.slice(0, Math.max(0, left)), base = y + i * step, probe = k.text(null, 0, 0, null);
      left -= line.length;
      probe.textContent = whole;
      const w = probe.getComputedTextLength();
      probe.remove();
      widest = Math.max(widest, w);
      if (o.run === i && !k.paper) k.rect(`${key}:run`, x - 4, base - size - 2, w + 8, size + 7, { fill: "c1-pale", rx: 3 });
      const n = k.text(`${key}:${i}`, x, base, null, { tone: "key" });
      n.textContent = done;
      if (done.length < whole.length) {
        const rest = n.appendChild(document.createElementNS(NS, "tspan"));
        rest.setAttribute("style", "fill:var(--muted)");
        rest.textContent = whole.slice(done.length);
      }
    });
    return { w: widest, h: lines.length * step };
  };

  // There and back between two points: a solid arrow from a to b beside a dashed one from b to a.
  k.loop = (key, [x1, y1], [x2, y2], o = {}) => {
    const len = Math.hypot(x2 - x1, y2 - y1) || 1, half = (o.gap ?? 14) / 2, dx = (-(y2 - y1) / len) * half, dy = ((x2 - x1) / len) * half, kind = o.kind ?? key.split(":")[0], stroke = o.stroke ?? "ink";
    k.arrow(key, x1 - dx, y1 - dy, x2 - dx, y2 - dy, { stroke, kind });
    k.arrow(`${key}:return`, x2 + dx, y2 + dy, x1 + dx, y1 + dy, { stroke, dashed: true, kind: `${kind}-back` });
  };

  // A mark for each of a row of places, such as where a hand has been. tone, shape and opacity may be functions of the step.
  k.trail = (key, points, o = {}) => {
    const of = (v, i) => (typeof v === "function" ? v(i) : v);
    points.forEach(([x, y], i) => k.mark(`${key}:${i}`, of(o.shape, i) ?? "disc", x, y, o.r ?? 1.9, { tone: of(o.tone, i) ?? "c1", opacity: of(o.opacity, i), note: false }));
  };

  // Room that is empty because that is what the figure says, such as the place a parcel was taken from.
  k.empty = (x, y, w, h) => k.plot(x, y, w, h, null);
}
