// A photo is cut into 28-pixel cells and every cell is one token, read row by row.
const CELL = 28, ZOOM = 0.2;

function draw(k) {
  const n = k.value / CELL;
  return k.paper ? column(k, n) : page(k, n);
}

function page(k, n) {
  const wide = k.W >= 560, W = k.W;
  const P = Math.round(W * (wide ? 0.375 : 0.66));
  const S = wide ? Math.round(W * 0.2) : W - P - 8, lx = wide ? P + 32 : P + 8;
  const seq = wide ? { x: P + 32, y: S + 14, w: W - P - 32, pitch: W * 0.012, sq: W * 0.012 - 1.2 } : { x: 0, y: P + 108, w: W, pitch: 5.2, sq: 4.2 };
  const across = Math.floor(seq.w / seq.pitch), rows = Math.ceil((n * n) / across);
  const side = n * CELL, step = P / n;

  // What the pointer is on: a place in the photo, or a token square.
  const p = k.pointer;
  let i = null, at = k.data.clock;
  if (p && p.x >= 0 && p.x < P && p.y >= 0 && p.y < P) { at = [p.x / P, p.y / P]; i = Math.floor(at[1] * n) * n + Math.floor(at[0] * n); }
  else if (p?.hit?.startsWith("token:")) { const t = +p.hit.slice(6); if (t < n * n) { i = t; at = [((t % n) + 0.5) / n, (Math.floor(t / n) + 0.5) / n]; } }
  const chosen = i ?? Math.floor(k.data.clock[1] * n) * n + Math.floor(k.data.clock[0] * n), c = chosen % n, r = Math.floor(chosen / n);
  const [ax, ay] = at.map((v, j) => k.ease("lens" + j, Math.min(1 - ZOOM, Math.max(0, v - ZOOM / 2))));

  k.image("photo", "station", 0, 0, P, P, { pixels: [side, side] });
  k.cuts("cut", 0, 0, P, P, n, n);
  k.hit("photo", 0, 0, P, P);
  k.image("zoom", "station", lx, 0, S, S, { pixels: [side, side], crop: [ax, ay, ZOOM, ZOOM] });
  k.rect("region", ax * P, ay * P, P * ZOOM, P * ZOOM, { stroke: "paper", rx: 1.5, note: false });
  const rx = (ax + ZOOM) * P, ry = ay * P, meet = (y, to) => y + ((to - y) * (P - rx)) / (lx - rx || 1);
  k.path("lead", `M${P} ${meet(ry, 0).toFixed(1)}L${lx} 0M${P} ${meet(ry + ZOOM * P, S).toFixed(1)}L${lx} ${S}`, { line: "sub", note: false });
  k.rect("here:photo", c * step, r * step, step, step, { stroke: "accent", rx: 1, note: false });
  const m = S / ZOOM, cx = (c / n - ax) * m, cy = (r / n - ay) * m, cw = m / n;
  // Only the part of the frame that falls inside the enlargement.
  const x0 = Math.max(0, cx), y0 = Math.max(0, cy), x1 = Math.min(S, cx + cw), y1 = Math.min(S, cy + cw);
  if (x1 > x0 && y1 > y0) k.rect("here:zoom", lx + x0, y0, x1 - x0, y1 - y0, { stroke: "accent", rx: 1, note: false });

  const tx = wide ? lx + S + 18 : 0, ty = wide ? 14 : P + 24;
  if (wide) {
    k.text("note:what", tx, ty, k.t(i == null ? "saw" : "sawHere"), { class: "say", tone: "muted" });
    k.text("note:which", tx, ty + 22, k.t("which", { i: chosen + 1 }), { class: "say", tone: "key" });
    k.text("note:cell", tx, ty + 42, k.t("cell"), { class: "say", tone: "muted" });
  } else {
    k.text("note:which", tx, ty, k.t("which", { i: chosen + 1 }), { class: "say", tone: "key" });
    k.text("note:cell", tx, ty + 19, k.t("cell"), { class: "say", tone: "muted" });
  }

  const cx0 = wide ? tx : 0, cy0 = wide ? S - 2 : seq.y - 12, total = String(n * n);
  k.text("count:n", cx0, cy0, total, { class: "big", tone: "key" });
  k.text("count:unit", cx0 + k.measure(total, "big") + 8, cy0, k.t("count"), { class: "say", tone: "muted" });
  const colours = k.sample("station", n, n);
  k.squares("token", seq.x, seq.y, { n: n * n, cols: across, size: seq.sq, pitch: seq.pitch, fill: (j) => colours[j] });
  const [sx, sy] = [seq.x + (chosen % across) * seq.pitch, seq.y + Math.floor(chosen / across) * seq.pitch];
  k.rect("here:token", sx - 1.5, sy - 1.5, seq.sq + 3, seq.sq + 3, { stroke: "accent", rx: 1.5, note: false });

  // The question follows the photo in the model's input.
  const qy = seq.y + rows * seq.pitch + 8;
  const label = k.t("question", { n: k.data.question.length });
  k.text("question:title", seq.x, qy + 12.5, label, { class: "say", tone: "muted" });
  let x = seq.x + k.measure(label, "say") + 10;
  k.data.question.forEach((t, j) => {
    const w = 10 + k.measure(t);
    k.rect(`question:${j}:box`, x, qy, w, 18, { line: "sub", stroke: "ink", rx: 3.5 });
    k.text(`question:${j}`, x + w / 2, qy + 13, t, { anchor: "middle" });
    x += w + 3;
  });

  const times = (n * n) / 64;
  k.say(k.t("line", { side, n, total: n * n }) + (n === 8 ? k.t("end") : k.t("times", { times: +times.toFixed(times < 1 ? 2 : 1) })));
  return Math.max(qy + 20, P);
}

// On paper each size stands in its own column: the photo, the clock at that size, one square per token.
function column(k, n) {
  const W = k.W, side = n * CELL, [cx, cy, cw, ch] = k.data.crop;
  k.image("photo", "station", 0, 0, W, W, { pixels: [side, side] });
  k.cuts("cut", 0, 0, W, W, n, n);
  const zh = (W * ch) / cw, y1 = W + 5;
  k.image("zoom", "station", 0, y1, W, zh, { pixels: [side, side], crop: k.data.crop });
  const y2 = y1 + zh + 13, total = String(n * n);
  k.text("count:n", 0, y2, total, { tone: "key" });
  k.text("count:unit", k.measure(total) + 6, y2, k.t("count"), { tone: "muted" });
  const colours = k.sample("station", n, n), cols = Math.max(24, Math.round(W / 4.1)), pitch = W / cols;
  return y2 + 5 + k.squares("token", 0, y2 + 5, { n: n * n, cols, size: pitch - 0.6, pitch, fill: (j) => colours[j] });
}
