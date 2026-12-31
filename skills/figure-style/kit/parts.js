// Parts built from the marks. parts.md is their reference; keep the two in step.
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const fixed = (v) => +v.toFixed(2);

// Readers take a thicker or another-coloured arrow for another kind of thing, so a kind, which is the key's family unless o.kind names it, has one look, and all kinds one thickness.
function sameArrow(k, key, { line = "measure", stroke = "ink", dashed = false, head = null, kind = key.split(":")[0] }, run) {
  const me = { key, kind, line, head, look: `${stroke === "c1" ? "accent" : stroke}${dashed ? ", dashed" : ""}` }, thick = k.arrows.find((a) => a.line !== line || a.head !== head), other = k.arrows.find((a) => a.kind === kind && a.look !== me.look);
  if (thick) k.faults.push(`arrow ${key}: it is not as thick as ${thick.key}, or its head is not as large; every arrow of a figure has one thickness and one head`);
  else if (other) k.faults.push(`arrow ${key}: it is drawn in ${me.look} and ${other.key}, of the same kind "${kind}", in ${other.look}; give both one look, or name what sets them apart with kind: "…"`);
  // Its head hides the first dash, so a dashed line needs two more behind it to be seen as one.
  const least = k.paper ? 12 : 15;
  if (dashed && run < least) k.faults.push(`arrow ${key}: only ${Math.round(run)} units of its dashed line run up to its head, which shows as a stub; give it ${least} or more, or make it solid`);
  k.arrows.push(me);
  return me;
}

// An arrow a few degrees off level or upright is read as a slip, not as a direction.
const TILT = Math.tan((5 * Math.PI) / 180);
const tilted = (dx, dy) => {
  const [along, off, way] = Math.abs(dx) >= Math.abs(dy) ? [Math.abs(dx), Math.abs(dy), "level"] : [Math.abs(dy), Math.abs(dx), "upright"];
  return off > 0.3 && off < along * TILT ? { way, off } : null;
};

// Arrows that part from one thing, or come together at one, mirror each other. A fan that nearly does is off centre.
function unevenFans(arrows) {
  const fans = new Map(), out = [];
  for (const a of arrows) if (a.ends) {
    const at = `${a.kind} ${Math.round(a.ends[0])} ${Math.round(a.ends[2])}`;
    fans.set(at, [...(fans.get(at) ?? []), a]);
  }
  for (const fan of fans.values()) {
    const rise = fan.map((a) => a.ends[3] - a.ends[1]).sort((p, q) => p - q), spread = (i) => Math.max(...fan.map((a) => a.ends[i])) - Math.min(...fan.map((a) => a.ends[i]));
    if (fan.length < 2 || Math.abs(spread(3) - spread(1)) < 4) continue;
    // Half the difference of a pair is how far the single end stands from where it would mirror them.
    const off = Math.max(...rise.map((v, i) => Math.abs(v + rise[rise.length - 1 - i]))) / 2;
    if (off > 0.3 && off < 5) out.push(`arrows ${fan.map((a) => a.key).join(", ")}: they spread from one place and are ${fixed(off)} units off mirroring each other; centre the single end on the middle of the other ends`);
  }
  return out;
}

