// The annotation layer over a web figure: circle, arrow or point, each read back as the data it is about.
// Reads what each mark stands for from `node.fgs`, which the kit sets as it draws.
const WORDS = { look: "Look", circle: "Circle", arrow: "Arrow", point: "Point", done: "Send notes", one: "Send 1 note", many: "Send {n} notes", sent: "Sent",
  unheard: "Saved. The agent is not waiting now, so tell it you are done.", del: "Delete", undel: "Restore", gone: "Deleted",
  empty: "No notes yet. Pick circle, arrow or point and draw on the figure.", start: "Pick circle, arrow or point, then draw on any figure.", ask: "What should change? Enter saves", unsaid: "no words yet",
  blank: "empty space", lost: "this data is not on the figure now", at: "drawn at {v}", more: "{n} more", failed: "Not saved: the page has stopped. Ask the agent to open it.", square: "square {n}", head: "column head" };
const say = (key, vars = {}) => WORDS[key].replace(/\{(\w+)\}/g, (_, v) => vars[v]);
const button = (text, press, cls) => {
  const b = document.createElement("button");
  if (cls) b.className = cls;
  b.type = "button";
  b.textContent = text;
  b.addEventListener("click", (e) => { e.stopPropagation(); press(); });
  return b;
};

const round = (v) => +(+v).toPrecision(4);
const hull = (points) => {
  const xs = points.map((p) => p[0]), ys = points.map((p) => p[1]);
  return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
};
const corners = ([a, b, c, d]) => [[a, b], [c, d]];
const inside = ([x, y], poly) => {
  let c = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i], [xj, yj] = poly[j];
    if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) c = !c;
  }
  return c;
};

// Every mark on the figure, or cell of the table, a note could be about.
function targetsOf(surface) {
  const frame = surface.getBoundingClientRect(), page = surface.tagName !== "svg";
  return [...surface.querySelectorAll("[data-key]")].filter((n) => !n.fgs?.skip).map((n) => {
    const b = n.getBoundingClientRect(), box = [b.left - frame.left, b.top - frame.top, b.right - frame.left, b.bottom - frame.top];
    return { key: n.getAttribute("data-key"), data: n.fgs || null, text: n.tagName === "text" || page ? n.textContent : null, box, zone: n.fgsZone || (page ? box : null) };
  });
}

// One target as the record names it. `points` are the curve samples caught; `spot` is where a big mark was touched.
function describe(t, points, spot) {
  if (t.data?.kind === "curve") {
    const { series, xl, yl } = t.data, range = (i) => [round(Math.min(...points.map((p) => p[i]))), round(Math.max(...points.map((p) => p[i])))];
    return { key: t.key, kind: "curve", series, x: range(2), y: range(3), xl, yl };
  }
  if (t.data) return { key: t.key, ...t.data };
  const out = { key: t.key, ...(t.text != null && { text: t.text }) };
  const [a, b, c, d] = t.box;
  if (spot && c - a > 40 && d - b > 40) out.region = spot.map(([x, y]) => [round(Math.min(1, Math.max(0, (x - a) / (c - a)))), round(Math.min(1, Math.max(0, (y - b) / (d - b))))]);
  return out;
}

