// A small scene of solids, sheets and lines that the reader turns with the mouse. x goes right, y away, z up.
// Everything is drawn as plain SVG, back to front, so it prints as vector and each thing keeps its data-key.
const V = {
  sub: (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], add: (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], dot: (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2],
  cross: (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], mix: (a, b, t) => a.map((v, i) => v + (b[i] - v) * t),
  unit: (a) => { const l = Math.hypot(...a) || 1; return a.map((v) => v / l); }, mean: (l) => l.reduce((s, p) => [s[0] + p[0], s[1] + p[1], s[2] + p[2]], [0, 0, 0]).map((v) => v / l.length),
};
// Newell's normal: right for any flat polygon, whichever corner comes first.
const normal = (p) => V.unit(p.reduce((n, a, i) => { const b = p[(i + 1) % p.length]; return [n[0] + (a[1] - b[1]) * (a[2] + b[2]), n[1] + (a[2] - b[2]) * (a[0] + b[0]), n[2] + (a[0] - b[0]) * (a[1] + b[1])]; }, [0, 0, 0]));
const area2 = (p) => p.reduce((s, a, i) => { const b = p[(i + 1) % p.length]; return s + a[0] * b[1] - b[0] * a[1]; }, 0);
const LIGHT = V.unit([-0.45, 0.75, 0.65]);

// The part of convex polygon p inside convex polygon q, both counter-clockwise in 2D.
function overlapOf(p, q) {
  let out = p;
  for (let i = 0; i < q.length && out.length; i++) {
    const a = q[i], b = q[(i + 1) % q.length], side = (c) => (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]), from = out;
    out = [];
    for (let j = 0; j < from.length; j++) {
      const c = from[j], d = from[(j + 1) % from.length], sc = side(c), sd = side(d);
      if (sc >= 0) out.push(c);
      if (sc >= 0 !== sd >= 0) out.push([c[0] + ((d[0] - c[0]) * sc) / (sc - sd), c[1] + ((d[1] - c[1]) * sc) / (sc - sd)]);
    }
  }
  return out;
}
// The stretch [t0, t1] of segment a-b inside convex counter-clockwise polygon q, or null.
function stretchOf(a, b, q) {
  let lo = 0, hi = 1;
  for (let i = 0; i < q.length; i++) {
    const c = q[i], d = q[(i + 1) % q.length], side = (p) => (d[0] - c[0]) * (p[1] - c[1]) - (d[1] - c[1]) * (p[0] - c[0]), sa = side(a), sb = side(b);
    if (sa < 0 && sb < 0) return null;
    if (sa < 0) lo = Math.max(lo, sa / (sa - sb)); else if (sb < 0) hi = Math.min(hi, sa / (sa - sb));
  }
  return hi - lo > 1e-6 ? [lo, hi] : null;
}

// Cuts a flat outline into convex pieces: ears first, then neighbours joined while they stay convex.
function convexPieces(poly) {
  let p = area2(poly) < 0 ? [...poly].reverse() : [...poly];
  const turn = (a, b, c) => (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]), convex = (q) => q.every((b, i) => turn(q.at(i - 1), b, q[(i + 1) % q.length]) >= -1e-9);
  if (convex(p)) return [p];
  const pieces = [];
  while (p.length > 3) {
    const i = p.findIndex((b, j) => { const a = p.at(j - 1), c = p[(j + 1) % p.length]; return turn(a, b, c) > 1e-12 && !p.some((q) => q !== a && q !== b && q !== c && turn(a, b, q) >= 0 && turn(b, c, q) >= 0 && turn(c, a, q) >= 0); });
    if (i < 0) break;
    pieces.push([p.at(i - 1), p[i], p[(i + 1) % p.length]]);
    p = p.filter((_, j) => j !== i);
  }
  pieces.push(p);
  for (let done = false; !done;) {
    done = true;
    out: for (let i = 0; i < pieces.length; i++) for (let j = i + 1; j < pieces.length; j++) for (let m = 0; m < pieces[i].length; m++) {
      const a = pieces[i], b = pieces[j], n = b.indexOf(a[(m + 1) % a.length]);
      if (n < 0 || b[(n + 1) % b.length] !== a[m]) continue;
      const rest = [];
      for (let q = 2; q < b.length; q++) rest.push(b[(n + q) % b.length]);
      const merged = [...a.slice(m + 1), ...a.slice(0, m + 1), ...rest];
      if (convex(merged)) { pieces[i] = merged; pieces.splice(j, 1); done = false; break out; }
    }
  }
  return pieces;
}

