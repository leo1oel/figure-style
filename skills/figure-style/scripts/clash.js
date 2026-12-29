// Words that something else presses on, read off the drawing as it stands: [kind, the text's key, what presses on it].
() => {
  const svg = document.querySelector(".fgs svg.draw"), out = [];
  if (!svg || svg.hasAttribute("hidden")) return out;
  const frame = svg.getBoundingClientRect(), name = (n) => n.closest("[data-key]")?.getAttribute("data-key") ?? (n.tagName === "text" ? n.textContent : null);
  const faded = (n) => { let o = 1; for (; n && n !== svg; n = n.parentElement) o *= +getComputedStyle(n).opacity; return o; };
  const one = document.createElement("canvas").getContext("2d", { willReadFrequently: true }), known = (window.fgsInks ||= new Map());
  one.canvas.width = one.canvas.height = 1;
  const rgba = (value) => {
    if (!known.has(value)) { one.clearRect(0, 0, 1, 1); one.fillStyle = "#000"; one.fillStyle = value; one.fillRect(0, 0, 1, 1); known.set(value, [...one.getImageData(0, 0, 1, 1).data]); }
    return known.get(value);
  };
  const paper = String(rgba(getComputedStyle(svg.closest(".fgs")).getPropertyValue("--paper")));
  const texts = [], shapes = [];
  const all = [...svg.querySelectorAll("text,rect,circle,ellipse,path,line,polyline,polygon,image")];
  [...all.filter((n) => n.tagName === "text"), ...all.filter((n) => n.tagName !== "text")].forEach((n) => {
    const order = all.indexOf(n);
    // A hit area shows nothing, a plot is room left open, and the line under the pointer goes wherever the reader takes it.
    if (n.closest("defs,clipPath,mask") || n.matches(".hit,.plot,.cursor")) return;
    const rect = n.getBoundingClientRect();
    // Texts are read first, so a shape that reaches no word need not be read at all: a figure may hold hundreds.
    if (n.tagName !== "text" && !texts.some((t) => rect.right + 8 > t.box[0] && rect.left - 8 < t.box[2] && rect.bottom + 8 > t.box[1] && rect.top - 8 < t.box[3])) return;
    const s = getComputedStyle(n), seen = faded(n), m = n.getScreenCTM?.();
    if (s.visibility === "hidden" || seen < 0.2 || !m) return;
    if (n.tagName === "text") {
      if (!n.textContent.trim() || s.fill === "none") return;
      let box = [rect.left, rect.top, rect.right, rect.bottom];
      if (!m.b && !m.c) {
        // From the top of the capitals to the baseline: the room above and below belongs to the font, not to the word.
        const base = n.getStartPositionOfChar(0).matrixTransform(m).y, size = parseFloat(s.fontSize) * m.d;
        box = [rect.left, base - 0.72 * size, rect.right, base];
      }
      return texts.push({ n, order, box, who: name(n) });
    }
    const painted = (paint, alpha) => paint !== "none" && seen * +alpha > 0.3 && (paint.startsWith("url(") || rgba(paint)[3] > 76);
    const fill = n.tagName === "image" || (n.tagName !== "line" && painted(s.fill, s.fillOpacity)), stroke = n.tagName !== "image" && painted(s.stroke, s.strokeOpacity);
    if (!fill && !stroke) return;
    shapes.push({ n, order, rect, m, inverse: m.inverse(), fill, stroke, opaque: fill && seen * +s.fillOpacity > 0.9, blank: fill && !s.fill.startsWith("url(") && String(rgba(s.fill)) === paper, half: stroke ? (parseFloat(s.strokeWidth) * Math.hypot(m.a, m.b)) / 2 : 0, along: null, who: name(n) ?? `<${n.tagName}>` });
  });
  // Points of the word's box, kept clear of its ends: a patch of a neighbouring piece of running text reaches that far.
  const grid = ([x0, y0, x1, y1]) => [0, 0.25, 0.5, 0.75, 1].flatMap((a) => [0, 0.5, 1].map((b) => new DOMPoint(x0 + 1.5 + a * Math.max(0, x1 - x0 - 3), y0 + 1 + b * Math.max(0, y1 - y0 - 2))));
  const within = (e, p) => (e.n.tagName === "image" ? p.x >= e.rect.left && p.x <= e.rect.right && p.y >= e.rect.top && p.y <= e.rect.bottom : e.n.isPointInFill(p.matrixTransform(e.inverse)));
  const near = (e, b, by) => e.rect.right + by > b[0] && e.rect.left - by < b[2] && e.rect.bottom + by > b[1] && e.rect.top - by < b[3];
  const along = (e) => {
    if (!e.along) {
      const length = e.n.getTotalLength(), step = Math.max(1, length / 4000);
      e.along = [];
      for (let d = 0; d <= length; d += step) e.along.push(e.n.getPointAtLength(d).matrixTransform(e.m));
    }
    return e.along;
  };
  texts.forEach((t, i) => {
    // The edge cuts whatever of a letter is past it, tails included, so here the font's whole box counts.
    const b = t.box, r = t.n.getBoundingClientRect(), past = { left: frame.left - r.left - 1.5, top: frame.top - r.top - 1, right: r.right - frame.right - 1.5, bottom: r.bottom - frame.bottom - 1 };
    for (const [edge, by] of Object.entries(past)) if (by > 0) out.push(["edge", t.who, edge, Math.round(by + 1)]);
    for (const u of texts.slice(i + 1)) if (Math.min(b[2], u.box[2]) - Math.max(b[0], u.box[0]) > 1 && Math.min(b[3], u.box[3]) - Math.max(b[1], u.box[1]) > 1) out.push(["text", t.who, u.who]);
    const points = grid(b), found = shapes.filter((e) => near(e, b, e.half)).map((e) => ({ e, in: e.fill ? points.filter((p) => within(e, p)).length : 0 }));
    // What an opaque patch under the word hides cannot press on it.
    const patch = Math.max(-1, ...found.filter((f) => f.e.opaque && f.e.order < t.order && f.in === points.length).map((f) => f.e.order));
    for (const { e, in: n } of found) {
      if (e.order < patch) continue;
      const over = e.order > t.order, small = e.rect.left >= b[0] && e.rect.right <= b[2] && e.rect.top >= b[1] && e.rect.bottom <= b[3];
      // A patch of page colour under a word shows nothing.
      if (e.fill && !(e.blank && !over) && (n === points.length ? over : n > 0 || small)) out.push([over ? "cover" : "across", t.who, e.who]);
      else if (e.stroke && !(e.blank && e.opaque && !over) && e.n.getTotalLength) {
        const x0 = b[0] + 1 - e.half, x1 = b[2] - 1 + e.half, y0 = b[1] + 1 - e.half, y1 = b[3] - 1 + e.half;
        if (along(e).filter((p) => p.x > x0 && p.x < x1 && p.y > y0 && p.y < y1).length > 1) out.push(["line", t.who, e.who]);
      }
    }
  });
  return out;
}
