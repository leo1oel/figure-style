function draw(k) {
  const n = (id, at, o) => ({ at, title: k.t(id), body: k.t(id + "2"), ...o });
  const head = k.paper ? 17 : 30, least = head + 5 * (k.paper ? 16 : 18) + 6, five = { top: true, h: least };
  const f = k.flow("clip", 0, 4, k.W, {
    // The two paths run down side by side, so the five bars of each step stand in a box wide enough for them.
    down: true, gapY: k.paper ? 14 : 18, trace: true,
    nodes: { photo: n("photo", [0, 0]), cap: n("cap", [0, 1]), vit: n("vit", [1, 0], { fill: "s1" }), txt: n("txt", [1, 1], { fill: "s1" }), sim: { at: [2, 0], title: k.t("sim"), ...five }, out: { at: [2, 1], title: k.t("out"), ...five } },
    links: [{ from: "photo", to: "vit" }, { from: "cap", to: "txt" }, { from: "vit", to: "sim" }, { from: "txt", to: "sim" }, { from: "sim", to: "out" }],
  });

  // The five captions' cosines, and what the softmax at the learned temperature makes of them.
  const { degrees, tau, names } = k.data, cos = degrees.map((d) => Math.cos((d * Math.PI) / 180)), e = cos.map((c) => Math.exp((c - Math.max(...cos)) / tau)), sum = e.reduce((a, b) => a + b);
  const scores = { sim: [cos, 0.3, (v) => v.toFixed(2)], out: [e.map((v) => v / sum), 1, (v) => (v < 0.001 ? "<0.1%" : (v * 100).toFixed(1) + "%")] };
  // A caption pointed at in either box is lit in both.
  const caption = k.pointer?.hit?.startsWith("caption:") ? +k.pointer.hit.slice(8) : null;
  const pad = k.paper ? 8 : 12, label = Math.max(...names.map((s) => k.measure(s, "say"))) + 8, number = k.measure("98.5%") + 8, bar = k.paper ? 7 : 11;
  for (const [id, [values, most, say]] of Object.entries(scores)) {
    const b = f.box[id], x = b.x + pad + label, room = b.w - 2 * pad - label - number, row = (b.h - head - 6) / 5;
    k.plot(x, b.y + head, room, 5 * row, { name: k.t(id), w: b.w - 2 * pad, h: 5 * row });
    values.forEach((v, i) => {
      const y = b.y + head + i * row, data = { kind: "value", name: names[i], value: say(v) };
      k.text(`score:${id}:${i}:name`, x - 8, y + row * 0.5 + (k.paper ? 3.2 : 4.2), names[i], { class: "say", tone: i ? "muted" : "key", anchor: "end", data });
      k.rect(`score:${id}:${i}`, x, y + row * 0.5 - bar / 2, Math.max(1, (v / most) * room), bar, { fill: i ? "s2" : "s4", rx: 1.5, data });
      k.text(`score:${id}:${i}:value`, b.x + b.w - pad, y + row * 0.5 + (k.paper ? 3.2 : 4.2), say(v), { tone: i ? "muted" : "key", anchor: "end", data });
      k.hit(`caption:${i}`, b.x, y, b.w, row);
      k.hush(`score:${id}:${i}`, [`score:${id}:${i}`], (f.lit && !f.lit.has(id)) || (caption != null && caption !== i));
    });
  }

  // Both paths run side by side for two steps, then the answer comes out.
  const step = (k.time / 5) * 3, dot = (id, t) => t > 0 && t < 1 && k.circle(`pulse:${id}`, ...f.link[id].at(t), 4, { fill: "accent", note: false });
  for (const [i, ids] of [["photo>vit", "cap>txt"], ["vit>sim", "txt>sim"], ["sim>out"]].entries()) for (const id of ids) dot(id, step - i);
  return 4 + f.h + 6;
}
