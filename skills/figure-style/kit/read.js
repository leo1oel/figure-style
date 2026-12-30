// The reading of a chart: a dot with a rim of page colour on each curve at the pointer's x, that x under the axis and each
// curve's value beside its name. Where every x has a value a grey line stands at the pointer too; where the x goes only
// from stop to stop it would have nothing to tell between them, and a cloud of points has a value only at its points.
// The marks are made once for a drawing and then only moved, inside the pointer's own event, because a spring, a frame's
// wait or a redraw each show as the reading trailing the hand.

// In screen pixels from a measured point's x: within HOLD of it the line stands on the point, from FREE on it is under the
// pointer, and between the two it covers the way evenly, so every x is still reached.
const HOLD = 5, FREE = 10;
// The reading dot's radius: that of a curve's own dots, and larger once it stands on a measured point.
const BETWEEN_R = 2.8, ON_R = 3.5;
// A reading dot and a drawn one this near, in units of the drawing, are at one place: a curve drawn by hand is measured
// along its path, so its height is a little off the point it runs through.
const SAME = 1.5;
// A larger circle is an area or a ring around something, not a point, and a reading dot its size would hide the chart.
const LARGEST = 8;
// A line and the dots on it take a strength of their colour that a circle figure.js drew itself does not.
const hue = (css) => css.replaceAll("-line)", ")");
const inkOf = (n) => hue(n.style.fill && !["none", "var(--paper)"].includes(n.style.fill) ? n.style.fill : n.style.stroke);
// How near the pointer has to be to a point of a cloud to take it, in units of the drawing.
const REACH = 8;

// The numbers a chart can tell apart on screen are all it says: `step` is what one unit of the drawing is worth.
const told = (v, step) => +v.toFixed(Math.min(8, Math.max(0, step > 0 ? Math.ceil(-Math.log10(step)) : 2)));
// A tick's format often scales the number, which brings back the float noise rounding took out.
const spoken = (v, format) => String((format || String)(v)).replace(/\d+\.\d{6,}/g, (n) => String(+(+n).toFixed(4))).replace(/^-/, "−");

// The height of a line through [x, y] vertices at x, or null where it has none.
function heightOf(runs, x) {
  for (const run of runs) for (let i = 1; i < run.length; i++) {
    const [x1, y1] = run[i - 1], [x2, y2] = run[i];
    if (x >= x1 - 0.01 && x <= x2 + 0.01) return x2 - x1 < 1e-6 ? y2 : y1 + ((y2 - y1) * (Math.min(x2, Math.max(x1, x)) - x1)) / (x2 - x1);
  }
  return null;
}

// A path figure.js drew by hand, as runs of vertices; null where it goes back on itself and so gives no one height at an x.
function runsAlong(path) {
  const probe = path.ownerSVGElement.appendChild(document.createElementNS(NS, "path")), runs = [];
  for (const part of path.getAttribute("d").match(/M[^M]*/g) || []) {
    probe.setAttribute("d", part);
    const long = probe.getTotalLength(), steps = Math.max(1, Math.ceil(long)), run = [];
    for (let i = 0; i <= steps; i++) { const p = probe.getPointAtLength((long * i) / steps); run.push([p.x, p.y]); }
    if (/[m]|Z/i.test(part.slice(1)) || run.some((p, i) => i && p[0] < run[i - 1][0] - 0.05)) { runs.length = 0; break; }
    runs.push(run);
  }
  probe.remove();
  return runs.length ? runs : null;
}

const spanOf = (runs) => [runs[0][0][0], runs.at(-1).at(-1)[0]];
const bent = (runs) => runs.some((run) => {
  const [x1, y1] = run[0], [x2, y2] = run.at(-1), long = Math.hypot(x2 - x1, y2 - y1) || 1;
  return run.some(([x, y]) => Math.abs((x2 - x1) * (y1 - y) - (x1 - x) * (y2 - y1)) / long > 2);
});

