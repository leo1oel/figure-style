// Runs one figure in a page: tabs, slider, play, turning and reading on the web; one still, or panels, on paper.
const PAGE_WORDS = { play: "Play", pause: "Pause", reset: "Turn back", table: "Table", graph: "Figure", turn: "Drag to turn, or use the arrow keys", hold: "Swipe to turn" };
// How long a click's change takes to get there, in ms.
const GLIDE = 180;
const PLAY_ICON = "M4 2.5L12.5 8L4 13.5Z", PAUSE_ICON = "M4 3h2.6v10H4ZM9.4 3H12v10H9.4Z";

// Where the ground is the page's own variable, only the browser knows whether it is dark, and it changes with the page's theme.
function followGround(root) {
  const g = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
  const look = () => {
    g.clearRect(0, 0, 1, 1);
    g.fillStyle = getComputedStyle(root).backgroundColor;
    g.fillRect(0, 0, 1, 1);
    const [r, gr, b] = [...g.getImageData(0, 0, 1, 1).data].map((v) => (v / 255 <= 0.04045 ? v / 255 / 12.92 : ((v / 255 + 0.055) / 1.055) ** 2.4));
    // The same line colour.py draws between a pale ground and a dark one.
    const dark = 0.2126 * r + 0.7152 * gr + 0.0722 * b < 0.179;
    if (dark !== root.hasAttribute("data-dark")) root.toggleAttribute("data-dark", dark);
  };
  const seen = new MutationObserver(look);
  // The figure's own marks change all the time, so only what stands above it is watched, and the sheets a theme may swap.
  for (let n = root.parentElement; n; n = n.parentElement) seen.observe(n, { attributes: true });
  seen.observe(document.head, { childList: true, subtree: true, characterData: true });
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", look);
  look();
}