// What a mark is about: what a circle holds, or the nearest thing to a point or an arrow's tip.
function resolve(mark, pts, targets) {
  const curve = (t) => t.data?.kind === "curve";
  if (mark === "circle") {
    const box = hull(pts), found = [];
    for (const t of targets) {
      if (curve(t)) {
        const held = t.data.pts.filter((p) => inside(p, pts));
        if (held.length) found.push({ t, item: describe(t, held) });
      } else {
        const [a, b, c, d] = t.box;
        if (inside([(a + c) / 2, (b + d) / 2], pts) && c - a < (box[2] - box[0]) * 1.5 && d - b < (box[3] - box[1]) * 1.5) found.push({ t, item: describe(t) });
      }
    }
    const data = found.filter((f) => f.t.data);
    // Axis ticks and column heads caught along with the values only add noise.
    const meant = data.filter((f) => !["tick", "header"].includes(f.t.data.kind));
    // An unnamed column, such as a row's index, adds nothing when the same row was caught in a named one.
    const values = meant.filter((f) => f.t.data.column !== "" || !meant.some((g) => g !== f && g.t.data.row === f.t.data.row && g.t.data.column));
    const kept = values.length ? values : data.length ? data : found;
    if (kept.length) return kept.map((f) => f.item);
  }
  const at = mark === "circle" ? [pts.reduce((s, p) => s + p[0], 0) / pts.length, pts.reduce((s, p) => s + p[1], 0) / pts.length] : pts.at(-1);
  let best = null;
  for (const t of targets) {
    const [a, b, c, d] = t.zone || t.box;
    let far, near = null;
    if (curve(t)) {
      for (const p of t.data.pts) {
        const e = Math.hypot(p[0] - at[0], p[1] - at[1]);
        if (far === undefined || e < far) { far = e; near = p; }
      }
    } else far = Math.hypot(Math.max(a - at[0], 0, at[0] - c), Math.max(b - at[1], 0, at[1] - d));
    if (far === undefined || far > 44) continue;
    // A mark that stands for data wins over decoration a few units closer; among equals, the smaller one.
    const score = far - (t.data ? 6 : 0), area = curve(t) ? 0 : (c - a) * (d - b);
    if (!best || score < best.score - 0.01 || (Math.abs(score - best.score) <= 0.01 && area < best.area)) best = { t, near, score, area };
  }
  if (!best) return [];
  const box = hull(pts);
  return [describe(best.t, [best.near], mark === "circle" ? corners(box) : [at])];
}

// What makes each kind the same data after the figure is drawn again. Keys count positions, and a removed row or
// curve moves every later one up, so the names decide and the key only settles a tie.
const NAMES = { curve: ["series"], point: ["series", "x"], cell: ["row", "column"], header: ["column"], tick: ["axis", "value"], part: ["part"], square: ["index", "of"] };

// The mark that now stands for one recorded item, or nothing: never one that stands for other data.
function find(item, targets) {
  const named = NAMES[item.kind], here = targets.find((t) => t.key === item.key);
  if (!named) return item.text == null || here?.text === item.text ? here : targets.find((t) => !t.data && t.text === item.text) ?? here;
  const same = (t) => t?.data?.kind === item.kind && named.every((f) => t.data[f] === item[f]) && t.key.split(":")[0] === item.key.split(":")[0];
  if (same(here)) return here;
  // A column may be renamed under a row that stays; the reverse would hand the note to a neighbouring row.
  return targets.find(same) ?? (item.kind === "cell" && here?.data?.kind === "cell" && here.data.row === item.row ? here : undefined);
}

// The box, on the figure as drawn now, of the data a note names. Null when none of it is drawn.
function anchor(on, targets) {
  const points = [];
  for (const item of on) {
    const t = find(item, targets);
    if (!t) continue;
    if (t.data?.kind === "curve" && item.x) {
      const slack = (item.x[1] - item.x[0]) * 0.001 + Math.abs(item.x[1]) * 0.001;
      let held = t.data.pts.filter((p) => p[2] >= item.x[0] - slack && p[2] <= item.x[1] + slack);
      if (!held.length) held = [t.data.pts.reduce((a, p) => (Math.abs(p[2] - item.x[0]) < Math.abs(a[2] - item.x[0]) ? p : a))];
      points.push(...held);
    } else if (item.region) {
      const [a, b, c, d] = t.box;
      points.push(...item.region.map(([x, y]) => [a + x * (c - a), b + y * (d - b)]));
    } else points.push(...corners(t.box));
  }
  return points.length ? hull(points) : null;
}

// Whether the data a note names still reads the same, which is how a slider note knows it may show at another value.
const unchanged = (on, targets) => on.length > 0 && on.every((item) => {
  const t = find(item, targets);
  return t && Object.entries(t.data || {}).every(([k, v]) => k === "pts" || item[k] === v);
});

// The stored stroke, moved from the box its data had when drawn to the box it has now.
function place(note, W, H, targets) {
  const pts = note.at.map(([x, y]) => [x * W, y * H]);
  const now = note.box && anchor(note.on, targets);
  if (!now) return pts;
  const was = [note.box[0] * W, note.box[1] * H, note.box[2] * W, note.box[3] * H];
  const scale = (i) => (was[i + 2] - was[i] > 6 && now[i + 2] - now[i] > 6 ? Math.min(5, Math.max(0.2, (now[i + 2] - now[i]) / (was[i + 2] - was[i]))) : 1);
  const sx = scale(0), sy = scale(1), mid = (b, i) => (b[i] + b[i + 2]) / 2;
  const move = ([x, y]) => [mid(now, 0) + (x - mid(was, 0)) * sx, mid(now, 1) + (y - mid(was, 1)) * sy];
  if (note.mark !== "arrow") return pts.map(move);
  // An arrow's tip follows its data; the tail keeps its length, or a resized column would fling it away.
  const tip = pts.at(-1), to = move(tip);
  return pts.map(([x, y]) => [x - tip[0] + to[0], y - tip[1] + to[1]]);
}

