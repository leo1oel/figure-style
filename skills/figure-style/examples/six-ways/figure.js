// Six things to say, six ways to draw them. Each stands in a column of about 180 to 260 units.
const softmax = (degrees, tau) => {
  const cos = degrees.map((d) => Math.cos((d * Math.PI) / 180)), top = Math.max(...cos), e = cos.map((c) => Math.exp((c - top) / tau));
  const z = e.reduce((a, b) => a + b, 0);
  return e.map((x) => x / z);
};

// The pointer, where it is over one of the six.
const over = (p, x, y, w, h) => (p && p.x >= x && p.x <= x + w && p.y >= y && p.y <= y + h ? p : null);

const forms = {
  rate(k, x, y, W) {
    const lr = (s) => (s < 0.1 ? s / 0.1 : 0.5 * (1 + Math.cos((Math.PI * (s - 0.1)) / 0.9)));
    k.line("rate:axis", x, y + 66, x + W, y + 66, { line: "measure" });
    k.line("rate:warm", x + 0.1 * W, y + 66, x + 0.1 * W, y + 8, { line: "ref" });
    k.path("rate:curve", Array.from({ length: 101 }, (_, i) => `${i ? "L" : "M"}${(x + (i / 100) * W).toFixed(1)} ${(y + 66 - lr(i / 100) * 58).toFixed(1)}`).join(""), { stroke: "s4" });
    k.text("rate:label:warm", x + 0.1 * W + 6, y + 80, k.t("warm"), { tone: "muted" });
    k.text("rate:label:done", x + W, y + 80, k.t("done"), { anchor: "end", tone: "muted" });
    if (k.paper) return;
    const line = k.line("rate:now", x, y + 8, x, y + 66, { line: "measure", stroke: "s3", note: false });
    line.classList.add("cursor");
    // The crossing as a chart's grey line draws it: the curve's colour, with a rim of page colour.
    const rim = k.circle("rate:now:rim", x, y, 4.8, { fill: "paper", note: false }), dot = k.circle("rate:now:dot", x, y, 2.8, { fill: "s4", note: false });
    const value = k.text("rate:now:value", x + W, y + 14, "", { anchor: "end", class: "bold", tone: "key", note: false });
    k.follow((pointer) => {
      const p = over(pointer, x, y, W, 84);
      for (const n of [line, rim, dot, value]) n.setAttribute("visibility", p ? "visible" : "hidden");
      if (!p) return;
      const s = Math.min(1, Math.max(0, (p.x - x) / W)), at = x + s * W;
      line.setAttribute("d", `M${at} ${y + 8}L${at} ${y + 66}`);
      for (const n of [rim, dot]) { n.setAttribute("cx", at); n.setAttribute("cy", y + 66 - lr(s) * 58); }
      value.textContent = k.t("lr", { v: Math.round(lr(s) * 100) });
    });
  },
  memory(k, x, y, W) {
    k.text("memory:title", x, y + 14, k.t("bytes"), { class: "say", tone: "muted" });
    k.split("memory", x, y + 26, W, [
      { id: "weight", v: 4, label: k.t("weight"), note: "4", fill: "s3" },
      { id: "grad", v: 4, label: k.t("grad"), note: "4", fill: "s2" },
      { id: "adam", v: 8, label: "Adam", note: "8", fill: "s4" },
    ]);
  },
  shift(k, x, y, W) {
    const a = softmax(k.data.degrees, 0.07), b = softmax(k.data.degrees, 0.01), at = (v) => y + 74 - v * 66, l = x + 40, r = x + W - 40;
    // The line under the pointer is read out at both ends; at rest it is the cat's.
    const p = over(k.pointer, x, y, W, 94), s = p && Math.min(1, Math.max(0, (p.x - l) / (r - l)));
    const on = p ? a.reduce((m, v, i) => (Math.abs(at(v + (b[i] - v) * s) - p.y) < Math.abs(at(a[m] + (b[m] - a[m]) * s) - p.y) ? i : m), 0) : 0;
    a.forEach((v, i) => {
      k.line(`shift:${i}`, l, at(v), r, at(b[i]), i === on ? { stroke: "s4" } : { line: "sub" });
      for (const [side, px, q] of [["a", l, v], ["b", r, b[i]]]) k.circle(`shift:${i}:${side}`, px, at(q), 2.2, { fill: i === on ? "s4" : "muted" });
    });
    const pct = (v) => (v > 0 && v < 0.01 ? "<1%" : Math.round(v * 100) + "%");
    k.text("shift:from", l - 7, at(a[on]) + 4, pct(a[on]), { anchor: "end", tone: "key" });
    k.text("shift:to", r + 7, at(b[on]) + 4, pct(b[on]), { tone: "key" });
    k.text("shift:t1", l, y + 90, "τ 0.07", { anchor: "middle", tone: "muted" });
    k.text("shift:t2", r, y + 90, "τ 0.01", { anchor: "middle", tone: "muted" });
  },
  loss(k, x, y) {
    k.text("loss:question", x, y + 28, k.t("ask"), { class: "say", tone: "muted" });
    const w = k.measure(k.t("answer"), "say");
    k.rect("loss:mark", x - 3, y + 42, w + 6, 21, { fill: "s2", opacity: 0.45, rx: 3 });
    k.text("loss:answer", x, y + 57, k.t("answer"), { class: "say", tone: "key" });
    k.text("loss:only", x + w + 12, y + 57, k.t("only"), { class: "say", tone: "muted" });
  },
  mask(k, x, y) {
    const words = k.data.words, u = 15, left = x + 40;
    const p = over(k.pointer, x, y, left - x + words.length * u, 2 + words.length * u), row = p ? Math.min(words.length - 1, Math.max(0, Math.floor((p.y - y - 2) / u))) : 3;
    words.forEach((word, i) => {
      k.text(`mask:word:${i}`, left - 8, y + 13 + i * u, word, { anchor: "end" });
      words.forEach((_, j) => k.rect(`mask:${i}:${j}`, left + j * u, y + 2 + i * u, u - 2, u - 2,
        j <= i ? { rx: 1.5, fill: i === row ? "s4" : "s2" } : { rx: 1.5, stroke: "faint", line: "sub" }));
    });
    k.text("mask:read", left + words.length * u + 10, y + 13 + row * u, k.t("read", { n: row + 1 }), { class: "say", tone: "muted" });
  },
  angle(k, x, y, W) {
    const o = [x + W * 0.36, y + 80], R = Math.min(70, W * 0.3), at = (d, r) => [o[0] + r * Math.cos((d * Math.PI) / 180), o[1] - r * Math.sin((d * Math.PI) / 180)];
    const f = ([a, b]) => `${a.toFixed(1)} ${b.toFixed(1)}`;
    const arrow = (key, d, opts) => k.arrow(key, ...o, ...at(d, R), opts);
    k.line("angle:up", o[0], o[1], o[0], y + 2, { line: "ref" });
    k.text("angle:ninety", o[0] + 6, y + 11, "90°", { tone: "muted" });
    arrow("angle:g1", 0);
    arrow("angle:g2", 120);
    arrow("angle:sum", 60, { kind: "sum", stroke: "accent" });
    k.path("angle:arc", `M${f(at(0, 22))}A22 22 0 0 0 ${f(at(120, 22))}`, { line: "measure" });
    k.text("angle:deg", o[0] + 24, o[1] - 10, "120°", { halo: true });
    k.text("angle:l1", o[0] + R + 6, o[1] + 4, "g₁", { class: "var" });
    k.text("angle:l2", at(120, R)[0] - 8, at(120, R)[1] + 4, "g₂", { class: "var", anchor: "end" });
    k.text("angle:same", x + W, y + 40, k.t("same"), { anchor: "end", class: "say", tone: "key" });
  },
};

function draw(k) {
  const columns = k.W >= 520 ? 3 : 1, gap = k.paper ? 28 : 34, W = Math.min(260, (k.W - gap * (columns - 1)) / columns), step = k.paper ? 138 : 158;
  Object.entries(forms).forEach(([name, form], i) => {
    const x = (i % columns) * (W + gap) + (columns === 1 ? (k.W - W) / 2 : 0), y = Math.floor(i / columns) * step;
    k.text(`say:${i}`, x, y + 14, k.t("s" + (i + 1)), { class: k.paper ? "say" : "head", tone: "key" });
    k.text(`why:${i}`, x, y + (k.paper ? 28 : 33), k.t("w" + (i + 1)), { class: "say", tone: "muted" });
    form(k, x, y + (k.paper ? 34 : 43), W);
  });
  return Math.ceil(6 / columns) * step - 16;
}
