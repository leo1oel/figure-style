const softmax = (degrees, tau) => {
  const cos = degrees.map((d) => Math.cos((d * Math.PI) / 180)), top = Math.max(...cos), e = cos.map((c) => Math.exp((c - top) / tau));
  const z = e.reduce((a, b) => a + b, 0);
  return e.map((x) => x / z);
};
const pct = (p) => (p < 0.001 ? "<0.1%" : (p * 100).toFixed(p < 0.0995 ? 1 : 0) + "%");
const LO = 0.003, HI = 0.1;

function draw(k) {
  const { captions, degrees, columns } = k.data;
  const wide = !k.paper && k.W >= 560;
  const plot = { x: 34, y: k.paper ? 18 : 22, w: wide ? k.W * 0.46 - 34 : k.W - 64, h: k.paper ? 108 : 170 };
  const ax = k.axes("plot", { ...plot, xd: [LO, HI], yd: [0, 1], xlog: true, xt: [0.003, 0.01, 0.03, 0.1], yt: [0, 0.5, 1],
    fy: (v) => (v ? v * 100 + "%" : "0"), yl: k.t("prob"), xl: k.t("tau") });

  // The temperature being read: under the pointer on the plot, otherwise the slider's.
  const p = k.pointer;
  const over = p && p.x >= plot.x && p.x <= plot.x + plot.w && p.y >= plot.y - 8 && p.y <= plot.y + plot.h;
  const tau = over ? LO * (HI / LO) ** ((p.x - plot.x) / plot.w) : k.value;
  const row = p?.hit?.startsWith("table:") ? +p.hit.split(":")[1] : null;
  const lit = row ?? 0;

  const samples = Array.from({ length: 81 }, (_, i) => LO * (HI / LO) ** (i / 80));
  const all = samples.map((t) => softmax(degrees, t));
  captions.forEach((_, i) =>
    k.curve(`curve:${i}`, ax, samples.map((t, j) => [t, all[j][i]]), { name: captions[i], ...(i !== lit && { line: "sub" }) }));

  // Name each curve where it ends on the right; the three low ones share a label.
  const right = softmax(degrees, HI);
  k.text("end:0", ax.px(HI) + 5, ax.py(right[0]) + 4, "t1", { tone: "key" });
  k.text("end:1", ax.px(HI) + 5, ax.py(right[1]) + 2, "t2");
  k.text("end:rest", ax.px(HI) + 5, ax.py(right[3]) + 9, "t3–5", { tone: "muted" });

  if (!k.paper) {
    const at = softmax(degrees, tau);
    k.line("now:rule", ax.px(tau), plot.y, ax.px(tau), plot.y + plot.h, { line: "measure", stroke: "accent", note: false });
    at.forEach((v, i) => k.circle(`now:${i}`, ax.px(tau), ax.py(v), i === lit ? 3.5 : 2, { fill: "paper", stroke: "ink", note: false }));
    k.say(k.t("line", { tau: tau.toFixed(3), name: captions[lit], p: pct(at[lit]) }));
  }

  const tx = wide ? k.W * 0.46 + 36 : 0, ty = wide ? 56 : plot.y + plot.h + (k.paper ? 40 : 44);
  const tw = k.W - tx, pic = k.paper ? 26 : 40;
  k.image("input", "cat", tx, wide ? 2 : ty, pic, pic, { rx: 4 });
  k.text("table:ask", tx + pic + 10, (wide ? 2 : ty) + pic / 2 + 4, k.t("ask"), { class: "say", tone: "muted" });

  const at = columns.map((t) => softmax(degrees, t)), num = k.paper ? 46 : 52;
  const height = k.table("table", tx, wide ? ty : ty + pic + 6, {
    cols: [{ label: "", w: 22 }, { label: k.t("caption"), w: tw - 22 - 2 * num }, ...columns.map((t) => ({ label: "τ " + t, w: num, align: "end", best: "max" }))],
    rows: captions.map((c, i) => ["t" + (i + 1), c, ...at.map((a) => pct(a[i]))]),
  });
  return Math.max((wide ? ty : ty + pic + 6) + height + 6, plot.y + plot.h + 38);
}
