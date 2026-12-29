// Centimetres. The hole is at the origin, the box behind it (x < 0), the letter in front.
const DEPTH = 10, F = [[-4, -6], [-1.6, -6], [-1.6, -1], [2.6, -1], [2.6, 1.4], [-1.6, 1.4], [-1.6, 3.6], [4, 3.6], [4, 6], [-4, 6]];
const [TALL, FAR, NEAR] = [12, [4, 6], [-4, -6]];

function draw(k) {
  const d = k.ease("d", k.value), m = DEPTH / d;
  // Every point goes straight through the hole, so both of its sides change sign.
  const flip = ([y, z]) => [-DEPTH + 0.05, -y * m, -z * m];
  const seen = k.scene("scene", { box: [[-10, 31], [-7, 7], [-7, 7]] }, (s) => {
    s.floor(-7, { key: "ground", area: [[-10, 30], [-10, 10]], step: 10 });
    s.prism("letter", F, d, d + 0.8, { axis: "x", fill: "accent", flat: true, line: "sub" });
    s.box("stand", [d - 0.6, -4.4, -7], [2, 3.2, 1], { fill: "s2" });
    s.prism("image", F.map((p) => flip(p).slice(1)), -DEPTH, -DEPTH + 0.05, { axis: "x", fill: "accent", flat: true, edge: false });
    for (const [id, p] of [["far", FAR], ["near", NEAR]]) s.line(`beam:${id}`, [[d, ...p], [0, 0, 0], flip(p)], { stroke: "accent", line: "measure" });
    s.box("box", [-DEPTH, -7, -7], [DEPTH, 14, 14], { glass: true, fill: "s3" });
    s.dot("hole", [0, 0, 0], { r: k.paper ? 1.8 : 2.6 });
    s.label("hole", [0, 0, 0], k.t("hole"), { side: "top" });
    s.dim("size:letter", [d, 4, -6], [d, 4, 6], "12 cm", { off: [0, 2, 0] });
    s.dim("size:image", flip([4, -6]), flip([4, 6]), `${(m * TALL).toFixed(1)} cm`, { off: [0, -1.6, 0], side: "left" });
    s.dim("size:far", [0, -7, -7], [d, -7, -7], `${k.value} cm`, { off: [0, -2, 0], side: "below" });
  });
  if (k.paper || k.W >= 560) facing(k, m);
  light(k, seen, d, flip);
  k.say(k.t("live", { d: k.value, h: ((DEPTH * TALL) / k.value).toFixed(1) }));
  return seen.h + (k.paper ? 4 : 12);
}

// What the reader points at keeps its light: one beam from corner to corner, or the F with its image, without the things they stand among.
function light(k, seen, d, flip) {
  const p = k.pointer, key = p?.key ?? "";
  const off = ([ax, ay], [bx, by]) => {
    const t = Math.max(0, Math.min(1, ((p.x - ax) * (bx - ax) + (p.y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2 || 1)));
    return Math.hypot(p.x - ax - t * (bx - ax), p.y - ay - t * (by - ay));
  };
  let beam = null, near = 9;
  if (p) for (const [id, c] of [["far", FAR], ["near", NEAR]]) {
    const [from, hole, to] = [[d, ...c], [0, 0, 0], flip(c)].map(seen.at), by = Math.min(off(from, hole), off(hole, to));
    if (by < near) [beam, near] = [id, by];
  }
  const shapes = !beam && /^(facing:)?(letter|image)/.test(key);
  k.hush("beam:far", ["beam:far"], beam === "near");
  k.hush("beam:near", ["beam:near"], beam === "far");
  k.hush("rest", ["ground", "stand", "box", "size"], beam != null || shapes);
}

// The empty corner over the table: the F and its image face on, seen from behind the F.
function facing(k, m) {
  const u = k.W / 107, cell = Math.max(11.5 * u, 52), x = k.W - 2 * cell, y = k.paper ? 17 : 21, mid = y + 6 * u;
  k.picture("facing", x, 0, 2 * cell, y + 12 * u, { inset: true });
  [["letter", 1], ["image", -m]].forEach(([id, by], i) => {
    const cx = x + (i + 0.5) * cell;
    k.text(`facing:${id}:name`, cx, y - 8, k.t(id), { class: "say", tone: "muted", anchor: "middle" });
    k.path(`facing:${id}`, "M" + F.map(([a, b]) => `${(cx + a * by * u).toFixed(1)} ${(mid - b * by * u).toFixed(1)}`).join("L") + "Z", { fill: "accent" });
  });
}