function addScene(k) {
  // o.h may be left out: the scene then takes the height its first view needs at full width.
  k.scene = (key, given, build) => {
    const { x = 0, y = 0, w = k.W, h, box, zoom, yaw, pitch } = given, o = { x, y, w, h, box, zoom, yaw, pitch, labels: given.labels };
    const free = k.turn || { yaw: o.yaw ?? 30, pitch: o.pitch ?? 24, min: 5, max: 80, fixed: true };
    const cy = Math.cos((free.yaw * Math.PI) / 180), sy = Math.sin((free.yaw * Math.PI) / 180), cp = Math.cos((free.pitch * Math.PI) / 180), sp = Math.sin((free.pitch * Math.PI) / 180);
    // Seen from the front: right, up, and toward the reader.
    const seen = ([x, y, z]) => { const a = x * cy - y * sy, b = x * sy + y * cy; return [a, z * cp + b * sp, z * sp - b * cp]; };
    let items = [], frames = [(p) => p], count = 0;
    const labels = [], dims = [], floors = [], T = (p) => frames.reduceRight((q, f) => f(q), p), used = new Map();
    const nextKey = (id) => { const n = used.get(id) || 0; used.set(id, n + 1); return n ? `${id}:~${n}` : id; };
    const add = (id, kind, more, opt) => { items.push({ id, kind, o: opt || {}, n: count++, ...more }); };
    const solid = (id, faces, opt, more = {}) => {
      const mid = V.mean(faces.flatMap((f) => f.pts));
      for (const f of faces) {
        f.n = normal(f.pts);
        if (V.dot(f.n, V.sub(V.mean(f.pts), mid)) < 0) { f.pts.reverse(); f.edges = f.edges && [...f.edges.slice(0, -1).reverse(), f.edges.at(-1)]; f.n = f.n.map((v) => -v); }
        f.edges ||= f.pts.map(() => true);
      }
      if (opt?.glass) for (const f of faces) { if (!f.inner) add(id, "sheet", { faces: [f], glass: true }, opt); }
      else add(id, "solid", { faces, ...more }, opt);
    };

    const s = {
      box: (id, [x, y, z], [a, b, c], opt) => {
        const p = (i, j, l) => T([x + a * i, y + b * j, z + c * l]);
        solid(id, [[[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], [[0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], [[0, 0, 0], [1, 0, 0], [1, 0, 1], [0, 0, 1]], [[0, 1, 0], [1, 1, 0], [1, 1, 1], [0, 1, 1]], [[0, 0, 0], [0, 1, 0], [0, 1, 1], [0, 0, 1]], [[1, 0, 0], [1, 1, 0], [1, 1, 1], [1, 0, 1]]].map((f) => ({ pts: f.map((q) => p(...q)) })), opt);
      },
      // A rod, a disc or, with r2, a cone. at is the middle of its lower end; axis is "x", "y" or "z".
      cyl: (id, [x, y, z], r, h, opt = {}) => {
        const n = opt.sides || 36, r2 = opt.r2 ?? r, place = { z: (a, b, t) => [x + a, y + b, z + t], x: (a, b, t) => [x + t, y + a, z + b], y: (a, b, t) => [x + b, y + t, z + a] }[opt.axis || "z"];
        const ring = (R, t) => Array.from({ length: n }, (_, i) => T(place(R * Math.cos((2 * Math.PI * i) / n), R * Math.sin((2 * Math.PI * i) / n), t)));
        const lo = r > 1e-9 ? ring(r, 0) : null, hi = r2 > 1e-9 ? ring(r2, h) : null, tip = T(place(0, 0, lo ? h : 0)), faces = [];
        for (let i = 0; i < n; i++) { const j = (i + 1) % n; faces.push({ pts: lo && hi ? [lo[i], lo[j], hi[j], hi[i]] : lo ? [lo[i], lo[j], tip] : [tip, hi[j], hi[i]], strip: i, edges: lo && hi ? [true, false, true, false] : lo ? [true, false, false] : [false, true, false] }); }
        if (lo) faces.push({ pts: [...lo] });
        if (hi) faces.push({ pts: [...hi] });
        solid(id, faces, opt, { round: true });
      },
      // A flat outline [[x, y], …] pulled up from z0 to z1; it may be hollowed on a side, like an L.
      prism: (id, outline, z0, z1, opt = {}) => {
        const swap = { z: (a, b, t) => [a, b, t], x: (a, b, t) => [t, a, b], y: (a, b, t) => [a, t, b] }[opt.axis || "z"], real = new Set(outline.map((p, i) => outlineKey(p, outline[(i + 1) % outline.length])));
        for (const piece of convexPieces(outline)) {
          const at = (t) => piece.map(([a, b]) => T(swap(a, b, t))), lo = at(z0), hi = at(z1), own = piece.map((p, i) => real.has(outlineKey(p, piece[(i + 1) % piece.length])));
          solid(id, [{ pts: lo, edges: [...own] }, { pts: hi, edges: [...own] }, ...piece.map((_, i) => { const j = (i + 1) % piece.length; return { pts: [lo[i], lo[j], hi[j], hi[i]], inner: !own[i], edges: own[i] ? [true, cornerOf(own, j), true, cornerOf(own, i)] : [false, false, false, false] }; })], opt);
        }
      },
      // A ring lying flat: a washer, a coil, a wheel when axis is "y".
      ring: (id, [x, y, z], r, hole, h, opt = {}) => {
        const n = opt.sides || 28, place = { z: (a, b, t) => [x + a, y + b, z + t], x: (a, b, t) => [x + t, y + a, z + b], y: (a, b, t) => [x + b, y + t, z + a] }[opt.axis || "z"];
        for (let i = 0; i < n; i++) {
          const p = (R, j, t) => T(place(R * Math.cos((2 * Math.PI * j) / n), R * Math.sin((2 * Math.PI * j) / n), t)), a = i, b = i + 1, no = [false, false, false, false];
          solid(id, [{ pts: [p(hole, a, 0), p(r, a, 0), p(r, b, 0), p(hole, b, 0)], edges: [false, true, false, true] }, { pts: [p(hole, a, h), p(r, a, h), p(r, b, h), p(hole, b, h)], edges: [false, true, false, true] },
            { pts: [p(r, a, 0), p(r, b, 0), p(r, b, h), p(r, a, h)], edges: [true, false, true, false] }, { pts: [p(hole, a, 0), p(hole, b, 0), p(hole, b, h), p(hole, a, h)], edges: [true, false, true, false] },
            { pts: [p(hole, a, 0), p(r, a, 0), p(r, a, h), p(hole, a, h)], inner: true, edges: [...no] }, { pts: [p(hole, b, 0), p(r, b, 0), p(r, b, h), p(hole, b, h)], inner: true, edges: [...no] }], opt);
        }
      },
      ball: (id, p, r, opt) => add(id, "ball", { at: T(p), r }, opt),
      // One flat convex sheet, seen from both sides.
      face: (id, pts, opt = {}) => { const q = pts.map(T); add(id, "sheet", { faces: [{ pts: q, n: normal(q), edges: q.map(() => opt.edge !== false) }] }, opt); },
      line: (id, pts, opt = {}) => { const q = pts.map(T); for (let i = 1; i < q.length; i++) add(id, "seg", { a: q[i - 1], b: q[i] }, opt); },
      arrow: (id, a, b, given = {}) => { sameArrow(k, `${key}:${id}`, { kind: id.split(":")[0], ...given }); const opt = { line: "measure", ...given }; s.line(id, [a, b], opt); add(id, "dot", { at: T(b), from: T(a) }, opt); },
      dot: (id, p, opt = {}) => add(id, "dot", { at: T(p) }, opt),
      // fn(u, v) gives a point for u and v from 0 to 1; o.tone(u, v) may colour each patch by a value.
      surface: (id, fn, opt = {}) => {
        const [nu, nv = nu] = [opt.n ?? 16].flat();
        for (let i = 0; i < nu; i++) for (let j = 0; j < nv; j++) {
          const q = [[i, j], [i + 1, j], [i + 1, j + 1], [i, j + 1]].map(([a, b]) => T(fn(a / nu, b / nv)));
          add(id, "sheet", { faces: [{ pts: q, n: normal(q), edges: q.map(() => !!opt.mesh) }] }, opt.tone ? Object.assign(Object.create(opt), { fill: opt.tone((i + 0.5) / nu, (j + 0.5) / nv) }) : opt);
        }
      },
      // Lines on the ground, with everything's shadow on it. Drawn first: nothing may go below it.
      floor: (z = 0, { key: name, area, step, shadow } = {}) => floors.push({ z, key: name, area, step, shadow }),
      // Move or turn what fn builds: {at: [x, y, z], rx, ry, rz} in degrees, turned about its own origin first.
      place: ({ at = [0, 0, 0], rx = 0, ry = 0, rz = 0 }, fn) => {
        const r = (d) => [Math.cos((d * Math.PI) / 180), Math.sin((d * Math.PI) / 180)], [a, b] = r(rx), [c, d] = r(ry), [e, f] = r(rz);
        frames.push(([x, y, z]) => { let q = [x, y * a - z * b, y * b + z * a]; q = [q[0] * c + q[2] * d, q[1], -q[0] * d + q[2] * c]; q = [q[0] * e - q[1] * f, q[0] * f + q[1] * e, q[2]]; return V.add(q, at); });
        try { fn(); } finally { frames.pop(); }
      },
      // A name beside the scene with a lead to p; the lead turns dashed while p is hidden. o.note is a second, grey line.
      label: (id, p, text, { note, side, tone, hit } = {}) => labels.push({ id, p: T(p), text, note, side, tone, hit }),
      // A distance between two points, moved off the object by o.off.
      dim: (id, a, b, text, { off = [0, 0, 0], tone, side, data } = {}) => dims.push({ id, a: T(V.add(a, off)), b: T(V.add(b, off)), from: [T(a), T(b)], text, tone, side, data }),
    };
    const outlineKey = (a, b) => [a, b].map((p) => p.map((v) => v.toFixed(6)).join()).sort().join("|");
    const cornerOf = (own, i) => own[i] && own.at(i - 1);
    build(s);

    // Fit: as large as the first view allows, and smaller only at an angle that would not fit.
    const all = items.flatMap((i) => (i.faces ? i.faces.flatMap((f) => f.pts) : i.kind === "ball" ? [[1, 1, 1], [-1, -1, -1], [1, -1, 1], [-1, 1, -1]].map((d) => V.add(i.at, d.map((v) => v * i.r))) : i.kind === "seg" ? [i.a, i.b] : [i.at]));
    const span = o.box || [0, 1, 2].map((i) => [Math.min(...all.map((p) => p[i])), Math.max(...all.map((p) => p[i]))]), mid = span.map(([a, b]) => (a + b) / 2);
    const reach = [...[0, 1, 2, 3, 4, 5, 6, 7].map((n) => [span[0][n & 1], span[1][(n >> 1) & 1], span[2][(n >> 2) & 1]]), ...dims.flatMap((d) => [d.a, d.b])];
    const listed = labels.length > 0 && o.w < (k.paper ? 240 : 480), beside = listed ? [] : labels.filter((l) => l.side !== "top"), tops = listed ? [] : labels.filter((l) => l.side === "top");
    const inside = beside.map((l) => Math.max(k.measure(l.text, "say"), l.note ? k.measure(l.note) : 0));
    const gutter = inside.length ? Math.min(o.w * 0.3, Math.max(...inside)) + (k.paper ? 14 : 26) : 0, sides = (o.labels === "right" ? [0, gutter] : o.labels === "left" ? [gutter, 0] : [gutter, gutter]).map((v) => Math.max(v, dims.length ? 46 : listed ? 12 : 4));
    const above = tops.length ? (k.paper ? 18 : 26) : 4, under = dims.length ? 20 : 4, room = o.w - sides[0] - sides[1];
    const extent = (yaw, pitch) => {
      const [a, b, c, d] = [yaw, pitch].flatMap((v) => [Math.cos((v * Math.PI) / 180), Math.sin((v * Math.PI) / 180)]), q = reach.map((p) => { const [x, y, z] = V.sub(p, mid), r = x * b + y * a; return [x * a - y * b, z * c + r * d]; });
      return [Math.min(...q.map((p) => p[0])), Math.max(...q.map((p) => p[0])), Math.min(...q.map((p) => p[1])), Math.max(...q.map((p) => p[1]))];
    };
    const now = extent(free.yaw, free.pitch), first = extent(free.home?.yaw ?? free.yaw, free.home?.pitch ?? free.pitch);
    o.h ??= Math.round(clamp((room * (first[3] - first[2])) / (first[1] - first[0] || 1) + above + under, o.w * 0.3, o.w * (k.paper || o.w < 480 ? 0.85 : 0.6)));
    const deep = o.h - above - under, fitted = ([a, b, c, d]) => Math.min(room / (b - a || 1), deep / (d - c || 1));
    const scale = Math.min(fitted(now), fitted(first)) * (o.zoom || 1), ox = o.x + sides[0] + room / 2 - ((now[0] + now[1]) / 2) * scale, oy = o.y + above + deep / 2 + ((now[2] + now[3]) / 2) * scale;
    const look = (p) => seen(V.sub(p, mid)), xy = ([a, b]) => [fixed(ox + a * scale), fixed(oy - b * scale)], tol = 0.002 * Math.hypot(...span.map(([a, b]) => b - a));
    k.picture(key, o.x + sides[0], o.y, room, o.h, o);

    // Each item as the reader sees it: flat outlines with a depth over them.
    const prepare = (item) => {
      const parts = [];
      if (item.faces) {
        for (const f of item.faces) {
          const n = V.sub(seen(f.n), [0, 0, 0]);
          f.front = n[2] > 1e-6;
          f.v = f.pts.map(look);
          f.seenN = f.front || item.kind === "solid" ? n : n.map((v) => -v);
          if (Math.abs(n[2]) < 1e-6 || (item.kind === "solid" && !f.front) || f.pts.length < 3) continue;
          // Cutting near a cone's tip leaves faces with no size, and clipping by one would keep everything.
          if (Math.abs(area2(f.v)) < tol * tol) continue;
          const c = V.dot(n, V.mean(f.v)), poly = area2(f.v) < 0 ? [...f.v].reverse() : f.v;
          parts.push({ poly, f, depth: (x, y) => (c - n[0] * x - n[1] * y) / n[2] });
        }
      } else if (item.kind === "ball") {
        const c = look(item.at), r = item.r;
        parts.push({ poly: Array.from({ length: 20 }, (_, i) => [c[0] + r * Math.cos((i * Math.PI) / 10), c[1] + r * Math.sin((i * Math.PI) / 10)]), depth: (x, y) => c[2] + Math.sqrt(Math.max(0, r * r - (x - c[0]) ** 2 - (y - c[1]) ** 2)) });
        item.v = c;
      } else if (item.kind === "seg") { item.v = [look(item.a), look(item.b)]; }
      else { item.v = look(item.at); }
      const flatPts = parts.length ? parts.flatMap((p) => p.poly) : item.kind === "seg" ? item.v : item.kind === "dot" ? [item.v] : [];
      item.parts = parts;
      item.bounds = flatPts.length ? [Math.min(...flatPts.map((p) => p[0])), Math.min(...flatPts.map((p) => p[1])), Math.max(...flatPts.map((p) => p[0])), Math.max(...flatPts.map((p) => p[1]))] : null;
      return item;
    };
    // How far a is in front of b where they overlap: {far} the largest difference, {cut} a plane of one that the other crosses.
    const versus = (a, b) => {
      if (!a.bounds || !b.bounds || a.bounds[0] > b.bounds[2] || b.bounds[0] > a.bounds[2] || a.bounds[1] > b.bounds[3] || b.bounds[1] > a.bounds[3]) return null;
      let far = 0, hit = false, cut = null, low = 0, high = 0, close = null;
      const take = (list, pa, pb) => {
        hit = true;
        const lo = Math.min(...list), hi = Math.max(...list), least = Math.min(...list.map(Math.abs));
        low = Math.min(low, lo); high = Math.max(high, hi);
        if (!close || least < close.least) close = { pa, pb, least };
        if (Math.abs(lo) > Math.abs(far)) far = lo;
        if (Math.abs(hi) > Math.abs(far)) far = hi;
        if (lo < -tol && hi > tol) { cut ||= { pa, pb, all: [] }; cut.all.push({ pa, pb }); }
      };
      if (a.parts.length && b.parts.length) {
        for (const p of a.parts) for (const q of b.parts) {
          const over = overlapOf(p.poly, q.poly);
          if (over.length < 3 || Math.abs(area2(over)) < tol * tol * 4) continue;
          const m = [over.reduce((v, c) => v + c[0], 0) / over.length, over.reduce((v, c) => v + c[1], 0) / over.length];
          take([m, ...over].map((c) => { const x = c[0] + (m[0] - c[0]) * 0.02, y = c[1] + (m[1] - c[1]) * 0.02; return p.depth(x, y) - q.depth(x, y); }), p, q);
        }
      } else if (a.kind === "seg" && b.parts.length) {
        const [c, d] = a.v, along = [];
        for (const q of b.parts) {
          const t = stretchOf(c, d, q.poly);
          if (!t) continue;
          const at = (u) => { const p = V.mix(c, d, u); return p[2] - q.depth(p[0], p[1]); }, us = [t[0], (t[0] + t[1]) / 2, t[1]], off = us.map(at);
          take(off, null, q);
          us.forEach((u, i) => along.push([u, off[i]]));
        }
        // It may go in at the seam of two faces, in front of the one and behind the other, so look along all of them at once.
        along.sort((x, y) => x[0] - y[0]);
        const clear = along.filter((x) => Math.abs(x[1]) > tol), j = clear.findIndex((x) => x[1] > 0 !== clear[0][1] > 0);
        cut = null;
        if (j > 0) { const [u, e] = along[along.indexOf(clear[j]) - 1], [w, f] = clear[j], from = e * f < 0 ? [u, e] : clear[j - 1]; cut = { t: from[0] + ((w - from[0]) * from[1]) / (from[1] - f) }; }
      } else if (a.kind === "dot" && b.parts.length) {
        for (const q of b.parts) if (q.poly.every((c, i) => { const d = q.poly[(i + 1) % q.poly.length]; return (d[0] - c[0]) * (a.v[1] - c[1]) - (d[1] - c[1]) * (a.v[0] - c[0]) >= 0; })) take([a.v[2] - q.depth(a.v[0], a.v[1])], null, q);
      } else if (a.parts.length) { const r = versus(b, a); return r && { far: -r.far, cut: r.cut && { pa: r.cut.pb, pb: r.cut.pa, t: r.cut.t } }; }
      else if (a.kind === "seg" && b.kind === "seg") {
        const [p, q] = a.v, [r, u] = b.v, den = (q[0] - p[0]) * (u[1] - r[1]) - (q[1] - p[1]) * (u[0] - r[0]);
        if (Math.abs(den) < 1e-12) return null;
        const t = ((r[0] - p[0]) * (u[1] - r[1]) - (r[1] - p[1]) * (u[0] - r[0])) / den, w = ((r[0] - p[0]) * (q[1] - p[1]) - (r[1] - p[1]) * (q[0] - p[0])) / den;
        if (t <= 0 || t >= 1 || w <= 0 || w >= 1) return null;
        take([V.mix(p, q, t)[2] - V.mix(r, u, w)[2]]);
      } else return null;
      // The same for two outlines: in front over one face and behind over another, with the crossing at their seam.
      if (!cut && a.kind !== "seg" && low < -tol && high > tol) cut = close;
      return hit ? { far, cut } : null;
    };
    const split = (item, t) => {
      if (t == null || t < 1e-4 || t > 1 - 1e-4) return null;
      const m = V.mix(item.a, item.b, t);
      return [prepare({ ...item, b: m }), prepare({ ...item, a: m })];
    };
    // One line's next piece, so both draw as a single stroke.
    const follows = (a, b) => a?.kind === "seg" && b?.kind === "seg" && a.id === b.id && Math.hypot(...V.sub(a.b, b.a)) < 1e-9;
    // Cuts an item in two along a face's plane. A ball stays whole.
    const halve = (item, f) => {
      const c = V.dot(f.n, f.pts[0]), side = (p) => V.dot(f.n, p) - c;
      if (item.kind === "seg") {
        const a = side(item.a), b = side(item.b);
        if (a * b >= 0 || Math.min(Math.abs(a), Math.abs(b)) < tol * 0.2) return null;
        return split(item, a / (a - b));
      }
      if (!item.faces) return null;
      const d = item.faces.flatMap((g) => g.pts.map(side));
      if (Math.min(...d) > -tol * 0.2 || Math.max(...d) < tol * 0.2) return null;
      return [1, -1].map((sign) => {
        const faces = item.faces.map((g) => {
          const pts = [], edges = [];
          g.pts.forEach((p, i) => {
            const q = g.pts[(i + 1) % g.pts.length], sp1 = side(p) * sign, sq = side(q) * sign, m = sp1 >= 0 !== sq >= 0 ? V.mix(p, q, sp1 / (sp1 - sq)) : null;
            if (sp1 >= 0) { pts.push(p); edges.push(g.edges[i]); if (m) { pts.push(m); edges.push(false); } } else if (m) { pts.push(m); edges.push(g.edges[i]); }
          });
          return { ...g, pts, edges };
        }).filter((g) => g.pts.length > 2);
        return prepare({ ...item, faces, halved: true });
      });
    };

    items.forEach(prepare);
    const rank = { solid: 0, sheet: 0, ball: 0, seg: 1, dot: 2 };
    const order = () => {
      let n = items.length;
      const after = items.map(() => []), before = new Array(n).fill(0), pairs = [];
      for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) {
        const a = items[i], b = items[j], r = versus(a, b);
        if (!r) continue;
        if (r.cut && items.length < 1500) {
          // Two things that cross have no order as they are: cut the thinner one where it goes through.
          const seg = a.kind === "seg" ? a : b.kind === "seg" ? b : null;
          let mine = seg === a && split(a, r.cut.t), theirs = seg === b && split(b, r.cut.t), planes = 0;
          if (!seg) for (const { pa, pb } of r.cut.all || [r.cut]) {
            if (mine || theirs) break;
            if (a.kind === "sheet" && pb?.f && ++planes) mine = halve(a, pb.f);
            if (!mine && b.kind === "sheet" && pa?.f && ++planes) theirs = halve(b, pa.f);
          }
          if (mine || theirs) { items.splice(mine ? i : j, 1, ...(mine || theirs)); return null; }
          // A sheet no plane cuts only grazes them: a face seen edge-on turns a hair's breadth into a long way along the view.
          if (!planes && a.kind !== "seg" && b.kind !== "seg" && a.id !== b.id) k.faults.push(`scene ${key}: ${a.id} and ${b.id} pass through each other, so neither is in front; leave a gap, or build the joined shape from pieces that only touch`);
        }
        // On the same plane, a line lies over a face, and what was built later over what was built first.
        const front = Math.abs(r.far) > tol ? r.far > 0 : rank[a.kind] !== rank[b.kind] ? rank[a.kind] > rank[b.kind] : a.n > b.n;
        after[front ? j : i].push(front ? i : j);
        before[front ? i : j]++;
        pairs.push({ under: front ? j : i, over: front ? i : j, level: Math.abs(r.far) <= tol });
      }
      const out = [], ready = items.map((_, i) => i).filter((i) => !before[i]), left = new Set(items.keys());
      while (left.size) {
        if (!ready.length) {
          // Each of these lies over the next, round in a ring. Follow one down until it comes back to itself.
          const trail = [left.values().next().value], ring = [];
          for (;;) {
            const p = pairs.find((q) => q.over === trail.at(-1) && left.has(q.under) && !q.dropped);
            ring.push(p);
            const from = trail.indexOf(p.under);
            if (from >= 0) { ring.splice(0, from); break; }
            trail.push(p.under);
          }
          // Two at the same depth have an order only by habit, so theirs gives way.
          const habit = ring.find((p) => p.level);
          if (habit) {
            habit.dropped = true;
            after[habit.under].splice(after[habit.under].indexOf(habit.over), 1);
            if (!--before[habit.over]) ready.push(habit.over);
            continue;
          }
          // Otherwise one is cut along another's face, and it all starts again. A line goes first, being the easiest to cut.
          const turns = ring.flatMap((p) => [[p.under, p.over], [p.over, p.under]]), isLine = ([me]) => items[me].kind === "seg";
          for (const [me, other] of [...turns.filter(isLine), ...turns.filter((r) => !isLine(r))]) for (const f of items[other].faces || []) {
            const halves = items.length < 1500 && halve(items[me], f);
            if (halves) { items.splice(me, 1, ...halves); return null; }
          }
          k.faults.push(`scene ${key}: ${[...new Set(ring.map((p) => items[p.over].id))].join(", ")} go round each other; move one of them`);
          ready.push([...left][0]);
        }
        // Keep one line's pieces together where nothing forces them apart, so they draw as one stroke.
        const last = out.at(-1), at = Math.max(0, ready.findIndex((i) => follows(last, items[i])));
        const i = ready.splice(at, 1)[0];
        if (!left.delete(i)) continue;
        out.push(items[i]);
        for (const j of after[i]) if (!--before[j]) ready.push(j);
      }
      return out;
    };
    let drawn = null;
    for (let i = 0; i < 400 && !drawn; i++) drawn = order();
    drawn ||= items;

    // Shade by where a face points; a page-coloured one is only tinted.
    const level = (n, plain) => { const b = Math.max(0, V.dot(n, LIGHT)), i = Math.round((1 - b) * (SHADES.length - 1)); return SHADES[plain ? Math.min(6, 2 + Math.round(i * 0.42)) : i]; };
    const fillOf = (item, n) => { const { fill, flat } = item.o, tone = fill || "paper"; return typeof tone === "string" && !tone.includes("(") && !tone.startsWith("#") ? shaded(paint(tone), flat ? 0 : level(n, tone === "paper")) : tone; };
    const d3 = (v, close = true) => "M" + v.map((p) => xy(p).join(" ")).join("L") + (close ? "Z" : "");
    const put = k.put, group = (item) => { const g = put("g", { "data-key": nextKey(item.id), "data-hit": item.o.hit, opacity: item.o.opacity }); if (item.o.data) g.fgs = item.o.data; if (item.o.note === false) g.fgs = { skip: true }; return g; };
    const child = (g, d, cls, style) => { const p = document.createElementNS(NS, "path"); p.setAttribute("d", d); if (cls) p.setAttribute("class", cls); p.setAttribute("style", style); p.setAttribute("stroke-linejoin", "round"); p.setAttribute("stroke-linecap", "round"); g.appendChild(p); return p; };
    const edge = `fill:none;stroke:`;

    for (const f of floors) {
      const [[x0, x1], [y0, y1]] = f.area || span, step = f.step || (x1 - x0) / 6, g = put("g", { "data-key": nextKey(f.key || `${key}:floor`) });
      g.fgs = { skip: true };
      let d = "";
      for (let x = Math.ceil(x0 / step - 1e-6) * step; x <= x1 + 1e-6; x += step) d += d3([look([x, y0, f.z]), look([x, y1, f.z])], false);
      for (let y = Math.ceil(y0 / step - 1e-6) * step; y <= y1 + 1e-6; y += step) d += d3([look([x0, y, f.z]), look([x1, y, f.z])], false);
      if (f.shadow !== false) for (const item of drawn) {
        const pts = item.kind === "solid" ? item.faces.flatMap((q) => q.pts) : item.kind === "ball" ? Array.from({ length: 20 }, (_, i) => V.add(item.at, [item.r * Math.cos((i * Math.PI) / 10), item.r * Math.sin((i * Math.PI) / 10), 0])) : [];
        if (pts.length) child(g, d3(hullOf(pts.map(([x, y, z]) => [x + (z - f.z) * 0.3, y + (z - f.z) * 0.18])).map(([x, y]) => look([x, y, f.z]))), null, `fill:var(--shade);stroke:none;opacity:.07`);
      }
      child(g, d, "sub", `${edge}var(--faint);stroke-opacity:1`);
    }
    for (let i = 0; i < drawn.length; i++) {
      const item = drawn[i], op = item.o, stroke = paint(op.stroke || "ink");
      if (item.kind === "seg") {
        const v = [item.v[0], item.v[1]];
        while (follows(drawn[i], drawn[i + 1])) v.push(drawn[++i].v[1]);
        const d = d3(v, false), n = child(group(item), d, `${op.line || "main"}${op.dashed ? " dashed" : ""}`, edge + stroke);
        if (op.dashed) wholeDashes(n, d, k.paper);
      } else if (item.kind === "dot") {
        const [x, y] = xy(item.v), g = group(item);
        if (item.from) {
          const [fx, fy] = xy(look(item.from)), a = Math.atan2(y - fy, x - fx), h = k.paper ? 5 : 6.5, p = (t) => `${fixed(x - h * Math.cos(a + t))} ${fixed(y - h * Math.sin(a + t))}`;
          // Seen end-on an arrow is a point: a head there would aim at nothing.
          if (Math.hypot(x - fx, y - fy) > h) child(g, `M${p(0.42)}L${x} ${y}L${p(-0.42)}`, op.line, edge + stroke);
        } else { const r = op.r || 2.6; child(g, `M${fixed(x - r)} ${y}a${r} ${r} 0 1 0 ${2 * r} 0a${r} ${r} 0 1 0 ${-2 * r} 0Z`, op.ring ? "main" : null, op.ring ? `fill:var(--paper);stroke:${stroke}` : `fill:${paint(op.fill || op.stroke || "ink")};stroke:none`); }
      } else if (item.kind === "ball") {
        const [x, y] = xy(item.v), r = fixed(item.r * scale), g = group(item), id = `${gradientSpace(k)}g${i}`, grad = gradient(g, "radialGradient", id, { cx: x - r * 0.38, cy: y - r * 0.45, r: r * 1.45 });
        const plain = !op.fill || op.fill === "paper";
        (plain ? [0, 0, 6, 18] : [-24, -12, 6, 30]).forEach((n, j) => stopAt(grad, [0, 0.3, 0.7, 1][j], shaded(paint(op.fill || "paper"), n)));
        child(g, `M${fixed(x - r)} ${y}a${r} ${r} 0 1 0 ${2 * r} 0a${r} ${r} 0 1 0 ${-2 * r} 0Z`, "measure", `fill:url(#${id});stroke:${stroke}`);
      } else {
        const g = group(item), shown = item.faces.filter((f) => f.v && f.v.length > 2 && !f.inner && (item.kind !== "solid" || f.front));
        const strip = item.round && !item.halved ? shown.filter((f) => f.strip != null) : [];
        if (strip.length) {
          // The turned side of a cylinder is one shape with one gradient, not a fan of slices.
          strip.sort((a, b) => a.strip - b.strip);
          const gap = strip.findIndex((f, j) => j && f.strip - strip[j - 1].strip > 1), run = gap > 0 ? [...strip.slice(gap), ...strip.slice(0, gap)] : strip, id = `${gradientSpace(k)}g${i}`;
          const c = run.map((f) => xy(V.mean(f.v))), a = c[0], b = c.at(-1), len = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2 || 1;
          let fill = fillOf(item, run[0].seenN);
          if (run.length > 1 && !op.flat) {
            const grad = gradient(g, "linearGradient", id, { x1: a[0], y1: a[1], x2: b[0], y2: b[1] });
            run.forEach((f, j) => stopAt(grad, clamp(((c[j][0] - a[0]) * (b[0] - a[0]) + (c[j][1] - a[1]) * (b[1] - a[1])) / len, 0, 1), fillOf(item, f.seenN)));
            fill = `url(#${id})`;
          }
          const hull = hullOf(run.flatMap((f) => f.v)), whole = run.length === (op.sides || 36);
          child(g, d3(hull), "measure", `fill:${fill};stroke:${op.edge === false ? "none" : stroke}`);
          for (const f of shown.filter((f) => f.strip == null)) child(g, d3(f.v), "measure", `fill:${fillOf(item, f.seenN)};stroke:${op.edge === false || whole ? "none" : stroke}`);
          continue;
        }
        const edges = new Map();
        for (const f of shown) {
          const fill = item.glass ? paint(op.fill || "ink") : fillOf(item, f.seenN);
          if (op.fill !== "none") child(g, d3(f.v), item.glass ? null : "seam", `fill:${fill};stroke:${item.glass ? "none" : fill}${item.glass ? ";opacity:.09" : ""}`);
          f.v.forEach((p, j) => {
            if (!f.edges[j]) return;
            const q = f.v[(j + 1) % f.v.length], id = outlineKey(p, q);
            edges.set(id, { p, q, n: (edges.get(id)?.n || 0) + 1 });
          });
        }
        if (op.edge === false) continue;
        const list = [...edges.values()], inner = list.filter((e) => e.n > 1), outer = list.filter((e) => e.n === 1), lines = (l) => l.map((e) => d3([e.p, e.q], false)).join("");
        const back = item.glass && !item.faces[0].front;
        if (inner.length) child(g, lines(inner), "sub", edge + stroke);
        if (outer.length) child(g, lines(outer), op.line || (back || op.mesh ? "sub" : "measure"), edge + stroke);
      }
    }

    // Words last, so nothing turns in front of them.
    for (const d of dims) {
      const [a, b] = [xy(look(d.a)), xy(look(d.b))], ext = [xy(look(d.from[0])), xy(look(d.from[1]))];
      [[ext[0], a], [ext[1], b]].forEach(([p, q], i) => Math.hypot(p[0] - q[0], p[1] - q[1]) > 3 && k.line(`${d.id}:ext${i}`, ...p, ...q, { line: "sub", note: false }));
      if (Math.hypot(a[0] - b[0], a[1] - b[1]) > (k.paper ? 9 : 14)) k.dim(d.id, ...a, ...b, d.text, { halo: true, tone: d.tone, side: d.side, data: d.data });
    }
    const hidden = (p) => drawn.some((item) => item.parts.some((q) => q.poly.every((c, i) => { const e = q.poly[(i + 1) % q.poly.length]; return (e[0] - c[0]) * (p[1] - c[1]) - (e[1] - c[1]) * (p[0] - c[0]) >= 0; }) && q.depth(p[0], p[1]) > p[2] + tol * 3 && !item.glass));
    let below = 0;
    const spots = labels.map((l) => { const v = look(l.p); return { ...l, v, at: xy(v), hid: hidden(v) }; });
    if (listed) {
      // A narrow page has no room beside the scene: numbers on it, names under it.
      let lx = o.x, ly = o.y + o.h + (k.paper ? 9 : 14);
      spots.forEach((l, i) => {
        k.circle(`${l.id}:tag`, ...l.at, k.paper ? 5.6 : 8, { fill: "paper", stroke: l.tone || "ink", line: l.hid ? "sub" : "measure", note: false });
        k.text(`${l.id}:n`, l.at[0], l.at[1] + (k.paper ? 3.3 : 4), i + 1, { anchor: "middle", tone: l.hid ? "muted" : "key" });
        const w = k.measure(l.text, "say") + 20;
        if (lx > o.x && lx + w > o.x + o.w) { lx = o.x; ly += k.paper ? 12 : 19; }
        k.text(`${l.id}:n2`, lx, ly, i + 1, { tone: "muted" });
        k.text(`${l.id}:label`, lx + (k.paper ? 9 : 13), ly, l.text, { class: "say", tone: l.tone, hit: l.hit });
        lx += w + (k.paper ? 4 : 14);
      });
      below = ly - o.y - o.h + 6;
    } else {
      // Names over the scene, pushed apart along one line.
      const row = spots.filter((l) => l.side === "top").map((l) => ({ ...l, half: k.measure(l.text, "say") / 2 })).sort((a, b) => a.at[0] - b.at[0]);
      row.forEach((l, i) => { l.x = Math.max(l.at[0], i ? row[i - 1].x + row[i - 1].half + l.half + 14 : o.x + l.half); });
      for (let i = row.length - 1, end = o.x + o.w; i >= 0; i--) { row[i].x = Math.min(row[i].x, end - row[i].half); end = row[i].x - row[i].half - 14; }
      for (const l of row) {
        k.path(`${l.id}:lead`, `M${fixed(l.x)} ${fixed(o.y + (k.paper ? 13 : 17))}L${l.at[0]} ${l.at[1]}`, { line: l.hid ? "ref" : "measure", stroke: l.tone || "ink", opacity: 0.7, note: false });
        k.circle(`${l.id}:end`, ...l.at, 1.8, l.hid ? { fill: "paper", stroke: l.tone || "ink", line: "measure", note: false } : { fill: l.tone || "ink", note: false });
        k.text(`${l.id}:label`, l.x, o.y + (k.paper ? 9 : 12), l.text, { anchor: "middle", class: "say", tone: l.tone || "ink", hit: l.hit });
      }
      const lineH = (l) => (l.note ? 31 : 17) * (k.paper ? 0.78 : 1);
      for (const [side, x] of [[-1, o.x + sides[0] - 12], [1, o.x + o.w - sides[1] + 12]]) {
        const mine = spots.filter((l) => {
          if (l.side === "top") return false;
          // Which side a name is on only changes well past the middle, so it does not flicker there.
          const id = `side ${l.id}`, want = l.side ? (l.side === "left" ? -1 : 1) : !sides[0] ? 1 : !sides[1] ? -1 : l.at[0] < ox ? -1 : 1, was = k.memo.get(id);
          if (!was || k.paper || l.side || Math.abs(l.at[0] - ox) > 14) k.memo.set(id, want);
          return k.memo.get(id) === side;
        }).sort((a, b) => a.at[1] - b.at[1]);
        let y = o.y;
        for (const l of mine) { l.y = Math.max(y, l.at[1] - 6); y = l.y + lineH(l) + 4; }
        // Too low at the end: push the stack back up.
        for (let i = mine.length - 1, floor = o.y + o.h; i >= 0; i--) { mine[i].y = Math.min(mine[i].y, floor - lineH(mine[i])); floor = mine[i].y - 4; }
        for (const l of mine) {
          const ty = k.ease(`${l.id}:y${side}`, l.y), anchor = side < 0 ? "end" : "start", lx = x - side * 5, bend = lx - side * Math.min(18, Math.abs(l.at[0] - lx) * 0.4);
          k.path(`${l.id}:lead`, `M${fixed(lx)} ${fixed(ty + 7)}L${fixed(bend)} ${fixed(ty + 7)}L${l.at[0]} ${l.at[1]}`, { line: l.hid ? "ref" : "measure", stroke: l.tone || "ink", opacity: 0.7, note: false });
          k.circle(`${l.id}:end`, ...l.at, 1.8, l.hid ? { fill: "paper", stroke: l.tone || "ink", line: "measure", note: false } : { fill: l.tone || "ink", note: false });
          k.text(`${l.id}:label`, x, ty + 11 * (k.paper ? 0.9 : 1), l.text, { anchor, class: "say", tone: l.tone || "ink", hit: l.hit });
          if (l.note) k.text(`${l.id}:note`, x, ty + 25 * (k.paper ? 0.82 : 1), l.note, { anchor, tone: "muted" });
        }
      }
    }
    return { at: (p) => xy(look(p)), hidden: (p) => hidden(look(p)), h: o.h + below, scale };
  };
}

// Seen square on, points of one edge differ by rounding noise alone, and sorting by that noise loses a corner.
const hullOf = (pts) => {
  const p = pts.map((q) => q.map((v) => +v.toFixed(9))).sort((a, b) => a[0] - b[0] || a[1] - b[1]), half = (l) => l.reduce((h, c) => { while (h.length > 1 && (h.at(-1)[0] - h.at(-2)[0]) * (c[1] - h.at(-2)[1]) - (h.at(-1)[1] - h.at(-2)[1]) * (c[0] - h.at(-2)[0]) <= 1e-12) h.pop(); return [...h, c]; }, []);
  return [...half(p).slice(0, -1), ...half(p.reverse()).slice(0, -1)];
};
