const LO = 0.003, HI = 0.1, TONES = ["accent", "s5"], pct = (p) => (p < 0.001 ? "<0.1%" : (p * 100).toFixed(p < 0.0995 ? 1 : 0) + "%");
const softmax = (degrees, tau) => {
  const cos = degrees.map((d) => Math.cos((d * Math.PI) / 180)), e = cos.map((c) => Math.exp((c - Math.max(...cos)) / tau)), z = e.reduce((a, b) => a + b);
  return e.map((x) => x / z);
};

function draw(k) {
  const { degrees, captions, trained } = k.data, names = captions, ends = [names[0], names[1], k.t("rest")].map((s) => k.measure(s, "say"));
  // What each curve reads stands beside its name, in room kept for it; a narrow page has it under the name.
  const under = k.W < 600, value = k.paper ? 0 : k.measure("<0.1%", "bold") + 7, room = Math.max(...ends.map((w) => w + (under ? 0 : value))) + 10;
  const ax = k.axes("plot", { x: 36, y: 26, w: k.W - 36 - room, h: k.paper ? 110 : 220, xlog: true, xd: [LO, HI], yd: [0, 1], xt: [0.003, 0.01, 0.03, 0.1], yt: [0, 0.5, 1], fy: (v) => v * 100 + "%", xl: k.t("tau"), yl: k.t("prob"), follow: false });
  const taus = Array.from({ length: 81 }, (_, i) => LO * (HI / LO) ** (i / 80)), at = taus.map((t) => softmax(degrees, t));

  for (const [id, tau] of Object.entries(trained)) k.line(`train:${id}`, ax.px(tau), ax.y, ax.px(tau), ax.y + ax.h, { line: "ref", stroke: "muted" });
  names.forEach((name, i) => k.curve(`caption:${i}`, ax, taus.map((t, j) => [t, at[j][i]]), { name, stroke: TONES[i] || "s3" }));
  const end = at.at(-1);
  const read = softmax(degrees, ax.over ?? k.value), shown = (v) => (k.paper ? null : v);
  k.ends("name", ax.x + ax.w + 7, [{ id: 0, y: ax.py(end[0]), text: names[0], tone: "key", value: shown(pct(read[0])) }, { id: 1, y: ax.py(end[1]), text: names[1], value: shown(pct(read[1])) }, { id: "rest", y: ax.py(end[3]), text: k.t("rest"), tone: "muted", value: shown(pct(read[3])) }], { class: "say", under: under && !k.paper, gap: under && !k.paper ? 34 : undefined });
  // The photo sits in the empty corner under the first curve, small.
  if (!k.paper) k.image("photo", "cat", ax.x + 14, ax.y + ax.h - 78, 54, 54);

  if (!k.paper) {
    const tau = k.ease("tau", Math.log(ax.over ?? k.value)), t = Math.exp(tau), p = softmax(degrees, t), x = ax.px(t);
    k.line("now:rule", x, ax.y, x, ax.y + ax.h, { line: "measure", stroke: "ink", note: false });
    [0, 1].forEach((i) => k.circle(`now:${i}`, x, ax.py(p[i]), 3.6, { fill: "paper", stroke: TONES[i], note: false }));
    k.drag("now", ax.x, ax.y, ax.w, ax.h, (px) => ax.xAt(px));
  }
  // Last, on a patch of page colour, so the pointer's line never runs through them.
  for (const [id, tau] of Object.entries(trained)) k.text(`train:${id}:label`, ax.px(tau) + 5, ax.py(id === "start" ? 0.9 : 0.4), k.t(id), { class: "say", tone: "muted", halo: true });
  return ax.y + ax.h + 40;
}