// The tools a hand draws with, one row for all the figures it is given. more(figures) adds what a page has beside them.
function makePen(bar, more = () => []) {
  const figures = [];
  const pen = {
    tool: "look",
    figures,
    // Figures come in the order their pictures load, which is not the order they stand in.
    add(figure) { figures.push(figure); figure.root.dataset.tool = pen.tool; pen.show(); },
    use(tool) {
      pen.tool = tool;
      for (const f of figures) { f.close(); f.root.dataset.tool = tool; }
      pen.show();
    },
    show() {
      bar.textContent = "";
      for (const t of ["look", "circle", "arrow", "point"]) {
        const b = button(say(t), () => pen.use(t));
        b.dataset.tool = t;
        b.setAttribute("aria-pressed", t === pen.tool);
        bar.append(b);
      }
      bar.append(...more(figures));
    },
  };
  // An open note's box takes Escape first.
  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape") return;
    const busy = figures.find((f) => f.open());
    if (busy) busy.close(); else pen.use("look");
  });
  pen.show();
  return pen;
}

// The page `notes` serves: one pen for every figure on it. Each figure's notes come from its own file and go back to
// it as they change, and all of them are sent together.
function openDesk(bar) {
  let version = null, saved = [], status = "", queue = Promise.resolve();
  const unsaved = new Set();
  const ask = (where, body) => fetch(where, body == null ? {} : { method: "POST", body }).then((r) => { if (!r.ok) throw new Error(r.status); return r; });
  const read = () => ask("notes").then((r) => r.json());
  const pen = makePen(bar, (figures) => {
    const n = figures.reduce((sum, f) => sum + f.get().notes.length, 0);
    const words = document.createElement("span");
    words.className = "status";
    words.setAttribute("role", "status");
    words.textContent = status ? say(status) : n ? "" : say("start");
    words.classList.toggle("wrong", status === "failed");
    const sent = status === "sent" || status === "unheard";
    return [words, button(n > 1 ? say("many", { n }) : say(n ? "one" : "done"), send, n && !sent ? "done next" : "done")];
  });
  const tell = (now) => { if (now !== status) { status = now; pen.show(); } };
  // One request at a time, so an older list never lands on top of a newer one.
  const save = () => (queue = queue.catch(() => {}).then(async () => {
    for (const f of [...unsaved]) {
      unsaved.delete(f);
      try { await ask(`${f.place}/save`, JSON.stringify(f.get())); } catch (e) { unsaved.add(f); throw e; }
    }
  }));
  async function send() {
    for (const f of pen.figures) f.close();
    try {
      await save();
      tell(await (await ask("send", "")).json() ? "sent" : "unheard");
    } catch { tell("failed"); }
  }
  // Coming back to the page: the agent may have drawn the figures again or cleared the notes, or another device added some.
  const sync = async () => {
    const now = await read().catch(() => null);
    if (!now || unsaved.size || pen.figures.some((f) => f.open())) return;
    if (now.version !== version) return location.reload();
    for (const f of pen.figures) if (JSON.stringify(now.saved[f.place]?.notes ?? []) !== JSON.stringify(f.get().notes)) f.load(now.saved[f.place]);
    pen.show();
  };
  return {
    pen,
    saved: (place) => saved[place],
    async ready() {
      ({ version, saved } = await read());
      addEventListener("focus", sync);
    },
    changed(figure) {
      unsaved.add(figure);
      status = "";
      pen.show();
      save().catch(() => tell("failed"));
    },
  };
}

