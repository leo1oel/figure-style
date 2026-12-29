// The reading of a chart: a grey line where the pointer is, a dot with a rim of page colour where it crosses each curve,
// that x under the axis and each curve's value beside its name. It is made once for a drawing and then only moved, inside
// the pointer's own event, because a spring, a frame's wait or a redraw each show as the line trailing the hand.

// How near a measured point, in units of the drawing, counts as standing on it and reading what was measured.
const ON_POINT = 5;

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
  for (const c of k.reads) if (c.unread && c.series.length > 1) k.faults.push(`chart ${c.key}: read: false is for a chart of one curve; with ${c.series.length} the grey line is how they are compared`);
  for (const [i, a] of own.entries()) {
    const b = own.slice(i + 1).find((b) => b.parent === a.parent && Math.min(a.box[2], b.box[2]) - Math.max(a.box[0], b.box[0]) > 0.5 * Math.min(a.box[2] - a.box[0], b.box[2] - b.box[0]) && Math.min(a.box[3], b.box[3]) > Math.max(a.box[1], b.box[1]));
    if (b) { k.faults.push(`curves ${a.key} and ${b.key} share a chart that no grey line reads; give them axes with k.axes`); break; }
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
    placed(kit);
    const frame = svg.getBoundingClientRect();
    const patches = [...svg.querySelectorAll("rect.halo")].map((n) => n.getBoundingClientRect());
    // A value standing at rest gives its place to the one read, so it is not among the words that come back under the line.
    const statics = new Set(charts.flatMap((c) => c.series.map((s) => s.place?.static)));
    for (const c of charts) {
      const b = c.node.getBoundingClientRect();
      // Where the chart stands in the drawing, which a k.group may have moved it in.
      c.off = [b.left - frame.left - c.x, b.top - frame.top - c.y];
      // The patches under words, in the chart's own coordinates.
      c.patches = patches.map((q) => ({ left: q.left - frame.left - c.off[0], right: q.right - frame.left - c.off[0], top: q.top - frame.top - c.off[1], bottom: q.bottom - frame.top - c.off[1] }));
      // The words the x under the axis may have to stand in for: the axis' own numbers and whatever else is written there.
      c.under = [...c.parent.querySelectorAll("text")].filter((n) => { if (statics.has(n)) return false; const t = n.getBBox(); return t.y < c.y + c.h + 21 && t.y + t.height > c.y + c.h + 4 && t.x < c.x + c.w + 30 && t.x + t.width > c.x - 30; });
      c.line = el(c.parent, "line", { class: "reading cursor measure", y1: c.y, y2: c.y + c.h, visibility: "hidden" }, [...c.parent.children].find((n) => n.tagName === "text") ?? null);
      for (const s of c.series) {
        s.ring = el(c.parent, "circle", { class: "reading cursor ring", r: 3.5, style: `fill:${s.paint}`, visibility: "hidden" });
        const p = s.place;
        s.value = p ? el(p.parent, "text", { class: "reading", x: p.x, y: p.y, "text-anchor": p.anchor }) : el(c.parent, "text", { class: "reading", y: c.y - 10, "text-anchor": "end" });
        s.mark = p || c.series.filter((q) => !q.place).length < 2 ? null : el(c.parent, "circle", { class: "reading ring", r: 3, cy: c.y - 14, style: `fill:${s.paint}`, visibility: "hidden" });
      }
      c.said = el(c.parent, "text", { class: "reading", y: c.y + c.h + 17, "text-anchor": "middle", style: "fill:var(--key)", "font-weight": 700 });
    }
    const held = at && charts.find((c) => c.key === at.key);
    charts.forEach(rest);
    if (held) show(held, held.px(at.x), at.x);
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
    c.line.setAttribute("visibility", "hidden");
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

  // One chart's line at p, which is x on its axis.
  function show(c, p, x) {
    const stop = c.stops?.reduce((m, v) => (Math.abs(c.px(v) - p) < Math.abs(c.px(m) - p) ? v : m));
    if (c.stops) { x = stop; p = c.px(stop); }
    c.line.setAttribute("x1", p);
    c.line.setAttribute("x2", p);
    c.line.setAttribute("visibility", "visible");
    cut(c, p);
    // On a measured point the x said is that point's, as its value is.
    let stood = null;
    for (const s of c.series) {
      const knot = s.knots?.reduce((m, q) => (!m || Math.abs(c.px(q[0]) - p) < Math.abs(c.px(m[0]) - p) ? q : m), null), on = knot && Math.abs(c.px(knot[0]) - p) <= ON_POINT;
      let cx = p, cy = heightOf(s.runs, p);
      if (on && (stood == null || Math.abs(c.px(knot[0]) - p) < Math.abs(c.px(stood) - p))) stood = knot[0];
      // Whiskers set side by side move a curve off its x, so at its ends it may stop just short of its own point.
      if (cy == null && on) [cx, cy] = [c.px(knot[0]) + s.shift, c.py(knot[1])];
      // Under a word's patch the curve is out of sight, and a dot there would lie on the word.
      const covered = cy == null || c.patches.some((q) => cx + 3.5 > q.left && cx - 3.5 < q.right && cy + 3.5 > q.top && cy - 3.5 < q.bottom);
      s.ring.setAttribute("visibility", covered ? "hidden" : "visible");
      s.place?.static?.setAttribute("visibility", "hidden");
      if (cy == null) { write(s, "", false); continue; }
      s.ring.setAttribute("cx", cx);
      s.ring.setAttribute("cy", cy);
      const near = !!s.knots && !on, v = on ? +knot[1].toPrecision(12) : told(yOf(c, cy), c.ylog ? (yOf(c, cy - 1) - yOf(c, cy)) : s.step);
      write(s, (near ? "≈" : "") + spoken(v, c.say), near);
    }
    row(c);
    const step = c.xlog ? (x * Math.log(c.xd[1] / c.xd[0])) / c.w : (c.xd[1] - c.xd[0]) / c.w, words = spoken(c.stops ? x : stood != null ? +stood.toPrecision(12) : told(x, step), c.fx);
    setWords(c.said, words);
    const half = c.said.getComputedTextLength() / 2, mid = Math.min(Math.max(p, half - c.off[0]), svg.viewBox.baseVal.width - c.off[0] - half);
    c.said.setAttribute("x", mid);
    const a = c.said.getBBox();
    for (const n of c.under) {
      const b = n.getBBox();
      n.setAttribute("visibility", b.x < a.x + a.width + 4 && b.x + b.width + 4 > a.x && b.y < a.y + a.height && b.y + b.height > a.y ? "hidden" : "visible");
    }
  }

  // Charts with one x axis, such as two panels side by side, are read together.
  const along = (c) => charts.filter((q) => q.xl === c.xl && q.xlog === c.xlog && String(q.xd) === String(c.xd));
  const within = (c, { x, y }) => { const [l, t] = [c.x + c.off[0], c.y + c.off[1]]; return x >= l - 8 && x <= l + c.w + 8 && y >= t - 10 && y <= t + c.h + 22; };

  function read(c, p, x = xOf(c, p)) {
    at = { key: c.key, x: c.stops ? c.stops.reduce((m, v) => (Math.abs(c.px(v) - p) < Math.abs(c.px(m) - p) ? v : m)) : x };
    const mine = along(c);
    for (const q of charts) if (q === c) show(q, p, x); else if (mine.includes(q)) show(q, q.px(at.x), at.x); else rest(q);
  }
  const clear = () => { if (!at) return; at = null; charts.forEach(rest); };

  return {
    build,
    clear,
    get any() { return charts.length > 0; },
    // Whether the place is on a chart, which is then read there.
    point(p) {
      const c = p && charts.find((c) => within(c, p));
      if (!c) { clear(); return false; }
      read(c, Math.min(c.x + c.w, Math.max(c.x, p.x - c.off[0])));
      return true;
    },
    // Arrow keys: a fortieth of the axis, or the next category.
    step(way) {
      const c = (at && charts.find((q) => q.key === at.key)) || charts[0];
      if (c.stops) {
        const all = [...c.stops].sort((a, b) => c.px(a) - c.px(b)), i = at ? all.indexOf(at.x) + way : way > 0 ? 0 : all.length - 1, v = all[Math.min(all.length - 1, Math.max(0, i))];
        return read(c, c.px(v), v);
      }
      read(c, at ? Math.min(c.x + c.w, Math.max(c.x, c.px(at.x) + (way * c.w) / 40)) : way > 0 ? c.x : c.x + c.w);
    },
    // For check: each chart with how many curves it holds, and a place on it that is `part` of the way along.
    charts: () => charts.map((c) => ({ name: c.key, curves: c.series.length, box: [c.x + c.off[0], c.y + c.off[1], c.x + c.off[0] + c.w, c.y + c.off[1] + c.h] })),
  };
}