// Where a mark stands and how far it reaches; only a circle says so in its attributes.
function placeOf(n) {
  if (n.tagName === "circle") return { x: +n.getAttribute("cx"), y: +n.getAttribute("cy"), r: +n.getAttribute("r") };
  const b = n.getBBox();
  return { x: b.x + b.width / 2, y: b.y + b.height / 2, r: b.width / 2 };
}

// A mark drawn with measured: [x, y] is a measured point of the curve it lies on. It is kept apart from the curve's own
// knots, as one marked point must not turn the rest of the curve into values read between measurements.
function markedOf(k) {
  for (const { node, at, key } of k.marked) {
    if (!node.isConnected) continue;
    const fault = (why) => k.faults.push(`${key}: measured ${why}`), [x, y] = at, here = placeOf(node);
    // A triangle's box is off its centre, hence more room than SAME.
    const chart = k.reads.find((c) => c.parent === node.parentNode && Math.hypot(c.px(x) - here.x, c.py(y) - here.y) <= 2);
    if (!chart) { fault("is [x, y] in the data's own terms, where the mark is drawn on a chart of k.axes"); continue; }
    if (chart.unread) continue;
    if (chart.series.some((s) => s.cloud)) { fault("has no place in a chart with a scatter; give the point to k.scatter"); continue; }
    const off = (s) => { const h = heightOf(s.runs, chart.px(x)); return h == null ? Infinity : Math.abs(h - chart.py(y)); };
    const on = chart.series.filter((s) => off(s) <= 2), mine = on.filter((s) => hue(s.paint) === inkOf(node));
    const best = (mine.length ? mine : on).sort((a, b) => off(a) - off(b))[0];
    if (best) (best.marked ??= []).push([x, y]);
    else fault("is for a point on a curve of its chart; points on their own go to k.scatter");
  }
}

// Once figure.js has drawn: curves drawn by hand join the chart they lie in. Two of them that share a place no k.axes
// made have no line to read them by, which is a fault.
function curvesOf(k) {
  const own = [];
  for (const { node, key } of k.loose) {
    if (!node.isConnected) continue;
    const runs = runsAlong(node);
    if (!runs) continue;
    const [from, to] = spanOf(runs), ys = runs.flat().map((p) => p[1]), top = Math.min(...ys), foot = Math.max(...ys);
    const chart = k.reads.find((c) => c.parent === node.parentNode && from >= c.x - 2 && to <= c.x + c.w + 2 && top >= c.y - 2 && foot <= c.y + c.h + 2 && to - from >= 0.3 * c.w);
    if (chart) chart.series.push({ key, id: key.split(":").at(-1), name: key.split(":").at(-1), paint: node.style.stroke, runs, knots: null, step: (chart.yd[1] - chart.yd[0]) / chart.h });
    else if (to - from >= 60 && bent(runs)) own.push({ key, parent: node.parentNode, box: [from, top, to, foot] });
  }
  markedOf(k);
  for (const c of k.reads) if (c.unread && !c.stops && c.series.length > 1 && !c.series.some((s) => s.cloud)) k.faults.push(`chart ${c.key}: read: false is for a chart of one curve; with ${c.series.length} the grey line is how they are compared`);
  for (const [i, a] of own.entries()) {
    const b = own.slice(i + 1).find((b) => b.parent === a.parent && Math.min(a.box[2], b.box[2]) - Math.max(a.box[0], b.box[0]) > 0.5 * Math.min(a.box[2] - a.box[0], b.box[2] - b.box[0]) && Math.min(a.box[3], b.box[3]) > Math.max(a.box[1], b.box[1]));
    if (b) { k.faults.push(`curves ${a.key} and ${b.key} share a chart that nothing reads under the pointer; give them axes with k.axes`); break; }
  }
}

