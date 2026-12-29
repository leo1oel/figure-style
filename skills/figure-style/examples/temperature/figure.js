const LO = 0.003, HI = 0.1, TONES = ["accent", "s5"], pct = (p) => (p < 0.001 ? "<0.1%" : (p * 100).toFixed(p < 0.0995 ? 1 : 0) + "%");
const softmax = (degrees, tau) => {
  const cos = degrees.map((d) => Math.cos((d * Math.PI) / 180)), e = cos.map((c) => Math.exp((c - Math.max(...cos)) / tau)), z = e.reduce((a, b) => a + b);
  return e.map((x) => x / z);
};

function draw(k) {
  // The web names all five curves, so the grey line has a place for each value; paper has one name for the low three.
  const { degrees, captions, trained } = k.data, names = captions, ends = (k.paper ? [names[0], names[1], k.t("rest")] : names).map((s) => k.measure(s, "say"));
  // What each curve reads stands beside its name, in room kept for it; a narrow page has it under the name.
  const under = k.W < 600, value = k.paper ? 0 : k.measure("<0.1%", "bold") + 7, room = Math.max(...ends.map((w) => w + (under ? 0 : value))) + 10;
  const ax = k.axes("plot", { x: 36, y: 26, w: k.W - 36 - room, h: k.paper ? 110 : 220, xlog: true, xd: [LO, HI], yd: [0, 1], xt: [0.003, 0.01, 0.03, 0.1], yt: [0, 0.5, 1], fy: (v) => v * 100 + "%", xl: k.t("tau"), yl: k.t("prob"), say: pct });
  const taus = Array.from({ length: 81 }, (_, i) => LO * (HI / LO) ** (i / 80)), at = taus.map((t) => softmax(degrees, t));

  for (const [id, tau] of Object.entries(trained)) k.line(`train:${id}`, ax.px(tau), ax.y, ax.px(tau), ax.y + ax.h, { line: "ref", stroke: "muted" });
  names.forEach((name, i) => k.curve(`caption:${i}`, ax, taus.map((t, j) => [t, at[j][i]]), { name, stroke: TONES[i] || "s3" }));
  const end = at.at(-1);
  // At rest the values are those at the slider's temperature.
  const read = softmax(degrees, k.value), gap = under && !k.paper ? 34 : undefined, named = (id, text, tone, i) => {
    // The three low curves end near the axis, so their names are started high enough to push apart within the chart.
    const y = ax.py(end[i]);
    return { id, y: k.paper ? y : Math.min(y, ax.y + ax.h - (gap ? 17 : 0) - (names.length - 1 - i) * (gap ?? 18)), text, tone, value: k.paper ? null : pct(read[i]) };
  };
  const list = k.paper ? [named(0, names[0], "key", 0), named(1, names[1], undefined, 1), named("rest", k.t("rest"), "muted", 3)] : names.map((s, i) => named(i, s, i === 0 ? "key" : i === 1 ? undefined : "muted", i));
  k.ends("name", ax.x + ax.w + 7, list, { class: "say", under: under && !k.paper, gap });
  // The photo sits in the empty corner under the first curve, small.
  if (!k.paper) k.image("photo", "cat", ax.x + 14, ax.y + ax.h - 78, 54, 54);

  // Last, on a patch of page colour, so the pointer's line never runs through them.
  for (const [id, tau] of Object.entries(trained)) k.text(`train:${id}:label`, ax.px(tau) + 5, ax.py(id === "start" ? 0.9 : 0.4), k.t(id), { class: "say", tone: "muted", halo: true });
  return ax.y + ax.h + 40;
}