function addParts(k) {
  const small = k.paper ? 9.4 : 11;

  k.axes = (key, o) => {
    const [a, b] = o.xd, [c, d] = o.yd, { x, y, w } = o, h = o.h ?? (w * (d - c)) / (b - a), u = (v) => (o.xlog ? Math.log(v) : v), q = (v) => (o.ylog ? Math.log(v) : v);
    const px = (v) => x + ((u(v) - u(a)) / (u(b) - u(a))) * w, py = (v) => y + h - ((q(v) - q(c)) / (q(d) - q(c))) * h;
    const tick = (axis, value) => ({ kind: "tick", axis, of: (axis === "x" ? o.xl || o.xu : o.yl) || axis, value });
    k.picture(key, x, y, w, h, o);
    const plot = k.plot(x, y, w, h, o.h == null ? null : { name: key, w, h, inset: o.inset });
    for (const v of o.yt || []) {
      if (v !== c && o.grid !== false) k.line(`${key}:gy${v}`, x, py(v), x + w, py(v), { line: "dots", stroke: "faint", note: false });
      k.text(`${key}:y${v}`, x - 7, py(v) + 4, (o.fy || String)(v), { anchor: "end", tone: "muted", data: tick("y", v) });
    }
    for (const v of o.xt || []) {
      k.line(`${key}:tx${v}`, px(v), y + h, px(v), y + h + 4, { line: "measure", data: tick("x", v) });
      k.text(`${key}:x${v}`, px(v), y + h + 17, (o.fx || String)(v), { anchor: "middle", tone: "muted", data: tick("x", v) });
    }
    // Under the numbers of the y axis there is room for a short word, which saves a line under the chart.
    if (o.xu) k.text(`${key}:xu`, px(o.xt[0]) - k.measure((o.fx || String)(o.xt[0])) / 2 - (k.paper ? 4 : 6), y + h + 17, o.xu, { anchor: "end", class: "say", tone: "muted" });
    k.line(`${key}:base`, x, y + h, x + w, y + h, { line: "measure", note: false });
    if (Math.min(c, d) < 0 && Math.max(c, d) > 0) k.line(`${key}:zero`, x, py(0), x + w, py(0), { line: "sub", stroke: "ink", note: false });
    if (o.xl) k.text(`${key}:xl`, x + w, y + h + 32, o.xl, { anchor: "end", class: "say", tone: "muted" });
    if (o.yl) k.text(`${key}:yl`, x, y - 10, o.yl, { class: "say", tone: "muted" });
    const back = (t, lo, hi, log) => (log ? lo * (hi / lo) ** t : lo + (hi - lo) * t);
    // An axis whose ticks are all names, not numbers, is of categories: the reading steps from one to the next.
    const named = o.fx && o.xt?.length && o.xt.every((v) => /^\D+$/.test(o.fx(v)));
    const chart = { key: key + k.suffix, node: plot, parent: plot.parentNode, x, y, w, h, px, py, xd: o.xd, yd: o.yd, xlog: !!o.xlog, ylog: !!o.ylog, xl: o.xl || o.xu, unread: o.read === false, fx: o.fx, say: o.say || o.fy, stops: o.stops || (named ? o.xt : null), series: [] };
    k.reads.push(chart);
    return { chart, px, py, x, y, w, h, xlog: o.xlog, xl: o.xl, yl: o.yl, xAt: (s) => back(clamp((s - x) / w, 0, 1), a, b, o.xlog), yAt: (s) => back(clamp((y + h - s) / h, 0, 1), c, d, o.ylog) };
  };

  // A segment is [x1, y1, x2, y2] on screen, left to right. onto: the stretch of x over which one lies on another, or null.
  const segments = (ax, points, shift) => points.flatMap((p, i) => (p && points[i + 1] ? [[ax.px(p[0]) + shift, ax.py(p[1]), ax.px(points[i + 1][0]) + shift, ax.py(points[i + 1][1])]] : []));
  const heightAt = ([x1, y1, x2, y2], x) => y1 + ((y2 - y1) * (x - x1)) / (x2 - x1 || 1);
  const onto = (a, b) => {
    const from = Math.max(a[0], b[0]), to = Math.min(a[2], b[2]), level = (b[2] - b[0]) / (Math.hypot(b[2] - b[0], b[3] - b[1]) || 1);
    return to - from > 4 && [from, to].every((x) => Math.abs(heightAt(a, x) - heightAt(b, x)) * level < 1) ? [from, to] : null;
  };
  // What a curve covers of the page at x: its band where it has one, else its line.
  const cover = ({ edges }, x) => {
    const s = edges.find(([low]) => low[0] <= x && x <= low[2]);
    return s && [heightAt(s[1], x), heightAt(s[0], x)];
  };
  // Two curves of which one carries a band that the other runs through, over more than a tenth of the way they go together.
  const covered = (a, b) => {
    const ends = [a, b].map(({ edges }) => [edges[0]?.[0][0], edges.at(-1)?.[0][2]]), from = Math.max(ends[0][0], ends[1][0]), to = Math.min(ends[0][1], ends[1][1]);
    let both = 0, all = 0;
    for (let x = from + 2; x < to; x += 4) {
      const [p, q] = [cover(a, x), cover(b, x)];
      if (!p || !q) continue;
      all++;
      if (Math.min(p[1], q[1]) - Math.max(p[0], q[0]) > -0.6) both++;
    }
    return both > all / 10;
  };
  // set: what k.series has worked out for this curve among the others: {d, shift, r, ring}.
  const curve = (key, ax, points, o, set) => {
    const { ci, band, dots, ...mark } = o, bare = ci ? points.findIndex((p, i) => p && !ci[i]) : -1, tone = o.stroke || "ink", line = o.line || "main", shift = set?.shift || 0, r = set?.r ?? (k.paper ? 2 : 2.8), of = o.name ?? key;
    if (bare >= 0) throw new Error(`curve ${key}: ci has nothing for the point at ${points[bare][0]}; give [lo, hi] for every point, or null for the point too`);
    // A dot read on a line that is not there shows a value nobody measured. At stops, dots alone are read where they are.
    if (line !== "ref" && (o.opacity === 0 || o.stroke === "none") && !(dots && ax.chart?.stops)) k.faults.push(`curve ${key}: it is not drawn, so what is read on it, such as an average, is no point of the data; draw the curve, or give the points to k.scatter`);
    if (line !== "ref") {
      const lines = segments(ax, points, shift), side = (n) => (ci && band ? segments(ax, points.map((p, i) => p && [p[0], ci[i][n]]), 0) : lines);
      const me = { key, tone, line, dashed: !!o.dashed, lines, band: !!(ci && band), edges: side(0).map((s, i) => [s, side(1)[i]]) };
      const other = k.curves.find((c) => c.tone !== tone && (c.line !== line || c.dashed !== me.dashed)), over = k.curves.find((c) => (c.band || me.band) && covered(c, me));
      if (other) k.faults.push(`curve ${key}: its colour already tells it from ${other.key}, so give both the same line; "ref" is for a level that is only there to compare with`);
      if (over) k.faults.push(`curve ${key}: it and ${over.key} lie on each other's intervals, so neither can be read; draw both with one k.series, which gives every point its own whisker, side by side`);
      if (!set) {
        const hides = k.curves.find((c) => c.lines.some((s) => lines.some((t) => { const at = onto(t, s); return at && at[1] - at[0] > 16; })));
        if (hides) k.faults.push(`curve ${key}: it hides part of ${hides.key}, which has the same values there; draw both with one k.series, which shows both colours`);
      }
      k.curves.push(me);
    }
    // A band breaks where its line does.
    const runs = points.reduce((l, p, i) => { if (!p) l.push([]); else l.at(-1).push(i); return l; }, [[]]).filter((run) => run.length);
    if (ci && band) runs.forEach((run, n) => {
      const edge = (i, side) => `${fixed(ax.px(points[i][0]))} ${fixed(ax.py(ci[i][side]))}`;
      k.path(`${key}:band${n || ""}`, `M${[...run.map((i) => edge(i, 1)), ...run.map((i) => edge(i, 0)).reverse()].join("L")}Z`, { fill: tone, opacity: 0.14, note: false });
    });
    else if (ci) points.forEach((p, i) => p && k.whisker(`${key}:ci${i}`, ax.px(p[0]) + shift, ax.py(ci[i][0]), ax.py(ci[i][1]), { stroke: tone, cap: set?.cap, note: false }));
    // A curve of one point is its dot alone.
    const d = set?.d ?? points.map((p, i) => (p ? `${i && points[i - 1] ? "L" : "M"}${fixed(ax.px(p[0]))} ${fixed(ax.py(p[1]))}` : "")).join(""), path = d.includes("L") && k.path(key, d, mark);
    if (dots) points.forEach((p, i) => {
      if (!p) return;
      const x = ax.px(p[0]) + shift, y = ax.py(p[1]);
      if (set?.ring) k.circle(`${key}:ring${i}`, x, y, r + 1.2, { fill: "paper", note: false });
      k.mark(`${key}:p${i}`, "disc", x, y, r, { tone, data: { kind: "point", series: of, x: p[0], value: p[1], xl: ax.xl } });
    });
    if (line !== "ref" && ax.chart) {
      const runs = points.reduce((l, p) => { if (!p) l.push([]); else l.at(-1).push([ax.px(p[0]) + shift, ax.py(p[1])]); return l; }, [[]]).filter((run) => run.length);
      // Dots, or only a few points, say that these were measured; between them the chart knows nothing.
      const measured = dots || points.length <= 12;
      ax.chart.series.push({ key: key + k.suffix, id: key.split(":").at(-1), name: plainOf(of), paint: paint(tone, "-line"), runs, knots: measured ? points.filter(Boolean) : null, shift, step: (ax.chart.yd[1] - ax.chart.yd[0]) / ax.chart.h });
    }
    // Samples every few units along the drawn line, as [x, y on screen, x, y in data], so a circle can catch a stretch of it.
    const pts = [];
    points.forEach((p, i) => {
      if (!p) return;
      const [a, b] = p, [c, d] = points[i + 1] || p;
      const steps = Math.max(1, Math.ceil(Math.hypot(ax.px(c) - ax.px(a), ax.py(d) - ax.py(b)) / 2));
      for (let j = 0; j < (points[i + 1] ? steps : 1); j++) {
        const t = j / steps, u = ax.xlog ? a * (c / a) ** t : a + (c - a) * t, v = b + (d - b) * t;
        pts.push([ax.px(u) + shift, ax.py(v), u, v]);
      }
    });
    if (path && o.note !== false) path.fgs = { kind: "curve", series: of, xl: ax.xl, yl: ax.yl, pts };
    return path;
  };
  // Separate points, each a result of its own: [{id, points: [[x, y], …], stroke, name}]. Only a point is read, never the space between.
  k.scatter = (key, ax, list, o = {}) => {
    const r = o.r ?? (k.paper ? 1.5 : 2.2);
    for (const { id, points, stroke = "ink", name } of list) {
      const of = plainOf(name ?? id);
      points.forEach(([x, y], i) => k.mark(`${key}:${id}:${i}`, "disc", ax.px(x), ax.py(y), r, { tone: stroke, opacity: o.opacity, data: { kind: "point", series: of, x, value: y, xl: ax.xl } }));
      ax.chart.series.push({ key: `${key}:${id}${k.suffix}`, id: String(id), name: of, paint: paint(stroke, "-line"), cloud: points });
    }
  };
  // o.name is what a note calls the series. o.ci [[lo, hi], …] draws a whisker at every point, or a band with band: true. o.dots marks each point. A null among the points breaks the line.
  k.curve = (key, ax, points, o = {}) => curve(key, ax, points, o);

  // Several curves of one chart, each a colour of its own: [{id, points, ci, stroke, name}], left to right as their whiskers stand at each step.
  // The one in c1, which the sentence is about, is drawn over the others. Where curves have the same values, their colours take turns along the line.
  // Returns shift: {id: how far its points stand from their step}.
  k.series = (key, ax, list, o = {}) => {
    const n = list.length, xs = [...new Set(list.flatMap((c) => c.points.filter(Boolean).map((p) => ax.px(p[0]))))].sort((a, b) => a - b), near = Math.min(...xs.slice(1).map((x, i) => x - xs[i]), Infinity);
    const beside = list.some((c) => c.ci) && n > 1, most = k.paper ? 5.4 : 7, step = beside ? Math.min(most, (0.34 * near) / (n - 1)) : 0, shift = Object.fromEntries(list.map((c, i) => [c.id, fixed((i - (n - 1) / 2) * step)]));
    if (beside && step < 2.5) k.faults.push(`${key}: ${n} whiskers have no room side by side at each step; make the chart wider, or give each curve a chart of its own with k.panels`);
    // A cap's round ends add half a line each, so neighbours keep half a unit between them.
    const small = k.paper ? 0.75 : 1, r = beside ? clamp(0.55 * step, 1.7 * small, 3.2 * small) : undefined, cap = beside ? clamp((step - 1.6) / 2, 0.4, 2.5 * small) : undefined;
    const order = [...list.filter((c) => c.stroke !== "c1"), ...list.filter((c) => c.stroke === "c1")], laid = order.map((c) => segments(ax, c.points, shift[c.id]));
    for (const c of order) if (c.ci) c.points.forEach((p, i) => p && k.whisker(`${key}:${c.id}:ci${i}`, ax.px(p[0]) + shift[c.id], ax.py(c.ci[i][0]), ax.py(c.ci[i][1]), { stroke: c.stroke, cap, opacity: 0.6, note: false }));
    // Turns are counted from the page's edge, not from where a curve joins, so all that share a stretch count alike.
    const turn = k.paper ? 5 : 7;
    order.forEach((c, me) => {
      let d = "", pen = null;
      const go = (s, from, to) => { const start = `${fixed(from)} ${fixed(heightAt(s, from))}`, end = `${fixed(to)} ${fixed(heightAt(s, to))}`; d += `${pen === start ? "" : `M${start}`}L${end}`; pen = end; };
      for (const s of laid[me]) {
        if (s[0] === s[2]) { d += `M${fixed(s[0])} ${fixed(s[1])}L${fixed(s[2])} ${fixed(s[3])}`; pen = null; continue; }
        const shared = laid.map((l, i) => (i === me ? [[s[0], s[2]]] : l.map((t) => onto(s, t)).filter(Boolean))), cuts = [...new Set(shared.flat(2))].sort((a, b) => a - b);
        cuts.slice(1).forEach((to, i) => {
          const from = cuts[i], here = shared.flatMap((l, j) => (l.some(([a, b]) => a <= from && to <= b) ? [j] : [])), rank = here.indexOf(me);
          if (!rank) return go(s, from, to);
          for (let n = Math.floor(from / turn); n * turn < to; n++) if (n % here.length === rank) go(s, Math.max(from, n * turn), Math.min(to, (n + 1) * turn));
        });
      }
      curve(`${key}:${c.id}`, ax, c.points, { stroke: c.stroke, name: c.name ?? c.id, dots: o.dots ?? true }, { d, shift: shift[c.id], r, ring: beside && step > 6 * small });
    });
    return shift;
  };
  // shape: disc, ring, square, diamond, triangle.
  k.mark = (key, shape, x, y, r, o = {}) => {
    const { tone = "ink", ...rest } = o;
    if (shape === "disc" || shape === "ring") return k.circle(key, x, y, r, shape === "ring" ? { fill: "paper", stroke: tone, ...rest } : { fill: tone, point: true, ...rest });
    const p = { square: [[-0.9, -0.9], [0.9, -0.9], [0.9, 0.9], [-0.9, 0.9]], diamond: [[0, -1.3], [1.3, 0], [0, 1.3], [-1.3, 0]], triangle: [[0, -1.25], [1.15, 0.85], [-1.15, 0.85]] }[shape];
    return k.path(key, "M" + p.map(([a, b]) => `${fixed(x + a * r)} ${fixed(y + b * r)}`).join("L") + "Z", { fill: tone, point: true, ...rest });
  };
  // Names at the end of curves, pushed apart so none overlap. list: [{id, y, text, tone}]; anchor: "end" sets them before x.
  k.ends = (key, x, list, o = {}) => {
    const gap = o.gap || Math.ceil((k.paper || !o.class ? small : 12.5) * 1.5), rows = list.map(({ id, y, text, tone, hit, value }) => ({ id, text, tone, hit, value, at: y })).sort((a, b) => a.at - b.at);
    for (let n = 0; n < 40; n++) for (let i = 1; i < rows.length; i++) {
      const over = gap - (rows[i].at - rows[i - 1].at);
      if (over > 0.01) { rows[i].at += over / 2; rows[i - 1].at -= over / 2; }
    }
    for (const r of rows) {
      const name = k.text(`${key}:${r.id}`, x, r.at + 4, r.text, { tone: r.tone, class: o.class, anchor: o.anchor, hit: r.hit });
      // check reads which lines are named at their ends, by id or by word, as the reading under the pointer matches them.
      name.setAttribute("data-names", JSON.stringify([String(r.id), plainOf(r.text)]));
      // `under` sets the value on a line of its own, where the page has no room for it beside the name.
      const vx = o.under ? x : o.anchor === "end" ? x - k.measure(r.text, o.class) - 7 : x + k.measure(r.text, o.class) + 7, vy = r.at + (o.under ? 4 + k.leading("say") - 3 : 4), anchor = o.anchor === "end" && !o.under ? "end" : "start";
      const value = r.value != null ? k.text(`${key}:${r.id}:value`, vx, vy, r.value, { anchor, class: "bold", tone: "key", note: false }) : null;
      k.places.push({ id: String(r.id), text: plainOf(r.text), parent: name.parentNode, x: vx, y: vy, anchor, static: value });
    }
  };

  // An interval, from a to b across x (or along y with across: true), with a tiny cap at each end.
  k.whisker = (key, x, a, b, o = {}) => {
    const { across, cap: c = k.paper ? 1.9 : 2.5, ...mark } = o, at = { key, across: !!across, x, c, from: Math.min(a, b), to: Math.max(a, b) }, whose = (w) => w.key.replace(/:ci\d+$/, "");
    const other = k.whiskers.find((w) => w.across === at.across && Math.abs(w.x - x) < w.c + c - 0.05 && Math.max(w.from, at.from) <= Math.min(w.to, at.to));
    if (other && whose(other) !== whose(at)) k.faults.push(`${whose(at)}: its whiskers stand on those of ${whose(other)}, so neither can be read; draw both with one k.series, or set them side by side`);
    else if (other) k.faults.push(`${whose(at)}: its points are too close for a whisker each; draw its interval as a band with band: true`);
    k.whiskers.push(at);
    const d = across ? `M${fixed(a)} ${fixed(x - c)}V${fixed(x + c)}M${fixed(a)} ${fixed(x)}H${fixed(b)}M${fixed(b)} ${fixed(x - c)}V${fixed(x + c)}` : `M${fixed(x - c)} ${fixed(a)}h${fixed(2 * c)}M${fixed(x)} ${fixed(a)}V${fixed(b)}M${fixed(x - c)} ${fixed(b)}h${fixed(2 * c)}`;
    return k.path(key, d, { line: "measure", ...mark });
  };
  // Slanted strokes inside a box, for a part that must be told apart without colour.
  k.hatch = (key, x, y, w, h, o = {}) => {
    const step = o.step || 5;
    let d = "";
    for (let s = step / 2; s < w + h; s += step) {
      const a = Math.min(s, w), b = Math.max(0, s - h);
      if (a > b) d += `M${fixed(x + a)} ${fixed(y + s - a)}L${fixed(x + b)} ${fixed(y + s - b)}`;
    }
    return d && k.path(key, d, { line: "measure", note: false, ...o });
  };
  const head = (key, x, y, angle, o) => {
    const s = o.head || (k.paper ? 5 : 6.5), p = (t) => `${fixed(x - s * Math.cos(angle + t))} ${fixed(y - s * Math.sin(angle + t))}`;
    k.path(`${key}:head`, `M${p(0.42)}L${fixed(x)} ${fixed(y)}L${p(-0.42)}`, { ...o, dashed: false, fade: null, note: false });
  };
  // o.bend bows the line sideways by that many units; o.both puts a head on each end.
  k.arrow = (key, x1, y1, x2, y2, given = {}) => {
    const o = { line: "measure", ...given }, len = Math.hypot(x2 - x1, y2 - y1) || 1;
    const me = sameArrow(k, key, given, len), bend = o.bend || 0, slip = !bend && tilted(x2 - x1, y2 - y1);
    if (!bend) me.ends = [x1, y1, x2, y2];
    if (slip) k.faults.push(`arrow ${key}: its ends are ${fixed(slip.off)} units off ${slip.way}; make it ${slip.way}, or slant it by 5 degrees or more`);
    const cx = (x1 + x2) / 2 - ((y2 - y1) / len) * bend * 2, cy = (y1 + y2) / 2 + ((x2 - x1) / len) * bend * 2;
    const n = k.path(key, bend ? `M${fixed(x1)} ${fixed(y1)}Q${fixed(cx)} ${fixed(cy)} ${fixed(x2)} ${fixed(y2)}` : `M${fixed(x1)} ${fixed(y1)}L${fixed(x2)} ${fixed(y2)}`, o);
    head(key, x2, y2, bend ? Math.atan2(y2 - cy, x2 - cx) : Math.atan2(y2 - y1, x2 - x1), o);
    if (o.both) head(`${key}:0`, x1, y1, bend ? Math.atan2(y1 - cy, x1 - cx) : Math.atan2(y1 - y2, x1 - x2), o);
    return n;
  };
  // A measured distance: a line with end stops and its length in the middle.
  k.dim = (key, x1, y1, x2, y2, label, o = {}) => {
    const a = Math.atan2(y2 - y1, x2 - x1), nx = -Math.sin(a) * 4, ny = Math.cos(a) * 4, stop = (x, y) => `M${fixed(x - nx)} ${fixed(y - ny)}L${fixed(x + nx)} ${fixed(y + ny)}`;
    k.path(key, `${stop(x1, y1)}M${fixed(x1)} ${fixed(y1)}L${fixed(x2)} ${fixed(y2)}${stop(x2, y2)}`, { line: "measure", stroke: o.tone || "ink", data: o.data });
    const upright = Math.abs(x2 - x1) >= Math.abs(y2 - y1);
    k.text(`${key}:label`, (x1 + x2) / 2 + (upright ? 0 : o.side === "left" ? -8 : 8), (y1 + y2) / 2 + (upright ? (o.side === "below" ? 14 : -6) : 4), label, { anchor: upright ? "middle" : o.side === "left" ? "end" : "start", tone: o.tone || "ink", halo: o.halo, data: o.data });
  };
  // A thin lead from a point to words beside it. The words sit on the side they are on.
  k.callout = (key, x, y, tx, ty, str, o = {}) => {
    const left = o.anchor ? o.anchor === "end" : tx < x;
    k.path(`${key}:lead`, `M${fixed(x)} ${fixed(y)}L${fixed(tx + (left ? 5 : -5))} ${fixed(ty)}`, { line: "sub", note: false });
    k.circle(`${key}:dot`, x, y, 1.6, { fill: "ink", note: false });
    return k.wrap(key, tx, ty + 4, o.w || 400, str, { class: o.class || "say", tone: o.tone || "ink", anchor: left ? "end" : "start", hit: o.hit });
  };

  // Running text with pieces marked. parts: a string, or [string | {t, id, fill, tone, bold}]; a piece with an id has its own key and answers the pointer.
  // Returns {h, box: {id: [[x, y, w, h], …]}}, a box for each line a piece is on.
  k.prose = (key, x, y, w, parts, o = {}) => {
    const step = o.leading || (k.paper ? 13.5 : 20), size = k.paper ? 9 : 12, box = {}, rows = [[]], cls = (p) => [o.class ?? "say", p.bold && "bold"].filter(Boolean).join(" ");
    let at = 0;
    const words = [parts].flat().map((q) => (typeof q === "string" ? { t: q } : q)).flatMap((p) => p.t.split("\n").flatMap((line, i) => [...(i ? [{ p, br: true }] : []), ...k.pieces(line).filter(Boolean).map((word) => ({ p, word }))]));
    // What follows a piece with no space between, such as a closing quote, stays on its line.
    const tail = (i) => { const a = words[i], b = words[i + 1]; return b?.word && b.p !== a.p && !/\s$/.test(a.word) && !/^\s/.test(b.word) ? k.measure(b.word, cls(b.p)) + tail(i + 1) : 0; };
    for (const [i, { p, word, br }] of words.entries()) {
      if (br) { rows.push([]); at = 0; continue; }
      if (at && at + k.measure(word.trimEnd(), cls(p)) + (word.trim() ? tail(i) : 0) > w) { rows.push([]); at = 0; }
      if (!at && !word.trim()) continue;
      const run = rows.at(-1).at(-1);
      // The space that opens a piece is a gap before it: SVG drops one at the start of a text.
      if (!word.trim() && run?.p !== p) { at += k.measure("\u00a0".repeat(word.length), cls(p)); continue; }
      if (run?.p === p) run.t += word; else rows.at(-1).push({ p, t: word, x: at });
      const last = rows.at(-1).at(-1);
      at = last.x + k.measure(last.t.replace(/ /g, "\u00a0"), cls(p));
    }
    const runs = rows.flatMap((row, i) => row.map((r) => ({ ...r, y: y + i * step, w: k.measure(r.t.trimEnd().replace(/ /g, "\u00a0"), cls(r.p)) })));
    for (const r of runs) if (r.p.id != null) (box[r.p.id] ||= []).push([x + r.x, r.y - size, r.w, size + (k.paper ? 3 : 5)]);
    // Two shaded pieces that follow each other on a line meet square, or the page shows between their corners.
    const shaded = (r, q) => q?.p.fill && q.y === r.y && Math.abs(q.x < r.x ? q.x + q.w - r.x : r.x + r.w - q.x) < 6;
    runs.forEach((r, i) => r.p.fill && k.rect(`${key}:${r.p.id ?? i}:ground${i}`, x + r.x - 2, r.y - size, shaded(r, runs[i + 1]) ? runs[i + 1].x - r.x + 0.5 : r.w + 4, size + (k.paper ? 3 : 5), { fill: r.p.fill, rx: 2, round: shaded(r, runs[i - 1]) ? (shaded(r, runs[i + 1]) ? "none" : "right") : shaded(r, runs[i + 1]) ? "left" : null, note: false }));
    runs.forEach((r, i) => k.text(`${key}:${r.p.id ?? "run"}:${i}`, x + r.x, r.y, r.t.trimEnd(), { class: cls(r.p) || null, tone: r.p.tone || o.tone, of: key, hit: r.p.id != null ? `${key}:${r.p.id}` : null }));
    return { h: rows.length * step, box };
  };

  // The same small chart several times over: one picture. fn({x, y, w, h, col, row}, i) draws one; returns the height used.
  k.panels = (key, x, y, w, o, fn) => {
    const { n, gap = k.paper ? 12 : 26, h, rowGap = 14 } = o, cols = Math.min(n, o.cols || Math.max(1, Math.floor((w + gap) / ((o.min || 150) + gap)))), pw = (w - gap * (cols - 1)) / cols;
    k.picture(key, x, y, w, Math.ceil(n / cols) * (h + rowGap), o);
    const was = k.quiet;
    k.quiet = true;
    const inside = k.inside;
    k.inside = 0;
    for (let i = 0; i < n; i++) fn({ x: x + (i % cols) * (pw + gap), y: y + Math.floor(i / cols) * (h + rowGap), w: pw, h, col: i % cols, row: Math.floor(i / cols) }, i);
    k.inside = inside;
    k.quiet = was;
    return Math.ceil(n / cols) * (h + rowGap) - rowGap;
  };

  // Bars stand on zero, or on the end of the scale nearest to it; reach gives the lower and the higher end of one.
  const footing = (min, max) => { const zero = clamp(0, min, max); return { zero, reach: (m) => [m.from ?? zero, m.bar].sort((a, b) => a - b) }; };

  // One line per thing, along one shared scale. rows: [{id, name, note, bold, marks: [...]}] in the order to show; {section: "…"} heads the rows after it.
  // A mark is {bar: v, from, tone, hatch, opacity} | {dot: v, tone} | {link: [a, b], tone} | {ci: [lo, hi]} ; value: "78.8%" is written at the right, or with beside: true where the row's last mark ends.
  // Rows glide to their new place when a click changes the order. Returns {h, at(v), y(id)}.
  k.rows = (key, x, y, w, o) => {
    const { rows, max, min = 0 } = o, { zero, reach } = footing(min, max), line = o.rowH || (k.paper ? 15 : 24), things = rows.filter((r) => r.section == null), cls = (r) => (r.bold ? "say bold" : "say");
    const widest = Math.max(...things.map((r) => k.measure(r.name, cls(r)) + (r.note ? k.measure(r.note, "say") + 6 : 0))) + 12;
    // Names too long to stand beside the marks go above them.
    const above = o.nameW == null && widest > w * 0.42, nameW = above ? 0 : o.nameW ?? widest, rowH = above ? line + (k.paper ? 10 : 16) : line, tall = rows.map((r) => (r.section == null ? rowH : line + (k.paper ? 3 : 6)));
    const valueW = o.valueW ?? (rows.some((r) => r.value != null) ? Math.max(...rows.map((r) => k.measure(String(r.value ?? "")))) + 10 : 6);
    const left = x + nameW, span = w - nameW - valueW, at = (v) => left + ((v - min) / (max - min)) * span, top = y + (o.ticks ? 20 : 4), H = tall.reduce((s, h) => s + h, 0);
    k.picture(key, x, y, w, H + 20, o);
    k.plot(left, top, span, H, { name: key, w, h: H });
    const starts = tall.map((_, i) => top + tall.slice(0, i).reduce((s, h) => s + h, 0));
    for (const t of o.ticks || []) {
      // The scale's lines keep out of section heads and of names that stand above their marks.
      let d = "", from = null;
      rows.forEach((r, i) => { const head = r.section != null ? tall[i] : above ? rowH - line : 0; if (head && from != null) { d += `M${fixed(at(t))} ${from}V${starts[i]}`; from = null; } if (r.section == null) from ??= starts[i] + head; });
      if (from != null) d += `M${fixed(at(t))} ${from}V${top + H}`;
      k.path(`${key}:g${t}`, d, { line: "dots", stroke: "faint", note: false });
      k.text(`${key}:t${t}`, at(t), y + 8, (o.fmt || String)(t), { anchor: t === min ? "start" : t === max ? "end" : "middle", tone: "muted", data: { kind: "tick", axis: "x", of: o.xl || key, value: t } });
    }
    const places = {};
    rows.forEach((r, i) => {
      if (r.section != null) return k.text(`${key}:section${i}`, x, starts[i] + tall[i] - (k.paper ? 4 : 7), r.section, { class: "say bold", tone: "key", note: false });
      const cy = k.ease(`${key}:y:${r.id}`, starts[i] + rowH - line / 2), dim = o.lit != null && o.lit !== r.id;
      places[r.id] = cy;
      const roof = cy + line / 2 - rowH, nameY = above ? roof + (k.paper ? 9 : 14) : cy + 4;
      const data = (what, value) => ({ kind: "cell", row: plainOf(r.name), column: what || o.xl || key, value: String(value) });
      k.text(`${key}:${r.id}:name`, x, nameY, r.name, { class: cls(r), tone: r.tone || (r.bold ? "key" : "ink"), data: { kind: "cell", row: plainOf(r.name), column: "", value: plainOf(r.name) } });
      if (r.note) k.text(`${key}:${r.id}:note`, x + k.measure(r.name, cls(r)) + 6, nameY, r.note, { class: "say", tone: "muted", note: false });
      if (o.track) k.line(`${key}:${r.id}:track`, left, cy, left + span, cy, { line: "dots", stroke: "faint", note: false });
      // Blocks that follow each other are one bar: they move as one, and only its two ends are round. Each starts half a unit under the one before, or the page shines through the join.
      const bars = (r.marks || []).filter((m) => m.bar != null && m.bar !== (m.from ?? zero)), meets = (m, side) => bars.some((q) => q !== m && (side === "left" ? reach(q)[1] === reach(m)[0] : reach(q)[0] === reach(m)[1])), base = at(zero);
      let under = null;
      (r.marks || []).forEach((m, j) => {
        const id = `${key}:${r.id}:${j}`, d = k.paper ? 0.62 : 1;
        if (m.bar != null) {
          const before = meets(m, "left"), after = meets(m, "right"), heel = m.from == null ? base : k.ease(`${id}:from`, at(m.from)), tip = k.ease(id, at(m.bar)), a = Math.min(heel, tip), bw = Math.abs(tip - heel), bh = (m.h || 11) * d, lap = before && m.opacity == null ? 0.5 : 0;
          if (bw > 0.2) k.rect(id, a - lap, cy - bh / 2, bw + lap, bh, { rx: Math.min(1.5, bw / 2), round: before && after ? "none" : before ? "right" : after ? "left" : null, fill: m.tone || "s4", opacity: m.opacity, data: data(m.name, m.bar) });
          if (m.hatch && bw > 2) k.hatch(`${id}:hatch`, a, cy - bh / 2, bw, bh, { stroke: "paper", step: 4 });
          if (["s4", "s5", "ink", "key", "c5", undefined].includes(m.tone) && (m.opacity ?? 1) > 0.6) under = under ? [Math.min(under[0], a), Math.max(under[1], a + bw)] : [a, a + bw];
        }
        if (m.link) k.line(id, k.ease(`${id}a`, at(m.link[0])), cy, k.ease(`${id}b`, at(m.link[1])), cy, { stroke: m.tone || "muted", line: m.line || "main", note: false });
        if (m.ci) {
          // Over a strong bar an ink line is lost, so that part is drawn in the page's colour.
          const a = k.ease(`${id}a`, at(m.ci[0])), b = k.ease(`${id}b`, at(m.ci[1])), [from, to] = under ? under.map((v) => clamp(v, a, b)) : [a, a], c = 3 * d, how = { line: "measure", note: false }, cap = (v) => `M${fixed(v)} ${fixed(cy - c)}V${fixed(cy + c)}`, run = ([p, q]) => `${p === a ? cap(a) : ""}M${fixed(p)} ${fixed(cy)}H${fixed(q)}${q === b ? cap(b) : ""}`, clear = [[a, from], [to, b]].filter(([p, q]) => q > p);
          if (to > from) k.path(`${id}:in`, run([from, to]), { ...how, stroke: "paper" });
          if (clear.length) k.path(id, clear.map(run).join(""), { ...how, stroke: m.tone || "ink" });
        }
        if (m.dot != null) k.mark(id, m.ring ? "ring" : "disc", k.ease(id, at(m.dot)), cy, (m.r || 4) * (k.paper ? 0.75 : 1), { tone: m.tone || "ink", data: data(m.name, m.dot) });
      });
      if (r.value != null) {
        const ends = (r.marks || []).flatMap((m) => [...(m.bar == null ? [] : reach(m)), m.dot, ...(m.ci || []), ...(m.link || [])]).filter((v) => v != null), vx = o.beside ? k.ease(`${key}:end:${r.id}`, at(Math.max(min, ...ends))) + (k.paper ? 5 : 8) : x + w;
        k.text(`${key}:${r.id}:value`, vx, cy + 4, String(r.value), { anchor: o.beside ? "start" : "end", class: r.bold ? "bold" : null, tone: o.beside ? (r.bold ? "key" : "muted") : dim ? "muted" : "ink", data: data(o.xl, r.value) });
      }
    });
    return { h: top + H - y, at, y: (id) => places[id], left, span, top };
  };

  // What the colours mean: a line of small dots with a grey word each, over the drawing. items: [{id, text, tone}], or tones: [..] with an opacity for the look of a block and dashed: true for that of a line.
  // Goes on under itself where the width ends. Returns the height to leave before the next thing.
  k.legend = (key, x, y, items, o = {}) => {
    const d = k.paper ? 0.75 : 1, r = 3.5 * d, right = x + (o.w ?? k.W - x), step = k.paper ? 15 : 20;
    let at = x, line = y + 10 * d;
    const lead = o.title ? k.measure(o.title, "say bold") + 24 * d : 0;
    if (lead) { k.text(`${key}:title`, at, line + 4 * d, o.title, { class: "say bold", tone: "key" }); at += lead; }
    for (const { id, text, tone = "s3", tones, opacity, dashed, ring, value, room } of items) {
      const mark = tones ? tones.length * 6 * d : dashed ? 18 * d : 2 * r, name = k.measure(text, "say"), w = mark + 6 * d + name + (room ? 7 * d + k.measure(room, "bold") : 0);
      if (at > x && at + w > right + 1) { at = x; line += step; }
      if (tones) tones.forEach((t, i) => k.rect(`${key}:${id}${i || ""}`, at + i * 6 * d, line - 4 * d, 6 * d, 8 * d, { fill: t, opacity }));
      else if (dashed) k.line(`${key}:${id}`, at, line, at + mark, line, { stroke: tone, dashed: true });
      else k.mark(`${key}:${id}`, ring ? "ring" : "disc", at + r, line, r, { tone });
      const word = k.text(`${key}:${id}:name`, at + mark + 6 * d, line + 4 * d, text, { class: "say", tone: "muted" });
      const own = value != null ? k.text(`${key}:${id}:value`, at + mark + 13 * d + name, line + 4 * d, value, { class: "bold", tone: "key", note: false }) : null;
      k.places.push({ id: String(id), text: plainOf(text), parent: word.parentNode, x: at + mark + 13 * d + name, y: line + 4 * d, anchor: "start", static: own });
      at += w + 20 * d;
    }
    return line - y + (k.paper ? 16 : 24);
  };
  // Bars that stand, in groups along a line. groups: [{id, name, of, bars: [{id, name, value, bold, marks}]}], marks as in k.rows: {bar, from, tone, opacity} and {ci}; `of` is a longer name for what pointing brings up.
  // Each value is written over its bar. Where a page is too narrow for all groups they go into two rows or more. Returns {h, box: {group id: {x, w, y, h}}}.
  k.bars = (key, x, y, w, o) => {
    const { groups, max, min = 0 } = o, { zero, reach } = footing(min, max), d = k.paper ? 0.75 : 1, H = o.h ?? (k.paper ? 92 : 170), apart = 3 * d, valueW = Math.max(0, ...groups.flatMap((g) => g.bars.map((b) => (b.value != null ? k.measure(String(b.value), b.bold ? "bold" : null) : 0)))), most = Math.max(...groups.map((g) => g.bars.length));
    const slim = Math.max(o.barW ?? 22 * d, valueW + (most > 1 ? 1 : 0)), word = Math.max(...groups.flatMap((g) => k.pieces(g.name).map((p) => k.measure(p, "say")))), need = Math.max(most * (slim + apart) + 8 * d, word + 2), cols = clamp(Math.floor(w / need), 1, groups.length), rows = Math.ceil(groups.length / cols), across = Math.ceil(groups.length / rows), gw = w / across;
    // A given barW is kept. Otherwise the bars of a group take about two thirds of its place, up to twice their slim width.
    const barW = o.barW != null || k.paper ? slim : clamp((gw * 0.66) / most - apart, slim, Math.max(slim, 44));
    const names = groups.map((g) => k.lines(g.name, gw - 2, "say")), foot = (k.paper ? 15 : 20) + Math.max(...names.map((l) => l.length)) * k.leading("say"), head = k.paper ? 12 : 16, tall = head + H + foot, box = {};
    k.picture(key, x, y, w, rows * tall, o);
    groups.forEach((g, i) => {
      const row = Math.floor(i / across), base = y + row * tall + head + H, mid = x + gw * ((i % across) + 0.5), left = mid - (g.bars.length * (barW + apart) - apart) / 2, at = (v) => base - ((v - min) / (max - min)) * H, zeroY = at(zero);
      box[g.id] = { x: mid - gw / 2, w: gw, y: base - H, h: H };
      if (!(i % across)) k.plot(x, base - H, w, H, { name: key, w, h: H });
      g.bars.forEach((b, n) => {
        const bx = left + n * (barW + apart), id = `${key}:${g.id}:${b.id}`, blocks = b.marks.filter((m) => m.bar != null), top = Math.max(zero, ...b.marks.flatMap((m) => [...(m.bar == null ? [] : reach(m)), ...(m.ci || [])]));
        b.marks.forEach((m, j) => {
          if (m.bar != null) {
            const lap = m.from != null && m.from !== zero ? 0.5 : 0, heel = at(m.from ?? zero), tip = at(m.bar), down = tip > heel, y0 = Math.max(heel, tip), y1 = Math.min(heel, tip);
            if (y0 - y1 > 0.2) k.rect(`${id}:${j}`, bx, down ? y1 - lap : y1, barW, y0 - y1 + lap, { rx: 1.5, round: m !== blocks.at(-1) ? "none" : down ? "bottom" : "top", fill: m.tone || "s3", opacity: m.opacity, data: { kind: "cell", row: plainOf(g.of || g.name), column: m.name || b.name || b.id, value: String(m.bar) } });
          }
          if (m.ci) k.whisker(`${id}:ci${j}`, bx + barW / 2, at(m.ci[0]), at(m.ci[1]), { stroke: m.tone || "ink", note: false });
        });
        if (b.value != null) k.text(`${id}:value`, bx + barW / 2, at(top) - (k.paper ? 4 : 6), String(b.value), { anchor: "middle", class: b.bold ? "bold" : null, tone: b.bold ? "key" : "muted", data: { kind: "cell", row: plainOf(g.of || g.name), column: b.name || b.id, value: String(b.value) } });
      });
      if (!(i % across)) k.line(`${key}:base${row}`, x, zeroY, x + w, zeroY, { line: "measure", stroke: "muted", note: false });
      names[i].forEach((t, n) => k.text(`${key}:${g.id}:name:l${n}`, mid, base + (k.paper ? 13 : 18) + n * k.leading("say"), t, { class: "say", anchor: "middle", tone: "ink", of: `${key}:${g.id}:name`, note: false }));
    });
    return { h: rows * tall - (k.paper ? 6 : 8), box };
  };

  const sideOf = ({ x, y, w, h }, side, f = 0.5) => ({ top: [x + w * f, y], bottom: [x + w * f, y + h], left: [x, y + h * f], right: [x + w, y + h * f] })[side].concat(side);
  // The corners of a link from side to side.
  const bends = ([x1, y1, s1], [x2, y2, s2], { route, via } = {}) => {
    const flat = (s) => s === "left" || s === "right", pts = [[x1, y1]];
    if (route) pts.push(...route);
    else if (flat(s1) && flat(s2)) { if (Math.abs(y1 - y2) > 0.5) { const m = via ?? (x1 + x2) / 2; pts.push([m, y1], [m, y2]); } }
    else if (!flat(s1) && !flat(s2)) { if (Math.abs(x1 - x2) > 0.5) { const m = via ?? (y1 + y2) / 2; pts.push([x1, m], [x2, m]); } }
    else pts.push(flat(s1) ? [x2, y1] : [x1, y2]);
    return [...pts, [x2, y2]];
  };
  // Links run level or upright, so a run and a box overlap when their extents do.
  const crosses = (p, q, b) => Math.max(p[0], q[0]) > b.x + 1 && Math.min(p[0], q[0]) < b.x + b.w - 1 && Math.max(p[1], q[1]) > b.y + 1 && Math.min(p[1], q[1]) < b.y + b.h - 1;

  // A box as tall as its words: {title, body, h, fill, stroke, tone, dashed, align: "start"}. Returns its place, with at(side, t) for k.link.
  const nodeText = (w, o) => {
    const pad = o.pad ?? (k.paper ? 6 : 12), title = o.title ? k.lines(o.title, w - 2 * pad, "head") : [], body = o.body ? k.lines([o.body].flat().map((p) => p.t ?? p).join(""), w - 2 * pad, "say") : [];
    const inner = title.length * k.leading("head") + body.length * k.leading("say") + (title.length && body.length ? 3 : 0);
    // `foot` is room kept under the words for something the figure draws there, however many lines they take.
    const least = inner + 2 * pad - (k.paper ? 3 : 5) + (o.foot || 0);
    return { pad, title, body, least, h: Math.max(o.h || 0, least) };
  };
  k.node = (key, x, y, w, o = {}) => {
    // A body in pieces, as k.prose takes them, stands at the left, and a piece with an id answers the pointer by itself.
    const t = nodeText(w, o), h = t.h, pieces = Array.isArray(o.body), mid = o.align !== "start" && !pieces, tx = mid ? x + w / 2 : x + t.pad;
    k.rect(key, x, y, w, h, { rx: o.rx ?? 6, fill: o.fill || "paper", stroke: o.stroke || (o.fill ? undefined : "muted"), line: o.dashed ? "ref" : "measure", hit: o.hit, data: o.data || { kind: "part", part: plainOf(o.title || (pieces ? key : o.body) || key), value: "" } });
    let at = y + (o.top ? 0 : (h - t.least) / 2) + t.pad + (k.paper ? 8 : 12);
    for (const [name, list, cls] of [["title", t.title, "head"], ["body", t.body, "say"]]) {
      if (pieces && name === "body") k.prose(`${key}:body`, tx, at, w - 2 * t.pad, o.body, { leading: k.leading(cls), tone: o.tone || "ink" });
      else list.forEach((line, i) => k.text(`${key}:${name}${i || ""}`, tx, at + i * k.leading(cls), line, { class: cls, tone: o.tone || (cls === "head" ? "key" : "ink"), anchor: mid ? "middle" : "start", of: `${key}:${name}`, note: false }));
      if (list.length) at += list.length * k.leading(cls) + 1;
    }
    return { x, y, w, h, at: (side, f) => sideOf({ x, y, w, h }, side, f) };
  };
  // An arrow between two sides, turning square corners with a small round. o.via is where the middle run sits; o.route gives the corners outright.
  // Returns at(t), the point a share t of the way along, for something that travels on it.
  k.link = (key, a, b, o = {}) => {
    const pts = bends(a, b, o), [x2, y2, s2] = b;
    const far = (p, q) => Math.hypot(q[0] - p[0], q[1] - p[1]), step = (p, q, d) => { const l = far(p, q) || 1; return [p[0] + ((q[0] - p[0]) * d) / l, p[1] + ((q[1] - p[1]) * d) / l]; }, f = (p) => p.map(fixed).join(" ");
    let d = `M${f(pts[0])}`;
    for (let i = 1; i < pts.length; i++) {
      const next = pts[i + 1];
      if (!next) { d += `L${f(pts[i])}`; break; }
      const r = Math.min(7, far(pts[i - 1], pts[i]) / 2, far(pts[i], next) / 2);
      d += `L${f(step(pts[i], pts[i - 1], r))}Q${f(pts[i])} ${f(step(pts[i], next, r))}`;
    }
    const { label, end, route, via, below, kind, line = "measure", ...rest } = o, mark = { line, ...rest }, [ex, ey] = pts.at(-2);
    if (end !== "stop") sameArrow(k, key, { ...mark, kind }, far(pts.at(-2), pts.at(-1)));
    k.path(key, d, { note: false, ...mark });
    if (end === "stop") k.path(`${key}:stop`, s2 === "left" || s2 === "right" ? `M${fixed(x2)} ${fixed(y2 - 5)}v10` : `M${fixed(x2 - 5)} ${fixed(y2)}h10`, { ...mark, dashed: false, note: false });
    else head(key, x2, y2, Math.atan2(y2 - ey, x2 - ex), mark);
    const runs = pts.slice(1).map((p, i) => [pts[i], p]), total = runs.reduce((s, [p, q]) => s + far(p, q), 0);
    if (label) {
      // A word reads along a level run, so one long enough for it wins over a longer upright run, where the words of two arrows leaving one box would meet.
      const long = [...runs].sort((s, t) => far(...t) - far(...s)), wordy = k.measure(plainOf(label), "say") + 8;
      const [p, q] = long.find(([p, q]) => Math.abs(p[1] - q[1]) < 1 && far(p, q) >= wordy) || long[0], up = Math.abs(p[0] - q[0]) < 1;
      k.text(`${key}:label`, (p[0] + q[0]) / 2 + (up ? 8 : 0), (p[1] + q[1]) / 2 + (up ? 4 : below ? (k.paper ? 11 : 15) : -6), label, { class: "say", tone: o.stroke || "muted", anchor: up ? "start" : "middle", note: false });
    }
    return { at: (t) => { let left = clamp(t, 0, 1) * total; for (const [p, q] of runs) { if (left <= far(p, q)) return step(p, q, left); left -= far(p, q); } return pts.at(-1); } };
  };
  // Nodes on a grid, joined by links, running to the right; on a narrow page the same grid runs down.
  // nodes: {id: {at: [column, row], ...k.node's options}}; at may hold halves, and span: [columns, rows] makes one bigger.
  // links: [{from, to, label, back, ...k.link's options}]; back: true goes round the outside, for what returns to an earlier step.
  // groups: [{id, title, of: [node ids]}], a frame. Returns {h, down, box: {id: place}, link: {"from>to": {at(t)}}}.
  k.flow = (key, x, y, w, o) => {
    for (const id of [...o.links.flatMap((l) => [l.from, l.to]), ...(o.groups || []).flatMap((g) => g.of)]) if (!o.nodes[id]) throw new Error(`flow ${key}: there is no node "${id}"; the nodes are ${Object.keys(o.nodes).join(", ")}`);
    const ids = Object.keys(o.nodes), spanOf = (id) => o.nodes[id].span || [1, 1], count = (axis) => Math.max(...ids.map((id) => o.nodes[id].at[axis] + spanOf(id)[axis]));
    const sum = (list) => list.reduce((s, v) => s + v, 0);
    // A box is never narrower than its longest word, so a column's need is that of the longest word standing in it, or the width a box asks for.
    const word = (id) => Math.max(...[["title", "head"], ["body", "say"]].flatMap(([part, cls]) => k.pieces([o.nodes[id][part] || ""].flat().map((p) => p.t ?? p).join("")).map((p) => k.measure(p.trim(), cls)))) + 2 * (o.nodes[id].pad ?? (k.paper ? 6 : 12));
    const needs = (axis) => { const out = Array.from({ length: Math.ceil(count(axis)) }, () => o.min ?? (k.paper ? 58 : 104)); for (const id of ids) if (spanOf(id)[axis] <= 1) for (const c of [Math.floor, Math.ceil]) { const i = c(o.nodes[id].at[axis]); if (i in out) out[i] = Math.max(out[i], word(id), (axis === 0 && o.nodes[id].w) || 0); } return out; };
    const gapX = o.gapX ?? (k.paper ? 18 : 40), down = o.down ?? w < sum(needs(0)) + (count(0) - 1) * gapX;
    const turned = (p) => (down ? [p[1], p[0]] : p), cols = count(down ? 1 : 0), rows = count(down ? 0 : 1), groups = o.groups || [];
    const backs = o.links.filter((l) => l.back), inset = groups.length ? (k.paper ? 6 : 12) : 0, lane = k.paper ? 13 : 22, headroom = groups.length ? (k.paper ? 13 : 22) : 0, side = down ? backs.length * lane + (backs.length ? 9 : 0) : 0;
    // Running down, the gap between two boxes side by side is narrow, and a word on the arrow that crosses it needs the gap as wide as itself.
    const across = down ? o.links.filter((l) => l.label && !l.back && o.nodes[l.from].at[0] === o.nodes[l.to].at[0] && o.nodes[l.from].at[1] !== o.nodes[l.to].at[1]).map((l) => k.measure(l.label, "say") + (k.paper ? 8 : 12)) : [];
    const gx = down ? Math.max((k.paper ? 10 : 16) + inset, ...across) : gapX, room = w - side - 2 * inset - gx * (cols - 1), place = {};
    // Columns share the width evenly; one whose longest word needs more takes it from the others, as long as there is enough.
    const need = needs(down ? 1 : 0), wide = need.map(() => 0);
    for (let even = room / cols, held = 0; ; ) {
      const short = need.map((n, i) => i).filter((i) => !wide[i] && need[i] > even);
      if (!short.length || sum(need) > room || Math.ceil(cols) !== cols) { for (const i in wide) wide[i] ||= even; break; }
      for (const i of short) wide[i] = need[i];
      held = sum(wide);
      even = (room - held) / wide.filter((v) => !v).length;
    }
    const colAt = (c) => { const i = Math.min(Math.floor(c), wide.length - 1); return sum(wide.slice(0, i)) + i * gx + (c - i) * (wide[i] + gx); };
    // Each row is as tall as its tallest node of one row.
    const tall = Array.from({ length: Math.ceil(rows) }, () => 0), widthOf = (id) => { const c = turned(o.nodes[id].at)[0]; return colAt(c + turned(spanOf(id))[0]) - gx - colAt(c); };
    for (const id of ids) { const [, r] = turned(o.nodes[id].at), s = turned(spanOf(id))[1]; if (s === 1 && Number.isInteger(r)) tall[r] = Math.max(tall[r], nodeText(widthOf(id), o.nodes[id]).h); }
    const labelled = down && o.links.some((l) => l.label && !l.back), gy = (o.gapY ?? (k.paper ? 14 : 26)) + (labelled ? 8 : 0) + headroom + (groups.length ? inset : 0);
    const most = Math.max(...tall), top = y + inset + headroom, rowAt = (r) => { const i = Math.floor(r), base = tall.slice(0, i).reduce((s, h) => s + (h || most) + gy, top); return base + (r - i) * ((tall[i] || most) + gy); };
    for (const id of ids) {
      const n = o.nodes[id], [c, r] = turned(n.at), s = turned(spanOf(id))[1], own = nodeText(widthOf(id), n).h, between = !Number.isInteger(r) && s === 1;
      const h = s === 1 ? own : rowAt(r + s - 1) + (tall[Math.floor(r + s - 1)] || most) - rowAt(r);
      // A box stands in the middle of its row, so level arrows stay level; one between two rows, in the middle of the place it would fill.
      place[id] = { x: x + inset + colAt(c), y: rowAt(r) + (s === 1 ? ((between ? most : tall[r]) - own) / 2 : 0), w: widthOf(id), h };
    }
    const bottom = Math.max(...ids.map((id) => place[id].y + place[id].h)) + inset;
    k.picture(key, x, y, w, bottom - y, o);
    for (const g of groups) {
      const l = g.of.map((id) => place[id]), x0 = Math.min(...l.map((p) => p.x)) - inset, y0 = Math.min(...l.map((p) => p.y)) - inset - headroom, x1 = Math.max(...l.map((p) => p.x + p.w)) + inset, y1 = Math.max(...l.map((p) => p.y + p.h)) + inset;
      k.rect(`${key}:group:${g.id}`, x0, y0, x1 - x0, y1 - y0, { rx: 9, fill: g.fill || "none", opacity: g.fill ? 0.5 : undefined, stroke: g.fill ? undefined : "faint", line: "measure", data: { kind: "part", part: plainOf(g.title), value: "" } });
      k.text(`${key}:group:${g.id}:title`, x0 + inset, y0 + headroom - (k.paper ? 3 : 4), g.title, { class: "say", tone: "muted", note: false });
    }
    const box = {}, link = {};
    for (const id of ids) box[id] = k.node(`${key}:${id}`, place[id].x, place[id].y, place[id].w, { hit: k.paper ? undefined : `${key}:${id}`, ...o.nodes[id], h: place[id].h });
    // Several arrows on one side share it out, in the order of where they come from.
    const ends = o.links.filter((l) => !l.back).map((l) => {
      const a = place[l.from], b = place[l.to], dx = b.x + b.w / 2 - a.x - a.w / 2, dy = b.y + b.h / 2 - a.y - a.h / 2, over = b.y >= a.y + a.h ? 1 : a.y >= b.y + b.h ? -1 : 0, beside = b.x >= a.x + a.w ? 1 : a.x >= b.x + b.w ? -1 : 0;
      const level = dx > 0 ? ["right", "left"] : ["left", "right"], upright = dy > 0 ? ["bottom", "top"] : ["top", "bottom"], flat = down ? !over : !!beside;
      // The plain way first; where it would run through another box, the first way round a corner that does not.
      // Sides named for the grid as it runs to the right can cross a box once it runs down, so they give way like the plain way.
      const auto = [flat ? level : upright, ...(over && beside ? [flat ? upright : level, [level[0], upright[1]], [upright[0], level[1]]] : [])], ways = l.sides ? [l.sides, ...auto] : auto;
      const through = (sides) => { const pts = bends(sideOf(a, sides[0]), sideOf(b, sides[1]), l); return ids.filter((id) => id !== l.from && id !== l.to && pts.slice(1).some((q, i) => crosses(pts[i], q, place[id]))); };
      const [s1, s2] = ways.find((s) => !through(s).length) || ways[0];
      return { l, s1, s2 };
    });
    const port = (id, s, e, end) => {
      const at = (q) => place[q === e ? (end ? q.l.from : q.l.to) : q.l.from === id && q.s1 === s ? q.l.to : q.l.from], level = s === "left" || s === "right", spot = (q) => { const p = at(q); return level ? p.y + p.h / 2 : p.x + p.w / 2; };
      const same = ends.filter((q) => (end ? q.l.to === id && q.s2 === s : q.l.from === id && q.s1 === s)).sort((p, q) => spot(p) - spot(q));
      return box[id].at(s, (same.indexOf(e) + 1) / (same.length + 1));
    };
    const drawnRuns = [];
    for (const e of ends) {
      const { from, to, back, sides, ...rest } = e.l, a = port(from, e.s1, e, false);
      let b = port(to, e.s2, e, true);
      // Nearly level ends are made level: a step of a few units reads as a mistake.
      const axis = e.s1 === "left" || e.s1 === "right" ? 1 : 0;
      if (Math.abs(a[axis] - b[axis]) < 9) { b = [...b]; b[axis] = a[axis]; }
      link[`${from}>${to}`] = k.link(`${key}:link:${from}>${to}`, a, b, rest);
      const pts = bends(a, b, rest);
      drawnRuns.push(...pts.slice(1).map((q, i) => [pts[i], q]));
    }
    // The corners of a way back from a box's side out to its lane. Where another box stands in between, it steps into the gap beside its own box and passes there, by the fewest arrows.
    const turn = (p) => (down ? [p[1], p[0]] : [p[0], p[1]]), meets = (p, q, r, s) => [0, 1].every((i) => Math.max(p[i], q[i]) >= Math.min(r[i], s[i]) && Math.min(p[i], q[i]) <= Math.max(r[i], s[i]));
    const open = (p, q) => ids.every((id) => !crosses(p, q, place[id]));
    const toLane = (id, port, outer, other) => {
      const [u, v] = turn(port), straight = turn([u, outer]);
      if (open(port, straight)) return [straight];
      const [near, deep] = turn([place[id].x, place[id].y]), [across] = turn([place[id].w, place[id].h]), between = down ? gy : gx, mid = v + (down ? gx : gy) / 2, [lo] = turn([x, y]), [hi] = turn([x + w, bottom]);
      const passing = (at) => drawnRuns.filter(([r, s]) => meets(turn([at, mid]), turn([at, outer]), r, s)).length + (open(turn([at, mid]), turn([at, outer])) ? 0 : ids.length * drawnRuns.length + 1);
      const gaps = [near - between / 2, near + across + between / 2].filter((at) => at > lo && at < hi);
      const at = (gaps.length ? gaps : [u]).sort((p, q) => passing(p) - passing(q) || Math.abs(p - other) - Math.abs(q - other))[0];
      return [turn([u, mid]), turn([at, mid]), turn([at, outer])];
    };
    let h = bottom - y;
    backs.forEach((l, i) => {
      const { from, to, back, label, sides, ...rest } = l, p = box[from], q = box[to], n = backs.length, off = (i + 1) * lane, f = 0.5 + (i - (n - 1) / 2) * (n > 1 ? 0.22 : 0);
      const outer = down ? x + w - side + off : bottom + off, a = p.at(down ? "right" : "bottom", f), b = q.at(down ? "right" : "bottom", f), id = `${key}:link:${from}>${to}`;
      link[`${from}>${to}`] = k.link(id, a, b, { ...rest, route: [...toLane(l.from, a, outer, turn(b)[0]), ...toLane(l.to, b, outer, turn(a)[0]).reverse()] });
      if (!label) { h = Math.max(h, down ? h : outer - y + 6); return; }
      if (down) {
        // No room for words beside the lane: a number on it, and the words under the drawing.
        const my = (a[1] + b[1]) / 2 + (i - (n - 1) / 2) * 24;
        k.circle(`${id}:tag`, outer, my, k.paper ? 6 : 8, { fill: "paper", stroke: l.stroke || "muted", line: "measure", note: false });
        k.text(`${id}:n`, outer, my + (k.paper ? 3.4 : 4), i + 1, { anchor: "middle", tone: l.stroke || "muted", note: false });
        k.text(`${id}:n2`, x, y + h + (k.paper ? 12 : 18), i + 1, { tone: l.stroke || "muted", note: false });
        h += (k.paper ? 0 : 5) + k.wrap(`${id}:label`, x + 14, y + h + (k.paper ? 12 : 18), w - 14, label, { class: "say", tone: "ink", note: false });
      } else {
        k.text(`${id}:label`, (a[0] + b[0]) / 2, outer + 4, label, { class: "say", tone: l.stroke || "muted", anchor: "middle", halo: true, note: false });
        h = Math.max(h, outer - y + 10);
      }
    });
    return { h, down, box, link };
  };

  // parts: [{id, v, label, note, fill, opacity}]; a label sits under its own segment, or on a lead beside it when the segment is thinner.
  k.split = (key, x, y, w, parts, o = {}) => {
    const total = parts.reduce((s, p) => s + p.v, 0), h = o.h || 22;
    k.picture(key, x, y, w, h + 34, o);
    const wide = parts.map((p) => Math.max(p.label ? k.measure(p.label, "say") : 0, p.note ? k.measure(p.note) : 0) / 2), mids = [], apart = k.paper ? 12 : 18;
    // Names as near their segments as the bar's ends and each other let them be: pushed on from the left, then back from the right.
    let edge = x - apart, sum = x;
    parts.forEach((p, i) => { const w1 = (p.v / total) * w; mids[i] = Math.max(sum + w1 / 2, wide[i] ? edge + apart + wide[i] : 0); sum += w1; if (wide[i]) edge = mids[i] + wide[i]; });
    edge = x + w + apart;
    for (let i = parts.length - 1; i >= 0; i--) if (wide[i]) { mids[i] = Math.min(mids[i], edge - apart - wide[i]); edge = mids[i] - wide[i]; }
    let at = x;
    for (const [i, p] of parts.entries()) {
      // One bar cut up: round at its two ends only, with a thin gap where both sides have one colour and none where the colour changes.
      const pw = (p.v / total) * w, data = { kind: "part", part: p.label || p.id, value: p.v }, last = i === parts.length - 1, from = at + (!i ? 0 : parts[i - 1].fill === p.fill ? 0.5 : -0.5), to = at + pw - (!last && parts[i + 1].fill === p.fill ? 0.5 : 0);
      k.rect(`${key}:${p.id}`, from, y, Math.max(0.5, to - from), h, { rx: Math.min(2, pw / 3), round: i && last ? "right" : i ? "none" : last ? null : "left", fill: p.fill, opacity: p.opacity, hit: `${key}:${p.id}`, data });
      const half = wide[i], mid = mids[i];
      // A label that is not all under its segment gets a lead: straight down where it reaches under the middle, else to its near end.
      if (p.label && Math.abs(mid - at - pw / 2) > 3 && (mid - half < at || mid + half > at + pw)) k.path(`${key}:${p.id}:lead`, `M${fixed(at + pw / 2)} ${y + h + 1}L${fixed(clamp(at + pw / 2, mid - half + 3, mid + half - 3))} ${y + h + 6}`, { line: "sub", note: false });
      if (p.label) k.text(`${key}:${p.id}:label`, mid, y + h + 16, p.label, { anchor: "middle", class: "say", hit: `${key}:${p.id}`, data });
      if (p.note) k.text(`${key}:${p.id}:note`, mid, y + h + 30, p.note, { anchor: "middle", tone: "muted", hit: `${key}:${p.id}`, data });
      at += pw;
    }
    return h + 34;
  };
  // n squares in reading order. fill(i) is a tone or a data colour.
  k.squares = (key, x, y, o) => {
    const pitch = o.pitch || o.size + 1.5;
    for (let i = 0; i < o.n; i++)
      k.rect(`${key}:${i}`, x + (i % o.cols) * pitch, y + Math.floor(i / o.cols) * pitch, o.size, o.size, { ...(o.style ? o.style(i) : { fill: o.fill(i) }), hit: `${key}:${i}`, data: { kind: "square", index: i, of: o.n } });
    return Math.ceil(o.n / o.cols) * pitch;
  };
  // Cut lines over a picture: each cell is one of whatever the figure says it is.
  k.cuts = (key, x, y, w, h, cols, rows) => {
    let d = "";
    for (let j = 1; j < cols; j++) d += `M${(x + (j * w) / cols).toFixed(2)} ${y}V${y + h}`;
    for (let j = 1; j < rows; j++) d += `M${x} ${(y + (j * h) / rows).toFixed(2)}H${x + w}`;
    // A white line alone is lost on a pale picture, so a faint dark one lies under it and shows as its two edges.
    k.path(`${key}:edge`, d, { line: "main", stroke: "ink", opacity: 0.3, note: false });
    return k.path(key, d, { line: "photocut", stroke: "paper", note: false });
  };
  // A few numbers beside a drawing. A table that stands by itself is figure.json "table", which is a real one.
  // cols: [{label, w, align: "start"|"end", best: "max"|"min"}]. Rows are arrays; the best number of a column is bold.
  k.table = (key, x, y, o) => {
    const rowH = o.rowH || (k.paper ? 15 : 22), width = o.cols.reduce((s, c) => s + c.w, 0);
    k.picture(key, x, y, width, rowH * (o.rows.length + 1), o);
    const num = (v) => parseFloat(String(v).replace(/[^\d.eE+-]/g, ""));
    const best = o.cols.map((c, j) => c.best && Math[c.best](...o.rows.map((r) => num(r[j]))));
    // A row is called by its words: the columns that are not right-aligned numbers.
    const rowName = (cells) => cells.filter((_, j) => o.cols[j].align !== "end").join(" ");
    const row = (cells, i, top) => {
      let at = x;
      // A cell is its whole box, not just its letters: an arrow ending beside a short word still means that row.
      cells.forEach((v, j) => {
        const c = o.cols[j], end = c.align === "end", bold = i >= 0 && c.best && num(v) === best[j];
        const n = k.text(`${key}:r${i < 0 ? "h" : i}c${j}`, end ? at + c.w : at, top + rowH / 2 + 4, v,
          { anchor: end ? "end" : "start", class: [c.cls, bold ? "bold" : ""].join(" ").trim() || null, tone: i < 0 ? "muted" : i === o.on ? "accent" : null, hit: i < 0 ? null : `${key}:${i}`,
            data: i < 0 ? { kind: "header", column: c.label } : { kind: "cell", row: rowName(cells), column: c.label, value: String(v) } });
        n.fgsZone = [at, top, at + c.w, top + rowH];
        at += c.w;
      });
    };
    row(o.cols.map((c) => c.label), -1, y);
    k.line(`${key}:rule`, x, y + rowH + 1, x + width, y + rowH + 1, { line: "sub" });
    o.rows.forEach((r, i) => { k.hit(`${key}:${i}`, x, y + rowH + 3 + i * rowH, width, rowH); row(r, i, y + rowH + 3 + i * rowH); });
    return rowH * (o.rows.length + 1) + 3;
  };
}