function mountReading(svg) {
  // at: the chart being read and the x on it, in the data's own terms, so a redraw can put the reading back.
  let charts = [], at = null;

  const el = (parent, tag, attrs, before = null) => {
    const n = document.createElementNS(NS, tag);
    for (const a in attrs) n.setAttribute(a, attrs[a]);
    return parent.insertBefore(n, before);
  };
  const xOf = (c, p) => (c.xlog ? c.xd[0] * (c.xd[1] / c.xd[0]) ** ((p - c.x) / c.w) : c.xd[0] + ((c.xd[1] - c.xd[0]) * (p - c.x)) / c.w);
  const yOf = (c, s) => { const t = (c.y + c.h - s) / c.h; return c.ylog ? c.yd[0] * (c.yd[1] / c.yd[0]) ** t : c.yd[0] + (c.yd[1] - c.yd[0]) * t; };

  // Screen pixels to one unit of the drawing: not 1 where a page shows the figure scaled.
  const scale = () => svg.getBoundingClientRect().width / svg.viewBox.baseVal.width || 1;

  // Where the line stands for a pointer at p, and the x there.
  function snap(c, p) {
    const i = c.knots.reduce((m, q, i) => (m < 0 || Math.abs(q.p - p) < Math.abs(c.knots[m].p - p) ? i : m), -1), knot = c.knots[i];
    if (!knot) return [p, xOf(c, p)];
    const s = scale(), side = Math.sign(p - knot.p), d = Math.abs(p - knot.p) * s, next = c.knots[i + side];
    // Points nearer than twice FREE share the way between them, or the hold of one would take in the x beside the other.
    const free = Math.min(FREE, next ? (Math.abs(next.p - knot.p) * s) / 2 : FREE), hold = (free * HOLD) / FREE;
    if (d <= hold) return [knot.p, knot.x];
    const at = d >= free ? p : knot.p + (side * (d - hold) * free) / (free - hold) / s;
    return [at, xOf(c, at)];
  }

  // Names a value can stand beside: what k.ends and k.legend wrote. One that fits curves of several charts is none's.
  function placed(kit) {
    const fits = (place, s) => place.id === s.id || place.id === s.key || place.text === s.name;
    for (const place of kit.places) {
      const whose = kit.reads.flatMap((c) => c.series.filter((s) => fits(place, s)).map((s) => s));
      if (whose.length === 1 && !whose[0].place) whose[0].place = place;
    }
  }

  function build(kit) {
    charts = kit ? kit.reads.filter((c) => c.series.length && !c.unread) : [];
    if (!charts.length) return;
    // In a chart with a cloud only its points are read: whatever else is drawn there gives no value of a point.
    for (const c of charts) if ((c.cloud = c.series.some((s) => s.cloud))) {
      c.series = c.series.filter((s) => s.cloud);
      c.dots = c.series.flatMap((s) => s.cloud.map(([x, y]) => ({ s, x, y, cx: c.px(x), cy: c.py(y) }))).sort((a, b) => a.cx - b.cx || a.cy - b.cy);
    }
    placed(kit);
    // Before this drawing's reading dots join the charts.
    for (const c of charts) {
      const said = kit.marked.map((m) => m.node).filter((n) => n.parentNode === c.parent);
      const circles = [...c.parent.querySelectorAll(":scope > circle:not(.reading)")].filter((n) => !n.fgs?.skip && +n.getAttribute("r") <= LARGEST);
      c.drawn = [...new Set([...circles, ...said])];
    }
    const frame = svg.getBoundingClientRect(), unit = scale();
    const patches = [...svg.querySelectorAll("rect.halo")].map((n) => n.getBoundingClientRect());
    // A value standing at rest gives its place to the one read, so it is not among the words that come back under the line.
    const statics = new Set(charts.flatMap((c) => c.series.map((s) => s.place?.static)));
    for (const c of charts) {
      const b = c.node.getBoundingClientRect();
      // Where the chart stands in the drawing, which a k.group may have moved it in.
      c.off = [(b.left - frame.left) / unit - c.x, (b.top - frame.top) / unit - c.y];
      // The patches under words, in the chart's own coordinates.
      c.patches = patches.map((q) => ({ left: (q.left - frame.left) / unit - c.off[0], right: (q.right - frame.left) / unit - c.off[0], top: (q.top - frame.top) / unit - c.off[1], bottom: (q.bottom - frame.top) / unit - c.off[1] }));
      // The measured places along x, which the line settles on; a chart read at stops or by its points needs none.
      c.knots = c.stops || c.cloud ? [] : c.series.flatMap((s) => [...(s.knots || []), ...(s.marked || [])].map(([x]) => ({ x, p: c.px(x) }))).sort((a, b) => a.p - b.p).filter((q, i, all) => !i || q.p - all[i - 1].p > 0.01);
      // The words the x under the axis may have to stand in for: the axis' own numbers and whatever else is written there.
      c.under = [...c.parent.querySelectorAll("text")].filter((n) => { if (statics.has(n)) return false; const t = n.getBBox(); return t.y < c.y + c.h + 21 && t.y + t.height > c.y + c.h + 4 && t.x < c.x + c.w + 30 && t.x + t.width > c.x - 30; });
      c.line = c.stops || c.cloud ? null : el(c.parent, "line", { class: "reading cursor measure", y1: c.y, y2: c.y + c.h, visibility: "hidden" }, [...c.parent.children].find((n) => n.tagName === "text") ?? null);
      for (const s of c.series) {
        s.ring = el(c.parent, "circle", { class: "reading cursor ring", style: `fill:${s.paint}`, visibility: "hidden" });
        const p = s.place;
        s.value = p ? el(p.parent, "text", { class: "reading", x: p.x, y: p.y, "text-anchor": p.anchor }) : el(c.parent, "text", { class: "reading", y: c.y - 10, "text-anchor": "end" });
        s.mark = p || c.series.filter((q) => !q.place).length < 2 ? null : el(c.parent, "circle", { class: "reading ring", r: 3, cy: c.y - 14, style: `fill:${s.paint}`, visibility: "hidden" });
      }
      c.said = el(c.parent, "text", { class: "reading", y: c.y + c.h + 17, "text-anchor": "middle", style: "fill:var(--key)", "font-weight": 700 });
    }
    const held = at && charts.find((c) => c.key === at.key);
    charts.forEach(rest);
    if (held?.cloud) take(held, held.dots[at.i]);
    else if (held) show(held, held.px(at.x), at.x);
    else at = null;
  }

  function write(s, words, near) {
    setWords(s.value, words);
    s.value.setAttribute("style", `fill:var(${near ? "--muted" : "--key"});font-weight:${near ? 400 : 700}`);
  }

  // Values with no name to stand beside are set from the right above their chart, each after its curve's colour.
  function row(c) {
    let right = c.x + c.w;
    for (const s of [...c.series].reverse()) {
      if (s.place || !s.value.textContent) { s.mark?.setAttribute("visibility", "hidden"); continue; }
      s.value.setAttribute("x", right);
      right -= s.value.getComputedTextLength() + (s.mark ? 8 : 10);
      if (s.mark) { s.mark.setAttribute("cx", right); s.mark.setAttribute("visibility", "visible"); right -= 12; }
    }
  }

  function rest(c) {
    c.line?.setAttribute("visibility", "hidden");
    c.said.textContent = "";
    for (const n of c.under) n.removeAttribute("visibility");
    for (const s of c.series) {
      s.ring.setAttribute("visibility", "hidden");
      s.place?.static?.removeAttribute("visibility");
      // A measured curve reads as its last point while no hand is on it.
      const last = s.knots?.at(-1);
      write(s, last && s.place && !s.place.static ? spoken(+last[1].toPrecision(12), c.say) : "", false);
    }
    row(c);
  }

  // The line stops short of every word's patch it would run through. It is cut by dashes rather than by where it is in the
  // drawing, as a patch may lie before it or after it, in a group of its own.
  function cut(c, p) {
    const over = c.patches.filter((q) => p > q.left - 1 && p < q.right + 1 && q.bottom > c.y && q.top < c.y + c.h).sort((a, b) => a.top - b.top);
    let at = c.y;
    const dashes = [];
    for (const q of over) {
      const from = Math.max(at, q.top), to = Math.min(c.y + c.h, q.bottom);
      if (to <= from) continue;
      dashes.push(from - at, to - from);
      at = to;
    }
    c.line.style.strokeDasharray = dashes.length ? [...dashes, c.y + c.h - at, c.h].join(" ") : "";
  }

  // The x under the axis at p, in place of whatever is written where it comes to stand.
  function under(c, p, words) {
    setWords(c.said, words);
    const half = c.said.getComputedTextLength() / 2, mid = Math.min(Math.max(p, half - c.off[0]), svg.viewBox.baseVal.width - c.off[0] - half);
    c.said.setAttribute("x", mid);
    const a = c.said.getBBox();
    for (const n of c.under) {
      const b = n.getBBox();
      n.setAttribute("visibility", b.x < a.x + a.width + 4 && b.x + b.width + 4 > a.x && b.y < a.y + a.height && b.y + b.height > a.y ? "hidden" : "visible");
    }
  }

  // Under a word's patch a mark is out of sight, and a dot there would lie on the word.
  const covered = (c, x, y, r) => c.patches.some((q) => x + r > q.left && x - r < q.right && y + r > q.top && y - r < q.bottom);
  const apart = (n, x, y) => { const at = placeOf(n); return Math.hypot(at.x - x, at.y - y); };
  const dotsAt = (c, x, y) => c.drawn.filter((n) => apart(n, x, y) <= SAME);
  // The radius at a measured point: as much over the largest dot drawn there as ON_R is over a curve's own.
  const over = (dots) => Math.max(ON_R, ...dots.map((n) => placeOf(n).r + ON_R - BETWEEN_R));
  const ringed = (c, s, x, y, r) => {
    s.ring.setAttribute("r", r);
    s.ring.setAttribute("cx", x);
    s.ring.setAttribute("cy", y);
    s.ring.setAttribute("visibility", covered(c, x, y, Math.max(ON_R, r)) ? "hidden" : "visible");
  };

  // One point of a cloud, or nothing: between the points there is no value to say.
  function take(c, d) {
    rest(c);
    if (!d) return;
    ringed(c, d.s, d.cx, d.cy, over(dotsAt(c, d.cx, d.cy)));
    d.s.place?.static?.setAttribute("visibility", "hidden");
    write(d.s, spoken(+d.y.toPrecision(12), c.say), false);
    row(c);
    under(c, d.cx, spoken(+d.x.toPrecision(12), c.fx));
  }

  // One chart read at p, which is x on its axis.
  function show(c, p, x) {
    const stop = c.stops?.reduce((m, v) => (Math.abs(c.px(v) - p) < Math.abs(c.px(m) - p) ? v : m));
    if (c.stops) { x = stop; p = c.px(stop); }
    if (c.line) {
      c.line.setAttribute("x1", p);
      c.line.setAttribute("x2", p);
      c.line.setAttribute("visibility", "visible");
      cut(c, p);
    }
    // On a measured point the x said is that point's, as its value is.
    let stood = null;
    const real = [];
    for (const s of c.series) {
      const here = (q) => Math.abs(c.px(q[0]) - p) <= 0.01, own = s.knots?.find(here), knot = own ?? s.marked?.find(here), on = !!knot;
      let cx = p, cy = heightOf(s.runs, p);
      // On a measured point the dot is that point's own, which whiskers set side by side move off its x.
      if (on) [stood, cx, cy] = [knot[0], c.px(knot[0]) + (own ? s.shift : 0), c.py(knot[1])];
      s.place?.static?.setAttribute("visibility", "hidden");
      if (cy == null) { s.ring.setAttribute("visibility", "hidden"); write(s, "", false); continue; }
      // A dot of its own colour on a curve drawn by hand is a point of it too, as far as size and order go.
      const dots = dotsAt(c, cx, cy), point = on || (!s.knots && dots.some((n) => inkOf(n) === hue(s.paint))), r = point ? over(dots) : c.stops && !s.knots ? ON_R : BETWEEN_R;
      ringed(c, s, cx, cy, r);
      // Any other dot goes under a drawn point it would cover, as that point is data and this is a place on a line.
      if (point) real.push(s.ring);
      else c.parent.insertBefore(s.ring, c.drawn.find((n) => apart(n, cx, cy) < placeOf(n).r + r) ?? null);
      const near = !!s.knots && !on, v = on ? +knot[1].toPrecision(12) : told(yOf(c, cy), c.ylog ? (yOf(c, cy - 1) - yOf(c, cy)) : s.step);
      write(s, (near ? "≈" : "") + spoken(v, c.say), near);
    }
    for (const ring of real) c.parent.appendChild(ring);
    row(c);
    const step = c.xlog ? (x * Math.log(c.xd[1] / c.xd[0])) / c.w : (c.xd[1] - c.xd[0]) / c.w, words = spoken(c.stops ? x : stood != null ? +stood.toPrecision(12) : told(x, step), c.fx);
    under(c, p, words);
  }

  // Charts with one x axis, such as two panels side by side, are read together.
  const along = (c) => charts.filter((q) => !q.cloud && q.xl === c.xl && q.xlog === c.xlog && String(q.xd) === String(c.xd));
  const within = (c, { x, y }) => { const [l, t] = [c.x + c.off[0], c.y + c.off[1]]; return x >= l - 8 && x <= l + c.w + 8 && y >= t - 10 && y <= t + c.h + 22; };

  function read(c, p, x) {
    at = { key: c.key, x: c.stops ? c.stops.reduce((m, v) => (Math.abs(c.px(v) - p) < Math.abs(c.px(m) - p) ? v : m)) : x };
    const mine = along(c);
    for (const q of charts) if (q === c) show(q, p, x); else if (mine.includes(q)) show(q, q.px(at.x), at.x); else rest(q);
  }
  const clear = () => { if (!at) return; at = null; charts.forEach(rest); };
  function pick(c, i) {
    at = i < 0 ? null : { key: c.key, i };
    for (const q of charts) if (q !== c) rest(q);
    take(c, c.dots[i]);
  }

  return {
    build,
    clear,
    get any() { return charts.length > 0; },
    // Whether the place is on a chart, which is then read there.
    point(seen) {
      const unit = scale(), p = seen && { x: seen.x / unit, y: seen.y / unit };
      const c = p && charts.find((c) => within(c, p));
      if (!c) { clear(); return false; }
      if (c.cloud) {
        // Of points at one place the last is taken.
        let found = -1, near = REACH;
        c.dots.forEach((d, i) => { const far = Math.hypot(d.cx - (p.x - c.off[0]), d.cy - (p.y - c.off[1])); if (far <= near) [found, near] = [i, far]; });
        pick(c, found);
      } else read(c, ...snap(c, Math.min(c.x + c.w, Math.max(c.x, p.x - c.off[0]))));
      return true;
    },
    // Arrow keys: a fortieth of the axis, stopping on a measured point on the way, the next stop, or the next point of a
    // cloud from the low x to the high. The hand's hold on a point would keep a key's step from leaving it.
    step(way) {
      const c = (at && charts.find((q) => q.key === at.key)) || charts[0];
      if (c.cloud) return pick(c, at ? Math.min(c.dots.length - 1, Math.max(0, at.i + way)) : way > 0 ? 0 : c.dots.length - 1);
      if (c.stops) {
        const all = [...c.stops].sort((a, b) => c.px(a) - c.px(b)), i = at ? all.indexOf(at.x) + way : way > 0 ? 0 : all.length - 1, v = all[Math.min(all.length - 1, Math.max(0, i))];
        return read(c, c.px(v), v);
      }
      const from = at ? c.px(at.x) : null, to = at ? Math.min(c.x + c.w, Math.max(c.x, from + (way * c.w) / 40)) : way > 0 ? c.x : c.x + c.w;
      const passed = at ? c.knots.filter((q) => (q.p - from) * way > 0.01 && (to - q.p) * way >= -0.01) : [], knot = way > 0 ? passed[0] : passed.at(-1);
      read(c, knot?.p ?? to, knot?.x ?? xOf(c, to));
    },
    // For check: places where a hand would read each chart, along it or on points of its cloud.
    tries: () => charts.flatMap((c) => [0, 0.25, 0.5, 0.75, 1].map((part) => {
      const d = c.cloud && c.dots[Math.round(part * (c.dots.length - 1))];
      return { x: c.off[0] + (d ? d.cx : c.x + c.w * part), y: c.off[1] + (d ? d.cy : c.y + c.h / 2) };
    })),
  };
}