// root: an empty <figure class="fgs">. draw(k) draws the figure; table(k) or spec.table gives a real table; desk is the page's own when `notes` serves it.
function mount(root, spec, draw, table, desk) {
  const words = PAGE_WORDS, paper = !!spec.paper, slider = spec.slider, tabs = spec.tabs, play = spec.play, turn = spec.turn;
  const make = (tag, attrs = {}, parent = root, text) => {
    const n = tag === "svg" || tag === "path" ? document.createElementNS(NS, tag) : document.createElement(tag);
    for (const a in attrs) if (attrs[a] != null && attrs[a] !== false) n.setAttribute(a, attrs[a]);
    if (text != null) n.textContent = text;
    parent?.appendChild(n);
    return n;
  };
  const hasTable = !!(spec.table || table), images = {}, cache = new Map(), springs = new Map();
  const reduced = matchMedia("(prefers-reduced-motion: reduce)"), calm = () => paper || reduced.matches;
  const rest = play ? play.rest ?? play.seconds : 0;
  const home = turn ? { yaw: turn.yaw ?? 30, pitch: turn.pitch ?? 24, min: turn.min ?? 8, max: turn.max ?? 75 } : null;
  // What will play opens on its first moment; a still one opens at rest.
  const waits = play && !calm();
  const state = { kits: [], direct: false, value: slider ? (waits && play.sweep ? slider.values[0] : slider.start ?? slider.values[0]) : null, tab: tabs ? tabs[0].id : null, pointer: null, width: null, time: waits ? 0 : rest, playing: false, turn: home && { ...home }, view: draw ? "graph" : "table" };

  root.textContent = "";
  root.classList.toggle("still", paper);
  if (spec.follows) followGround(root);
  if (!paper) {
    const top = make("div", { class: "top" });
    make("p", { class: "says" }, top).innerHTML = htmlOf(spec.says);
    if (hasTable && draw) {
      const b = make("button", { type: "button", class: "toggle" }, top, words.table);
      b.addEventListener("click", () => { state.view = state.view === "graph" ? "table" : "graph"; b.textContent = state.view === "graph" ? words.table : words.graph; state.pointer = null; layout(); });
    }
  }
  const noted = spec.notes && !paper, tools = noted && !desk ? make("div", { class: "tools" }) : null;
  let tabBar = null;
  if (tabs && !paper) {
    tabBar = make("div", { class: "tabs", role: "tablist" });
    for (const t of tabs) {
      const b = make("button", { type: "button", role: "tab", "data-tab": t.id }, tabBar);
      b.innerHTML = htmlOf(t.label);
      b.addEventListener("click", () => { set({ tab: t.id }); now(); if (play && !calm()) { stop(); state.time = 0; start(); } });
      b.addEventListener("keydown", (e) => {
        const step = { ArrowRight: 1, ArrowLeft: -1 }[e.key], i = tabs.findIndex((q) => q.id === state.tab);
        if (step) { e.preventDefault(); set({ tab: tabs[(i + step + tabs.length) % tabs.length].id }); now(); tabBar.children[tabs.findIndex((q) => q.id === state.tab)].focus(); }
      });
    }
  }
  const stage = paper ? root : make("div", { class: "stage" });
  const svg = draw ? make("svg", { role: "img", "aria-label": spec.alt, class: "draw", tabindex: !paper && (turn || (spec.card && (slider || spec.point || spec.drags))) ? 0 : null }, stage) : null;
  const sheet = hasTable && !paper ? make("div", { class: "holder", hidden: "" }, stage) : null;
  let queued = 0, renders = 0, annotate = () => {};
  // Every redraw makes the words anew, which would drop a selection, so the drawing holds still while some of them are being selected and until that is let go.
  const picked = () => { const s = getSelection(); return state.pressed || !!(svg && s && !s.isCollapsed && svg.contains(s.anchorNode)); };
  const redraw = () => { queued ||= requestAnimationFrame(() => { queued = 0; if (picked()) state.late = true; else render(); }); };
  // A click is answered in its own event, not a frame later.
  const now = () => { cancelAnimationFrame(queued); queued = 0; if (svg) render(); };
  const reading = svg && !paper ? mountReading(svg) : null;
  const unpick = () => { if (!state.late || picked()) return; state.late = false; redraw(); };

  // Only a click glides: what a hand holds or plays is where it is at once.
  const ease = (name, target) => {
    let s = springs.get(name);
    const now = performance.now();
    if (!s || calm() || state.direct) { springs.set(name, { x: target, from: target, to: target, t: now }); return target; }
    // The click's own frame already moves it, so the glide is counted from one frame before.
    if (target !== s.to) Object.assign(s, { from: s.x, to: target, t: now - 16 });
    const p = Math.min(1, (now - s.t) / GLIDE);
    s.x = s.from + (s.to - s.from) * (1 - (1 - p) ** 3);
    if (p < 1) redraw();
    return s.x;
  };
  const kit = (parent, width, over, suffix) => makeKit(svg, { parent, width, value: state.value, now: moment(), values: slider ? slider.paper || slider.values : null, tab: state.tab, paper, pointer: state.pointer,
    text: spec.text, data: spec.data, icons: spec.icons, images, cache, ease, time: state.time, turn: state.turn && { ...state.turn, home }, suffix, ...over });
  const signed = (v) => String(v).replace(/^-/, "−"), format = (v) => { const name = slider?.names?.[slider.values.indexOf(v)]; return name == null ? `${signed(slider?.digits == null ? v : v.toFixed(slider.digits))}${slider?.unit || ""}` : name; };

  // A sweep's clock runs on between the slider's steps; a drawing that moves follows it, and what it writes reads the step.
  function moment() {
    if (!state.clocked) return state.value;
    const v = slider.values, place = Math.min(v.length - 1, (state.time / play.seconds) * v.length), i = Math.floor(place);
    return v[i] + (v[Math.min(v.length - 1, i + 1)] - v[i]) * (place - i);
  }

  let tallest = { key: null, h: 0 }, resting = null;
  function render() {
    renders++;
    if (state.view === "table") return annotate();
    const W = paper ? spec.width : stage.clientWidth;
    if (!W) return;
    state.width = W;
    svg.textContent = "";
    state.kits = [];
    let height = 0;
    const panels = paper && slider && spec.layout !== "single" ? slider.paper : null;
    if (panels) {
      const stack = spec.layout === "stack", gap = 12, w = stack ? W : (W - gap * (panels.length - 1)) / panels.length, head = 15;
      panels.forEach((v, i) => {
        const put = (parent, x, y) => { const g = document.createElementNS(NS, "g"); g.setAttribute("transform", `translate(${x} ${y})`); return parent.appendChild(g); };
        const g = stack ? put(svg, 0, height + (i ? gap : 0)) : put(svg, i * (w + gap), 0);
        kit(g, w, { value: v }, "@" + v).text("panel", 0, 9, format(v), { class: "head" });
        const k = kit(put(g, 0, head), w, { value: v, panel: i }, "@" + v), used = head + draw(k);
        state.kits.push(k);
        height = stack ? height + (i ? gap : 0) + used : Math.max(height, used);
      });
    } else {
      const k = kit(svg, W, {}, "");
      height = draw(k);
      state.kits.push(k);
    }
    // Words stand over the rest, where a hand can reach them, and over the words what it takes hold of.
    if (!paper) for (const n of [...svg.querySelectorAll("text"), ...svg.querySelectorAll(".grip")]) n.parentNode.appendChild(n);
    height = Math.ceil(height);
    if (!Number.isFinite(height)) throw new Error("draw(k) must return the height it used");
    // The page below must not jump while a hand is on the slider: at one width a figure only grows.
    if (!paper) { const key = `${W} ${state.tab}`; tallest = tallest.key === key ? { ...tallest, h: Math.max(tallest.h, height) } : { key, h: height }; height = tallest.h; }
    if (live && tallest.words == null) live.style.minHeight = "";
    svg.setAttribute("viewBox", `0 0 ${W} ${height}`);
    svg.setAttribute("width", W);
    svg.setAttribute("height", height);
    if (!paper) {
      for (const k of state.kits) curvesOf(k);
      reading.build(state.kits[0]);
      if (reading.any) svg.setAttribute("tabindex", 0);
    }
    if (live) {
      const kit = state.kits[0], said = kit.said, hovered = spec.point && state.pointer?.key, mark = hovered && spec.marks[hovered.split(/[:@]/)[0]];
      // The room is measured once for all it may say, so nothing below moves when it speaks.
      if (tallest.words == null) for (const t of [ask, ...kit.may]) { live.innerHTML = t; live.hidden = !t; tallest.words = Math.max(tallest.words ?? 0, live.offsetHeight); }
      if (!state.pointer) resting = said;
      // Where the figure says what pointing brings up, a mark the drawing says nothing new about gives what the mark is.
      live.innerHTML = mark && (said == null || said === resting) ? htmlOf(mark) : said ?? ask;
      live.hidden = !live.textContent && !tallest.words;
      tallest.words = Math.max(tallest.words ?? 0, live.offsetHeight);
      live.style.minHeight = `${tallest.words}px`;
    }
    annotate();
  }

  // The real table: from table(k) where a figure computes it, else from figure.json.
  const tableSpec = (tab = state.tab) => { const t = table ? table({ data: spec.data, tab, t: (key) => spec.text?.[key] }) : spec.table; return t.tabs ? t.tabs[tab] : t; };
  function layout() {
    if (!sheet) return;
    const on = state.view === "table";
    sheet.hidden = !on;
    if (svg) svg.toggleAttribute("hidden", on);
    root.classList.toggle("tabled", on);
    let idle = ask;
    if (on) {
      const g = tableGrid(tableSpec());
      // How to read the signs in a table stands where pointing answers, so it takes no line of its own.
      if (g.note) idle = `<span class="hint">${htmlOf(g.note)}</span>`;
      sheet.textContent = "";
      sheet.appendChild(tableDom(g, { say: spec.point ? (html) => { live.innerHTML = html || idle; } : () => {}, calm }).box);
    }
    live.innerHTML = idle;
    live.hidden = !idle;
    if (on) { live.style.minHeight = ""; live.style.minHeight = `${live.offsetHeight}px`; }
    render();
  }

  // Everything the reader can set goes through here, so every control and the drawing agree.
  let show = () => {};
  // `direct`: the hand is holding what changes, so nothing may glide after it.
  function set(next, direct = false) {
    state.direct = direct;
    if (next.tab !== undefined && next.tab !== state.tab) state.pointer = null;
    if (next.value !== undefined) state.pointer = state.pointer?.dragging ? state.pointer : null;
    Object.assign(state, next);
    if (picked()) { state.pressed = false; getSelection().removeAllRanges(); }
    show();
    if (next.tab !== undefined && state.view === "table") layout(); else redraw();
  }
  const shows = [];
  show = () => shows.forEach((f) => f());
  if (tabBar) shows.push(() => { for (const b of tabBar.children) { const on = b.dataset.tab === state.tab; b.setAttribute("aria-selected", on); b.tabIndex = on ? 0 : -1; } });

  // Play runs k.time from 0 to its end; with "sweep" it walks the slider instead.
  let started = 0, frame = 0;
  const stepAt = (t) => Math.min(slider.values.length - 1, Math.floor((t / play.seconds) * slider.values.length));
  // While the clock places the picture, a pause holds it between two steps; a hand or a set value puts it on a step again.
  const playAt = (t) => { state.time = t; if (play.sweep && slider) { state.clocked = true; state.value = slider.values[stepAt(t)]; show(); } state.direct = true; };
  const tick = () => {
    let t = (performance.now() - started) / 1000;
    if (t >= play.seconds) {
      if (play.loop) { started += play.seconds * 1000 * Math.floor(t / play.seconds); t %= play.seconds; }
      else { playAt(play.seconds); state.playing = false; show(); return redraw(); }
    }
    playAt(t);
    redraw();
    frame = requestAnimationFrame(tick);
  };
  const start = () => {
    if (state.playing) return;
    state.playing = true;
    const left = play.sweep && slider ? slider.values.indexOf(state.value) : -1;
    if (!state.touched) state.time = 0;
    // A sweep goes on from where a hand left the slider, and from its end it starts over; the thousandth keeps rounding from falling a step back.
    else if (left >= 0 && !state.clocked) state.time = left === slider.values.length - 1 ? 0 : (left / slider.values.length) * play.seconds + 0.001;
    else if (state.time >= play.seconds) state.time = 0;
    state.touched = true; started = performance.now() - state.time * 1000; show(); frame = requestAnimationFrame(tick); };
  // A hand on the slider ends the play, and what k.time draws goes to its rest.
  const take = () => { if (!play || (play.loop && !play.sweep)) return; stop(); if (!play.sweep) state.time = rest; state.touched = true; state.clocked = false; };
  const stop = () => { state.playing = false; cancelAnimationFrame(frame); show(); };

  let bar = null;
  if (!paper && (slider || play)) {
    // Where the drawing has a handle of its own, a second one under it only repeats it: it stays for the keyboard, out of sight.
    bar = make("div", { class: ["bar", slider?.names && "named", slider?.handle && !play && "own"].filter(Boolean).join(" ") });
    if (play) {
      const b = make("button", { type: "button", class: "play" }, bar), icon = make("path", {}, make("svg", { viewBox: "0 0 16 16", width: 16, height: 16, "aria-hidden": "true" }, b)), word = slider ? null : make("span", {}, b);
      b.addEventListener("click", () => (state.playing ? stop() : start()));
      shows.push(() => { icon.setAttribute("d", state.playing ? PAUSE_ICON : PLAY_ICON); if (word) word.textContent = state.playing ? words.pause : words.play; else b.setAttribute("aria-label", state.playing ? words.pause : words.play); });
    }
    if (slider) {
      const values = slider.values, lo = values[0], hi = values.at(-1), label = slider.label || "";
      if (label) make("span", {}, bar, label);
      const rail = make("div", { class: "rail" }, bar), input = make("input", { type: "range", min: 0, max: 1, step: 0.001, "aria-label": label }, rail), knob = make("u", {}, rail), marks = slider.marks || [lo, hi];
      // Steps that all have their name under the rail need it nowhere else.
      const out = slider.names && values.every((v) => marks.includes(v)) ? null : make("output", {}, bar), under = [];
      const at = (v) => (slider.scale === "log" ? Math.log(v / lo) / Math.log(hi / lo) : (v - lo) / (hi - lo));
      const nearest = (t) => values.reduce((a, b) => (Math.abs(at(b) - t) < Math.abs(at(a) - t) ? b : a));
      state.nearest = (v) => nearest(at(Math.min(hi, Math.max(lo, v))));
      // Read before take(): ending a play redraws, which puts the old value back on the input.
      input.addEventListener("input", () => { const t = input.value; take(); set({ value: nearest(t) }, true); });
      input.addEventListener("keydown", (e) => {
        const step = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1 }[e.key];
        if (step) { e.preventDefault(); take(); set({ value: values[Math.min(values.length - 1, Math.max(0, values.indexOf(state.value) + step))] }); }
      });
      for (const v of marks) under.push(make("em", { style: `left:${at(v) * 100}%` }, rail, slider.names ? format(v) : signed(v)));
      // Where the names at the ends would run into each other, their numbers stand there, and the name of the step it is on stays beside the rail.
      if (slider.names && out) new ResizeObserver(() => {
        under.forEach((n, i) => { n.textContent = format(marks[i]); });
        const b = under.map((n) => n.getBoundingClientRect());
        if (b.some((r, i) => i && r.left < b[i - 1].right + 6)) under.forEach((n, i) => { n.textContent = signed(marks[i]); });
      }).observe(rail);
      shows.push(() => { input.value = at(state.value); input.setAttribute("aria-valuetext", format(state.value)); knob.style.left = at(state.value) * 100 + "%"; if (out) out.textContent = format(state.value); else under.forEach((n, i) => n.classList.toggle("on", marks[i] === state.value)); });
    }
  }
  const live = paper ? null : make("p", { class: "live", "aria-live": "polite" }), touch = matchMedia("(pointer: coarse)").matches;
  // "point" is the line a figure asks for when pointing brings up words. It fills that line at rest, so its height does not change under the hand.
  const ask = spec.point ? `<span class="hint">${htmlOf(touch ? spec.point.replace(/^Point at/, "Tap") : spec.point)}</span>` : "";
  if (!paper) {
    const hint = turn ? (touch ? words.hold : words.turn) : "";
    if (hint && draw) { const line = make("p", { class: "hint" }, root, hint); if (turn) { const b = make("button", { type: "button", hidden: "" }, line, words.reset); b.addEventListener("click", () => turnTo(home.yaw, home.pitch)); shows.push(() => b.toggleAttribute("hidden", Math.hypot(state.turn.yaw - home.yaw, state.turn.pitch - home.pitch) < 1)); } }
    if (spec.caption) make("p", { class: "cap" }).innerHTML = htmlOf(spec.caption);
    if (spec.credits) make("p", { class: "credits" }).innerHTML = htmlOf(spec.credits);
  }
  const listing = noted ? make("div", { class: "got", "aria-live": "polite" }) : null;

  // Turning: it goes where the hand takes it and stops when let go.
  let spin = 0;
  const turned = (yaw, pitch) => set({ turn: { ...state.turn, yaw: ((((yaw + 180) % 360) + 360) % 360) - 180, pitch: Math.min(home.max, Math.max(home.min, pitch)) } }, true);
  const turnTo = (yaw, pitch) => {
    cancelAnimationFrame(spin);
    if (calm()) return turned(yaw, pitch);
    const from = { ...state.turn }, t0 = performance.now(), by = ((((yaw - from.yaw + 180) % 360) + 360) % 360) - 180;
    const step = () => { const t = Math.min(1, (performance.now() - t0) / GLIDE), e = 1 - (1 - t) ** 3; turned(from.yaw + by * e, from.pitch + (pitch - from.pitch) * e); if (t < 1) spin = requestAnimationFrame(step); };
    step();
  };
  function wirePointer() {
    let grip = null;
    // What is pointed at may lie under a word, so everything at that place is looked through.
    const under = (e, sel) => { for (const n of document.elementsFromPoint(e.clientX, e.clientY)) { const t = svg.contains(n) && n.closest(sel); if (t) return t; } return null; };
    const spot = (e) => { const r = svg.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top, hit: under(e, "[data-hit]")?.getAttribute("data-hit") ?? null, key: under(e, "[data-key]")?.getAttribute("data-key") ?? null }; };
    // While a circle or an arrow is being drawn on the figure, it stays as it is.
    const marking = () => (root.dataset.tool || "look") !== "look";
    // Charts are read in the event itself; a redraw follows only where the figure draws or says something of its own about the pointer.
    const pointed = (p) => {
      if (marking() || !p) reading.clear();
      else if (reading.point(p) && !p.hit && !spec.point) p = null;
      if (marking()) p = null;
      const had = state.pointer;
      state.pointer = p;
      for (const k of state.kits) for (const move of k.follows) move(p);
      if (had || p) redraw();
    };
    svg.addEventListener("pointerdown", (e) => {
      const drag = e.target.fgsDrag;
      // A mouse pressed on words, or where nothing is to be moved, begins to select.
      if (e.button === 0 && e.pointerType === "mouse" && !drag && (!turn || e.target.closest?.("text"))) { state.pressed = true; return; }
      if (e.button === 0 && drag && slider) { grip = { id: e.pointerId, drag }; take(); }
      else if (e.button === 0 && turn) { cancelAnimationFrame(spin); grip = { id: e.pointerId, x: e.clientX, y: e.clientY, yaw: state.turn.yaw, pitch: state.turn.pitch, touch: e.pointerType === "touch" }; }
      if (grip) {
        svg.setPointerCapture(e.pointerId);
        svg.classList.add("held");
        reading.clear();
        state.pointer = spot(e);
        if (grip.drag) { state.pointer.dragging = true; set({ value: state.nearest(grip.drag(state.pointer.x, state.pointer.y)) }, true); }
        redraw();
      } else pointed(spot(e));
    });
    svg.addEventListener("pointermove", (e) => {
      if (grip && e.pointerId === grip.id) {
        const r = svg.getBoundingClientRect();
        if (grip.drag) { state.pointer = { x: e.clientX - r.left, y: e.clientY - r.top, hit: null, key: null, dragging: true }; return set({ value: state.nearest(grip.drag(state.pointer.x, state.pointer.y)) }, true); }
        const yaw = grip.yaw + (e.clientX - grip.x) * 0.45;
        // The page still scrolls under a finger, so there only the sideways part turns.
        const pitch = grip.touch ? state.turn.pitch : grip.pitch + (e.clientY - grip.y) * 0.35;
        state.pointer = null;
        return turned(yaw, pitch);
      }
      if (picked()) return;
      pointed(spot(e));
    });
    const drop = (e) => {
      if (!grip || e.pointerId !== grip.id) return;
      const g = grip;
      grip = null;
      svg.classList.remove("held");
      if (g.drag) { state.pointer = null; redraw(); }
    };
    addEventListener("pointerup", () => { state.pressed = false; unpick(); });
    // A hand that holds the figure selects nothing. WebKit starts to select despite the `user-select: none` the hold puts on the
    // drawing, whose words stay selectable. On the document, as the selection may start at words outside the figure.
    // Not preventDefault on the press, which would also keep the drawing from taking the focus its arrow keys need.
    document.addEventListener("selectstart", (e) => { if (grip) e.preventDefault(); });
    document.addEventListener("selectionchange", unpick);
    // A sentence broken over several lines, or into pieces that answer the pointer, is copied as the one it is.
    root.addEventListener("copy", (e) => {
      const s = getSelection(), all = s.rangeCount ? s.getRangeAt(0) : null;
      if (!all || s.isCollapsed || !svg.contains(all.startContainer) || !svg.contains(all.endContainer)) return;
      let out = "", last = null;
      for (const t of svg.querySelectorAll("text")) {
        if (!s.containsNode(t, true)) continue;
        const r = document.createRange();
        r.selectNodeContents(t);
        if (all.compareBoundaryPoints(Range.START_TO_START, r) > 0) r.setStart(all.startContainer, all.startOffset);
        if (all.compareBoundaryPoints(Range.END_TO_END, r) < 0) r.setEnd(all.endContainer, all.endOffset);
        const words = r.toString().replace(/\u00a0/g, " ");
        if (!words) continue;
        const of = t.getAttribute("data-of");
        out += (out ? (of && of === last ? " " : "\n") : "") + words;
        last = of;
      }
      e.clipboardData.setData("text/plain", out);
      e.preventDefault();
    });
    svg.addEventListener("pointerup", drop);
    svg.addEventListener("pointercancel", drop);
    // A finger lifting also "leaves"; keep what it tapped on screen.
    svg.addEventListener("pointerleave", (e) => { if (e.pointerType !== "touch" && !grip) pointed(null); });
    svg.addEventListener("blur", () => reading.clear());
    svg.addEventListener("keydown", (e) => {
      if (e.key === "Escape") return reading.clear();
      const way = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
      // A scene that turns keeps the arrows for turning.
      if (way && !turn && reading.any && !marking()) { e.preventDefault(); reading.step(way); }
    });
    if (turn) {
      svg.classList.add("turns");
      svg.addEventListener("keydown", (e) => {
        const by = e.shiftKey ? 90 : 30, to = { ArrowLeft: [-by, 0], ArrowRight: [by, 0], ArrowUp: [0, -12], ArrowDown: [0, 12] }[e.key];
        if (e.key === "Home") { e.preventDefault(); turnTo(home.yaw, home.pitch); }
        if (to) { e.preventDefault(); turnTo(state.turn.yaw + to[0], state.turn.pitch + to[1]); }
      });
    }
  }

  const loaded = Object.entries(spec.images || {}).map(([name, src]) => { const im = new Image(); im.src = src; images[name] = im; return im.decode(); });
  const fonts = [...document.fonts].filter((f) => f.family.replace(/"/g, "").startsWith("Fgs")).map((f) => f.load().catch(() => {}));
  return Promise.all([...loaded, ...fonts]).then(() => {
    if (!paper) {
      if (svg) wirePointer();
      if (svg && spec.drags) svg.classList.add("drags");
      show();
      if (noted) annotate = mountNotes(root, spec, { value: place, set: goTo, size: () => (state.view === "graph" ? [+svg.getAttribute("width"), +svg.getAttribute("height")] : [stage.clientWidth, sheet.offsetHeight]), targets: () => targetsOf(state.view === "graph" ? svg : sheet), stage, tools, listing }, desk);
      new ResizeObserver(() => { if (stage.clientWidth !== state.width) redraw(); }).observe(root);
      // Motion waits for the reader: it starts when half the figure is on screen, and stops when it has gone.
      if (play) new IntersectionObserver((seen) => {
        const on = seen.at(-1).isIntersecting;
        if (play && on && !calm() && !state.touched) start();
        if (play && !on && state.playing) { stop(); state.touched = false; }
      }, { threshold: 0.4 }).observe(stage);
    }
    if (hasTable && state.view === "table" && !paper) layout(); else if (svg) render();
    // For check, and for a page that hosts the figure. A setting reached by `go` looks as if the page had opened on it.
    return { set: (v) => { state.clocked = false; set({ value: v }); render(); }, go: (next) => { tallest = { key: null, h: 0 }; if (next.value != null) state.clocked = false; if (play && next.time != null) { stop(); state.touched = true; playAt(next.time); } if (next.view) { state.view = next.view; layout(); } set(next); render(); }, point: (p) => { state.pointer = p; render(); if (reading?.point(p)) { state.pointer = null; render(); } },
      // Where check points to see each chart read.
      tries: () => reading?.tries() ?? [],
      // Moves the reading alone, as the pointer's own event does: nothing is redrawn.
      at: (p) => reading?.point(p),
      state: () => ({ value: state.value, tab: state.tab, time: state.time, turn: state.turn, playing: state.playing, renders }), // The sizes print sets side by side are one picture several times over.
      pictures: () => state.kits[0]?.pictures ?? [], charts: () => state.kits.flatMap((k) => k.charts), faults: () => state.kits.flatMap((k) => [...k.faults, ...unevenFans(k.arrows)]),
      tex: (o, tab) => tableTex(tableGrid(tableSpec(tab)), { ...o, caption: texOf(o.caption || "") }), grid: (tab) => tableGrid(tableSpec(tab)) };
  });

  // Where the reader is, as one plain value a note can keep: the slider's, the tab's, or both.
  function place() { return tabs ? (slider ? `${state.tab} ${state.value}` : state.tab) : state.value; }
  function goTo(v) {
    if (!tabs) state.value = v; else { const [tab, value] = String(v).split(" "); state.tab = tab; if (slider) state.value = +value; }
    state.pointer = null;
    show();
    if (state.view === "table") layout(); else render();
  }
}