// figure: {value(), set(v), size(), targets(), stage, tools, listing} from the page. Without a desk the figure has its own
// row of tools, and a host page keeps the notes.
function mountNotes(root, spec, figure, desk) {
  const { stage, tools, listing: list, size } = figure, ink = stage.appendChild(document.createElementNS(NS, "svg")), pop = stage.appendChild(document.createElement("div"));
  ink.setAttribute("class", "ink");
  pop.className = "pop";
  pop.hidden = true;
  const field = pop.appendChild(document.createElement("input")), erase = pop.appendChild(document.createElement("button"));
  field.type = "text";
  erase.type = "button";
  let store = makeStore(desk ? desk.saved(spec.notes.desk) : spec.notes.saved), live = null, picked = null, hot = null;
  const value = () => figure.value();
  const make = (tag, attrs = {}, parent, text) => {
    const n = document.createElementNS(NS, tag);
    for (const a in attrs) n.setAttribute(a, attrs[a]);
    if (text != null) n.textContent = text;
    parent.appendChild(n);
    return n;
  };
  const html = (tag, cls, text) => {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  };
  const packed = () => store.pack(spec.figure, size()[0] >= 560 ? "wide" : "narrow");

  const changed = () => {
    if (desk) return desk.changed(self);
    const detail = packed();
    document.dispatchEvent(new CustomEvent("figure-notes", { detail }));
    if (parent !== window) parent.postMessage({ type: "figure-notes", value: detail }, "*");
  };

  // Where each note sits now. No place while the slider shows other data than it was drawn on, or once its data is
  // gone from the figure: the old spot may hold something else by then.
  const spots = () => {
    const [W, H] = size(), targets = figure.targets();
    return store.notes.map((note) => {
      const elsewhere = note.value != null && note.value !== value() && !unchanged(note.on, targets);
      const lost = !elsewhere && note.on.length > 0 && !anchor(note.on, targets);
      return { note, pts: elsewhere || lost ? null : place(note, W, H, targets), lost };
    });
  };
  const smooth = (p) => {
    const n = p.length, f = (v) => v.toFixed(1);
    if (n < 3) return "M" + p.map((q) => q.map(f).join(" ")).join("L");
    let d = `M${f((p[n - 1][0] + p[0][0]) / 2)} ${f((p[n - 1][1] + p[0][1]) / 2)}`;
    for (let i = 0; i < n; i++) {
      const q = p[(i + 1) % n];
      d += `Q${f(p[i][0])} ${f(p[i][1])} ${f((p[i][0] + q[0]) / 2)} ${f((p[i][1] + q[1]) / 2)}`;
    }
    return d;
  };
  const shape = (mark, p, drawing) => {
    const line = (q) => "M" + q.map((x) => x.map((v) => v.toFixed(1)).join(" ")).join("L");
    if (mark === "circle") return drawing ? line(p) : smooth(p);
    if (mark !== "arrow" || p.length < 2) return "";
    const a = p[0], b = p.at(-1), w = Math.atan2(b[1] - a[1], b[0] - a[0]), head = (s) => [b[0] - 8 * Math.cos(w + s), b[1] - 8 * Math.sin(w + s)];
    return line([a, b]) + line([head(0.5), b, head(-0.5)]);
  };
  const tagAt = (mark, p) => {
    const [W] = size();
    let at = p[0];
    if (mark === "circle") { const t = p.reduce((a, q) => (q[1] - q[0] * 0.6 < a[1] - a[0] * 0.6 ? q : a)); at = [t[0] + 7, t[1] - 7]; }
    if (mark === "point") at = [p[0][0] + 12, p[0][1] - 11];
    return [Math.min(W - 9, Math.max(9, at[0])), Math.max(9, at[1])];
  };

  function paint() {
    const [W, H] = size();
    ink.setAttribute("viewBox", `0 0 ${W} ${H}`);
    ink.setAttribute("width", W);
    ink.setAttribute("height", H);
    ink.textContent = "";
    const lit = picked ?? hot;
    for (const { note, pts } of spots()) {
      if (!pts) continue;
      const on = note.n === lit, g = make("g", { "data-n": note.n, opacity: lit && !on ? 0.35 : 1 }, ink), d = shape(note.mark, pts);
      if (d) {
        make("path", { d, class: "stroke" + (on ? " on" : "") }, g);
        make("path", { d, class: "grab" }, g);
      } else make("circle", { cx: pts.at(-1)[0], cy: pts.at(-1)[1], r: on ? 4.4 : 3.4, class: "dot" }, g);
      const [x, y] = tagAt(note.mark, pts);
      make("circle", { cx: x, cy: y, r: 8.5, class: "tag" }, g);
      make("text", { x, y: y + 4, "text-anchor": "middle" }, g, note.n);
      make("circle", { cx: x, cy: y, r: 15, class: "grab tagarea" }, g);
    }
    if (live) {
      const d = shape(live.mark, live.pts, true);
      if (d) make("path", { d, class: "stroke" }, ink);
      else make("circle", { cx: live.pts.at(-1)[0], cy: live.pts.at(-1)[1], r: 3.4, class: "dot" }, ink);
    }
    for (const row of list.querySelectorAll("[data-n]")) row.classList.toggle("on", +row.dataset.n === lit);
  }

  const words = (item) => {
    const span = (r) => [...new Set(r.map((v) => +v.toPrecision(2)))].join("–");
    // A record keeps a name as figure.js wrote it, "$\tau$" and all, since a redraw matches on it. `text` was read off the figure, already set.
    item = Object.fromEntries(Object.entries(item).map(([k, v]) => [k, typeof v === "string" && k !== "text" && k !== "key" ? plainOf(v) : v]));
    if (item.kind === "curve") return `${item.series} ${item.xl || "x"} ${span(item.x)}, ${item.yl || "y"} ${span(item.y)}`;
    if (item.kind === "header") return item.column || say("head");
    if (item.kind === "cell") return `${[item.row, item.column].filter(Boolean).join(" · ")}: ${item.value}`;
    if (item.kind === "tick") return `${item.of} ${item.value}`;
    if (item.kind === "part") return `${item.part}: ${item.value}`;
    if (item.kind === "square") return `${item.key.split(":")[0]} ${say("square", { n: item.index + 1 })}`;
    return item.text ?? item.key;
  };

  function rows() {
    list.textContent = "";
    const seen = spots().map((s) => [s.note.n, s]);
    if (store.gone) seen.push([store.gone.n, null]);
    seen.sort((a, b) => a[0] - b[0]);
    // A desk says it once, beside the tools.
    if (!seen.length && !desk) list.append(html("p", "none", say("empty")));
    for (const [n, spot] of seen) {
      const row = html("div");
      row.append(html("b", "", n));
      if (!spot) {
        row.className = "gone";
        row.append(html("span", "", say("gone")), button(say("undel"), () => { store.restore(); refresh(); changed(); }));
        list.append(row);
        continue;
      }
      const { note, pts, lost } = spot, names = note.on.slice(0, 3).map(words).join("；");
      let about = `${say(note.mark)}  ${names || say("blank")}${note.on.length > 3 ? "；" + say("more", { n: note.on.length - 3 }) : ""}`;
      if (!pts && !lost) about += `（${say("at", { v: note.value + (spec.slider?.unit || "") })}）`;
      if (lost) about += `（${say("lost")}）`;
      row.dataset.n = n;
      row.tabIndex = 0;
      row.append(html("span", "", about), button(say("del"), () => drop(n)), html("q", "", note.say || say("unsaid")));
      row.addEventListener("click", () => pick(n, false));
      row.addEventListener("pointerenter", (e) => { if (e.pointerType !== "touch") { hot = n; paint(); } });
      row.addEventListener("pointerleave", () => { hot = null; paint(); });
      row.addEventListener("keydown", (e) => {
        if (e.target !== row) return;
        if (e.key === "Enter") { e.preventDefault(); pick(n, true); }
        if (e.key === "Delete" || e.key === "Backspace") { e.preventDefault(); drop(n); }
      });
      list.append(row);
    }
  }

  const refresh = () => { rows(); paint(); };
  // A hidden field keeps the focus, and would go on taking the Escape meant for the figure.
  const hide = () => { picked = null; pop.hidden = true; field.blur(); };
  const close = () => {
    if (picked == null) return;
    hide();
    refresh();
  };
  const drop = (n) => {
    if (picked === n) hide();
    hot = null;
    store.remove(n);
    refresh();
    changed();
  };
  function pick(n, type) {
    const note = store.notes.find((m) => m.n === n);
    if (!note) return;
    picked = n;
    hot = null;
    const spot = () => spots().find((s) => s.note === note);
    if (note.value != null && note.value !== value() && !spot().pts && !spot().lost) figure.set(note.value);
    const [W, H] = size(), box = hull(spot().pts ?? note.at.map(([x, y]) => [x * W, y * H]));
    pop.hidden = false;
    // On a phone a box over the figure hides what the next finger wants, so it sits under it.
    pop.classList.toggle("under", W < 560);
    pop.style.left = Math.max(0, Math.min(W - pop.offsetWidth, box[0])) + "px";
    pop.style.top = box[3] + 12 + "px";
    field.value = note.say || "";
    refresh();
    if (type) field.focus({ preventScroll: true });
  }

  field.addEventListener("input", () => {
    store.say(picked, field.value);
    const q = list.querySelector(`[data-n="${picked}"] q`);
    if (q) q.textContent = field.value || say("unsaid");
    changed();
  });
  field.addEventListener("keydown", (e) => {
    // Enter also ends an input method's composition, which is not the end of the sentence.
    if ((e.key === "Enter" && !e.isComposing) || e.key === "Escape") { e.preventDefault(); e.stopPropagation(); close(); }
  });
  erase.textContent = say("del");
  erase.addEventListener("click", () => drop(picked));
  field.placeholder = say("ask");

  const at = (e) => {
    const r = ink.getBoundingClientRect();
    return [e.clientX - r.left, e.clientY - r.top];
  };
  // Capture, so a stroke being drawn never doubles as a tap on the figure; plain pointing still reaches it.
  stage.addEventListener("pointerdown", (e) => {
    if (pop.contains(e.target) || e.button > 0) return;
    if (live) return e.stopPropagation();
    if (e.target.fgsGrip) return close();
    const mine = e.target.closest?.("svg.ink [data-n]");
    if (mine) {
      e.preventDefault();
      e.stopPropagation();
      return pick(+mine.dataset.n, e.pointerType !== "touch");
    }
    const was = picked;
    close();
    if (pen.tool === "look") return;
    e.preventDefault();
    e.stopPropagation();
    live = { id: e.pointerId, mark: pen.tool, pts: [at(e)], closing: was != null };
    stage.setPointerCapture(e.pointerId);
    paint();
  }, true);
  stage.addEventListener("pointermove", (e) => {
    if (!live || e.pointerId !== live.id) return;
    const p = at(e), last = live.pts.at(-1);
    if (Math.hypot(p[0] - last[0], p[1] - last[1]) > 2) { live.pts.push(p); paint(); }
  });
  stage.addEventListener("pointerup", (e) => {
    if (!live || e.pointerId !== live.id) return;
    const { pts, closing } = live;
    let { mark } = live;
    live = null;
    const b = hull(pts);
    if (Math.hypot(b[2] - b[0], b[3] - b[1]) < 10) {
      // A tap that only meant to put the open note away, unless points are what is being placed.
      if (closing && mark !== "point") return paint();
      mark = "point";
    }
    // A closed stroke ends where it began; keeping both ends would put a corner in the smoothed ring.
    const ring = pts.filter((q, i) => i < pts.length / 2 || Math.hypot(q[0] - pts[0][0], q[1] - pts[0][1]) > 6);
    const step = Math.max(1, Math.ceil(ring.length / 14));
    const kept = mark === "circle" ? ring.filter((_, i) => i % step === 0) : mark === "arrow" ? [pts[0], pts.at(-1)] : [pts.at(-1)];
    const [W, H] = size(), targets = figure.targets(), // The whole ring, not the few points kept for drawing it, decides what it holds.
    on = resolve(mark, mark === "circle" ? ring : kept, targets), box = anchor(on, targets);
    const norm = ([x, y]) => [+(x / W).toFixed(4), +(y / H).toFixed(4)];
    const note = store.add({ mark, on, say: "", at: kept.map(norm), ...(box && { box: corners(box).flatMap(norm) }), ...(value() != null && { value: value() }) });
    refresh();
    changed();
    pick(note.n, true);
  });
  stage.addEventListener("pointercancel", () => { live = null; paint(); });
  document.addEventListener("pointerdown", (e) => { if (!stage.contains(e.target) && !list.contains(e.target)) close(); });

  const load = (saved) => {
    store = makeStore(saved);
    hide();
    refresh();
  };
  const self = { root, place: spec.notes.desk, get: packed, load, close, open: () => picked != null }, pen = desk ? desk.pen : makePen(figure.tools);
  pen.add(self);
  if (!desk) {
    window.figureNotes = { get: packed, load };
    addEventListener("message", (e) => { if (e.source === parent && parent !== window && e.data?.type === "figure-notes-load") load(e.data.value); });
  }

  let shown = "";
  return () => {
    paint();
    // Pointing redraws the figure many times a second; the list only changes with the data or the slider.
    const key = `${value()} ${size()}`;
    if (key !== shown) { shown = key; rows(); }
  };
}
