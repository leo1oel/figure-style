// One table, written once in figure.json and laid out twice: a real <table> for the page and booktabs LaTeX for a paper.
// Both come from the same grid of finished cells, so a number cannot differ between them.
const TABLE_WORDS = { max: "higher is better", min: "lower is better", best: "Bold is best", second: "underlined is second" };
const MISSING = "–";
// JavaScript writes a very small number as 3e-7.
const decimals = (v) => { const [own, power = 0] = String(v).split("e"); return Math.max(0, (own.split(".")[1] || "").length - power); };
const written = (v, digits) => { const s = Math.abs(v).toFixed(digits).split("."); return (v < 0 && +v.toFixed(digits) !== 0 ? "−" : "") + s[0].replace(/\B(?=(\d{3})+$)/g, ",") + (s[1] ? "." + s[1] : ""); };

// The numbers of a column stand with their decimal points under each other and are all as wide as the widest, so the column can be centred under its head.
// What a shorter one lacks is kept as empty room: `lead` before it, `gap` after its ±, `trail` behind it.
function underEachOther(cells) {
  const read = cells.map((c) => /^([+−]?)([\d,]+)[^ ]*(?: ± (([\d,]+).*))?$/.exec(c.text)), longest = (n) => read.reduce((m, r) => ((r[n] || "").length > m.length ? r[n] : m), ""), [whole, pm, pmWhole] = [2, 3, 4].map(longest), sign = longest(1);
  const lacks = (all, own) => all.slice(0, all.length - own.length);
  cells.forEach((c, i) => {
    const [, s, w, p, pw] = read[i];
    Object.assign(c, { lead: (s ? "" : sign) + lacks(whole, w), gap: p ? lacks(pmWhole, pw) : "", trail: pm && !p ? ` ± ${pm}` : "" });
  });
}
// The cell's own words, cut where the gap goes.
const cutAtGap = (c) => (c.gap ? c.text.split(/(?<= ± )/) : [c.text]);

// spec: {cols: [{label, unit, group, digits, best, bar, ranked, signed}], rows: [[…] | {section, best}], across, note}
function tableGrid(spec) {
  const value = (c) => (typeof c === "number" ? c : typeof c?.v === "number" ? c.v : null);
  const body = spec.rows.filter(Array.isArray), wide = spec.cols.length;
  body.forEach((r, i) => { if (r.length !== wide) throw new Error(`table row ${i + 1} (${plainOf(String(r[0]))}) has ${r.length} cells for ${wide} columns`); });
  body.forEach((r) => r.forEach((c, j) => { if (c && typeof c === "object" && c.v !== null && typeof c.v !== "number") throw new Error(`table row "${plainOf(String(r[0]))}", column "${plainOf(spec.cols[j].label || "")}": ${JSON.stringify(c)} is no cell; write {"v": a number, "pm": its ±}, or null for a missing value`); }));
  const cols = spec.cols.map((c, j) => {
    const values = body.map((r) => value(r[j])).filter((v) => v != null), num = values.length > 0, label = c.label || "";
    // A column of single signs, such as ✓ and –, is read like one of numbers: down its middle.
    const middle = j > 0 && (num || body.every((r) => /^[^\p{L}\p{N}]?$/u.test(r[j] ?? "")));
    return { label, middle, unit: c.unit || "", group: c.group || "", best: c.best || null, num, ranked: c.ranked !== false, signed: !!c.signed, bar: !!c.bar, digits: c.digits ?? Math.max(0, ...values.map(decimals), ...body.map((r) => (r[j]?.pm != null ? decimals(r[j].pm) : 0))), top: Math.max(0, ...values.map(Math.abs)) };
  });
  const groups = [];
  cols.forEach((c, j) => { const last = groups.at(-1); if (last && last.label === c.group && c.group) last.span++; else groups.push({ label: c.group, from: j, span: 1 }); });
  // Best and second: every tie counts, and second needs a third to be worth marking.
  const ranks = (list, way) => {
    const seen = [...new Set(list.filter((v) => v != null))].sort((a, b) => (way === "max" ? b - a : a - b)), many = list.filter((v) => v != null).length;
    return list.map((v) => (v == null || many < 2 ? 0 : v === seen[0] ? 1 : v === seen[1] && many > 2 ? 2 : 0));
  };
  let way = spec.best || null;
  const rows = [];
  for (const r of spec.rows) {
    if (!Array.isArray(r)) { way = r.best || spec.best || null; rows.push({ section: r.section || "", way: spec.across ? way : null }); continue; }
    // The number as the reader sees it, so two cells that read the same are marked the same.
    const nums = r.map((c, j) => { const v = value(c); return v == null ? null : +v.toFixed(cols[j].digits); }), rank = spec.across && way ? ranks(nums.map((v, j) => (cols[j].ranked ? v : null)), way) : r.map(() => 0);
    rows.push({ way, cells: r.map((c, j) => {
      const v = nums[j], text = v == null ? (c == null || typeof c === "object" ? MISSING : String(c)) : (cols[j].signed && v > 0 ? "+" : "") + written(v, cols[j].digits) + (typeof c === "object" && c.pm != null ? ` ± ${written(c.pm, cols[j].digits)}` : "");
      return { text, v, rank: rank[j] };
    }) });
  }
  if (!spec.across) cols.forEach((c, j) => { if (c.best) { const own = rows.filter((r) => r.cells); ranks(own.map((r) => r.cells[j].v), c.best).forEach((n, i) => { own[i].cells[j].rank = n; }); } });
  cols.forEach((c, j) => { if (c.num) underEachOther(rows.flatMap((r) => (r.cells && r.cells[j].v != null ? [r.cells[j]] : []))); });
  const cells = rows.flatMap((r) => r.cells || []), marked = [cells.some((c) => c.rank === 1) && TABLE_WORDS.best, cells.some((c) => c.rank === 2) && TABLE_WORDS.second].filter(Boolean);
  const ways = !spec.across ? "" : rows.some((r) => r.section !== undefined) ? "" : TABLE_WORDS[way] || "";
  const note = [spec.note, [...marked, ways].filter(Boolean).join(", ")].filter(Boolean).join(" ");
  return { cols, groups: groups.some((g) => g.label) ? groups : null, rows, note: note && (/[.!?]$/.test(note) ? note : note + "."), across: !!spec.across };
}
// A head such as "A" says little without the group over it.
const inFull = (c) => plainOf(c.group ? `${c.group} ${c.label}` : c.label);
const headOf = (c) => c.label + (c.unit ? ` (${c.unit})` : "") + (c.best ? (c.best === "max" ? " ↑" : " ↓") : "");
const sectionOf = (g, r) => r.section + (r.way && r.section ? ` (${TABLE_WORDS[r.way]})` : "");

// The page's table. `say` is told what the reader points at; `calm` turns the gliding off.
function tableDom(g, { say, calm, enter }) {
  const make = (tag, attrs = {}, parent) => { const n = document.createElement(tag); for (const a in attrs) if (attrs[a] != null && attrs[a] !== false) n.setAttribute(a, attrs[a]); parent?.appendChild(n); return n; };
  const fill = (n, str) => { n.insertAdjacentHTML("beforeend", htmlOf(str)); return n; };
  const room = (str, parent) => { if (str) make("span", { class: "room", "aria-hidden": "true" }, parent).textContent = str; };
  const kind = (c) => (c.num ? "num" : "") + (c.middle ? " mid" : "");
  const box = make("div", { class: "sheet", tabindex: 0 }), table = make("table", {}, box), middles = g.cols.filter((c) => c.middle).length;
  // Columns read down their middle are equally wide, so their heads stand at even steps; the words take the rest.
  const group = make("colgroup", {}, table);
  for (const c of g.cols) make("col", { style: c.middle ? `width:${Math.min(18, 66 / middles).toFixed(2)}%` : null }, group);
  const head = make("thead", {}, table);
  if (g.groups) {
    const tr = make("tr", { class: "groups" }, head);
    for (const c of g.groups) fill(make("th", { colspan: c.span, scope: "colgroup", class: c.label ? "named" : null }, tr), c.label);
  }
  const top = make("tr", {}, head), order = { col: null, way: 1 };
  g.cols.forEach((c, j) => {
    const th = make("th", { scope: "col", class: kind(c).trim() || null, "data-c": j, "data-key": `table:hc${j}` }, top);
    th.fgs = { kind: "header", column: plainOf(c.label) };
    const b = c.num && g.rows.length > 2 ? make("button", { type: "button", title: "Sort by this column" }, th) : th;
    fill(b, c.label);
    if (c.unit) make("small", {}, b).textContent = ` (${c.unit})`;
    if (c.best) make("small", {}, b).textContent = c.best === "max" ? " ↑" : " ↓";
    if (b !== th) b.addEventListener("click", () => sort(j));
  });
  // A section is its own tbody, so sorting never moves a row out of it.
  let bodyEl = null, n = 0;
  const bodies = [];
  for (const r of g.rows) {
    if (!r.cells || !bodyEl) { bodyEl = make("tbody", {}, table); bodies.push({ el: bodyEl, rows: [] }); }
    if (!r.cells) {
      if (r.section) { const th = make("th", { colspan: g.cols.length, scope: "rowgroup" }, make("tr", { class: "section" }, bodyEl)); fill(th, r.section); if (r.way) make("small", {}, th).textContent = ` (${TABLE_WORDS[r.way]})`; }
      continue;
    }
    const tr = make("tr", { "data-r": n }, bodyEl), name = plainOf(r.cells[0].text);
    r.cells.forEach((c, j) => {
      const first = j === 0, td = make(first ? "th" : "td", { scope: first ? "row" : null, class: [kind(g.cols[j]), c.rank === 1 ? "best" : c.rank === 2 ? "second" : ""].join(" ").trim() || null, "data-c": j, "data-key": `table:r${n}c${j}` }, tr);
      room(c.lead, td);
      const own = make("span", {}, td), [before, after] = cutAtGap(c);
      fill(own, before);
      if (after) { room(c.gap, own); fill(own, after); }
      room(c.trail, td);
      if (g.cols[j].bar && g.cols[j].top) {
        // A missing number keeps the room of its bar, or its row stands lower than the others.
        const bar = make("i", c.v == null ? { class: "room" } : { style: `--part:${((Math.abs(c.v) / g.cols[j].top) * 100).toFixed(1)}%` }, td);
        if (enter && c.v != null) bar.classList.add("grow");
      }
      td.fgs = { kind: "cell", row: name, column: plainOf(g.cols[j].label), value: plainOf(c.text) };
      td.fgsCell = { c, j, r };
    });
    bodies.at(-1).rows.push({ tr, r, n: n++ });
  }
  const place = (rows, el) => {
    const was = new Map(rows.map((r) => [r, r.tr.getBoundingClientRect().top]));
    rows.forEach((r) => el.appendChild(r.tr));
    if (!calm()) for (const r of rows) { const by = was.get(r) - r.tr.getBoundingClientRect().top; if (by) r.tr.animate([{ transform: `translateY(${by}px)` }, { transform: "none" }], { duration: 420, easing: "cubic-bezier(.2,.8,.2,1)" }); }
  };
  function sort(j) {
    // Best first, then the other way, then the order it was written in.
    if (order.col !== j) Object.assign(order, { col: j, way: g.cols[j].best === "min" ? 1 : -1, turns: 1 });
    else if (order.turns === 1) Object.assign(order, { way: -order.way, turns: 2 });
    else Object.assign(order, { col: null });
    for (const b of bodies) place([...b.rows].sort((p, q) => { if (order.col == null) return p.n - q.n; const a = p.r.cells[j].v, c = q.r.cells[j].v; return a == null ? 1 : c == null ? -1 : (a - c) * order.way || p.n - q.n; }), b.el);
    for (const th of top.children) if (+th.dataset.c === order.col) th.setAttribute("aria-sort", order.way > 0 ? "ascending" : "descending"); else th.removeAttribute("aria-sort");
  }
  const point = (td) => {
    for (const m of table.querySelectorAll(".row,.col")) m.classList.remove("row", "col");
    table.classList.toggle("at", !!td?.fgsCell);
    if (!td?.fgsCell) return say("");
    const { c, j, r } = td.fgsCell, col = g.cols[j];
    td.parentNode.classList.add("row");
    if (j) for (const m of table.querySelectorAll(`[data-c="${j}"]`)) m.classList.add("col");
    const unit = col.unit === "%" ? "%" : col.unit ? " " + col.unit : "";
    if (!j) return say(r.cells.slice(1).map((d, i) => `${escaped(inFull(g.cols[i + 1]))} <b>${escaped(plainOf(d.text))}</b>`).join(", "));
    const way = g.across ? col.ranked && r.way : col.best, peers = g.across ? r.cells.filter((_, i) => g.cols[i].ranked) : g.rows.flatMap((q) => (q.cells ? [q.cells[j]] : [])), values = peers.map((d) => d.v).filter((v) => v != null);
    const best = way && values.length > 1 && c.v != null ? Math[way](...values) : null, digits = g.across ? Math.max(...g.cols.map((q) => (q.num ? q.digits : 0))) : col.digits;
    say(`${escaped(plainOf(r.cells[0].text))}, ${escaped(inFull(col))}: <b>${escaped(plainOf(c.text))}${c.v == null ? "" : unit}</b>` + (best == null ? "" : c.v === best ? ", the best" : `, <b>${written(Math.abs(c.v - best), digits)}</b> behind the best`) + ".");
  };
  // Columns past the edge fade out there, so a reader on a phone knows to pull.
  const edge = () => box.classList.toggle("more", box.scrollWidth - box.clientWidth - box.scrollLeft > 4);
  box.addEventListener("scroll", edge, { passive: true });
  new ResizeObserver(edge).observe(box);
  box.addEventListener("pointerover", (e) => point(e.target.closest("td,tbody th[scope=row]")));
  box.addEventListener("pointerleave", (e) => { if (e.pointerType !== "touch") point(null); });
  return { box };
}

const TEX = { "\\": "\\textbackslash{}", "{": "\\{", "}": "\\}", $: "\\$", "&": "\\&", "#": "\\#", _: "\\_", "%": "\\%", "~": "\\textasciitilde{}", "^": "\\textasciicircum{}", "`": "\\textasciigrave{}", "<": "$<$", ">": "$>$", "|": "$|$",
  "−": "$-$", "–": "--", "—": "---", "“": "``", "”": "''", "‘": "`", "’": "'", "…": "\\ldots{}", "×": "$\\times$", "±": "$\\pm$", "·": "$\\cdot$", "≤": "$\\le$", "≥": "$\\ge$", "≠": "$\\neq$", "≈": "$\\approx$", "∞": "$\\infty$", "→": "$\\to$", "←": "$\\leftarrow$",
  "↑": "$\\uparrow$", "↓": "$\\downarrow$", "°": "$^\\circ$", "²": "$^2$", "³": "$^3$", "₀": "$_0$", "₁": "$_1$", "₂": "$_2$", "µ": "$\\mu$", "✓": "\\checkmark{}", "∆": "$\\Delta$", "\u00a0": "~", "\u2009": "\\," };
for (const [name, letter] of Object.entries(GREEK)) TEX[letter] ||= `$\\${name}$`;
// TeX joins some neighbours into one sign: two hyphens into a dash, two apostrophes into a quote, ? and ` into ¿.
const joins = (a, b) => (a === b && "-`',".includes(a)) || ("?!".includes(a) && b === "`");
// Words as LaTeX source. A character LaTeX would drop without a word is an error here.
function texOf(str) {
  const plain = (s) => [...s].reduce((out, c) => {
    if (!TEX[c] && c.codePointAt(0) > 0x24f) throw new Error(`"${c}" has no LaTeX form here; write it in words or as $math$`);
    const next = TEX[c] || c;
    return out + (out && joins(out.at(-1), next[0]) ? "{}" : "") + next;
  }, "");
  return runsOf(str).map((r) => { const t = r.math ? `$${r.tex.replace(/(?<!\\)[%&#]/g, "\\$&")}$` : r.code ? `\\texttt{${plain(r.t)}}` : plain(r.t); return r.b ? `\\textbf{${t}}` : t; }).join("");
}
function tableTex(g, { caption = "", label = "table", wide = false } = {}) {
  const n = g.cols.length, end = " \\\\", env = wide ? "table*" : "table", out = [];
  // TeX takes a [ or a * that begins a row as belonging to the \\ or the rule before it.
  const row = (cells) => { const all = cells.join(" & "); return (/^\s*[[*]/.test(all) ? "{}" : "") + all + end; };
  out.push("% Needs \\usepackage{booktabs}" + (JSON.stringify(g).includes("✓") ? " and \\usepackage{amssymb}." : "."), `\\begin{${env}}[t]`, "\\centering", "\\small", "\\setlength{\\belowcaptionskip}{6pt}", `\\caption{${caption}}`, `\\label{tab:${label}}`,
    `\\begin{tabular}{@{}${g.cols.map((c) => (c.middle ? "c" : "l")).join("")}@{}}`, "\\toprule");
  if (g.groups) {
    out.push(row(g.groups.map((c) => (c.span > 1 ? `\\multicolumn{${c.span}}{c}{${texOf(c.label)}}` : texOf(c.label)))));
    out.push(g.groups.filter((c) => c.label).map((c) => `\\cmidrule(lr){${c.from + 1}-${c.from + c.span}}`).join(""));
  }
  out.push(row(g.cols.map((c) => texOf(headOf(c)))), "\\midrule");
  g.rows.forEach((r, i) => {
    if (!r.cells) { if (i) out.push("\\midrule"); if (r.section) out.push(`\\multicolumn{${n}}{@{}l}{\\textit{${texOf(sectionOf(g, r))}}}${end}`); return; }
    const room = (str) => (str ? `\\phantom{${texOf(str)}}` : "");
    out.push(row(r.cells.map((c) => { const t = cutAtGap(c).map(texOf).join(room(c.gap)), own = c.rank === 1 ? `\\textbf{${t}}` : c.rank === 2 ? `\\underline{${t}}` : t; return room(c.lead) + own + room(c.trail); })));
  });
  out.push("\\bottomrule", "\\end{tabular}");
  if (g.note) out.push(`\\par\\smallskip{\\footnotesize ${texOf(g.note)}\\par}`);
  out.push(`\\end{${env}}`);
  return out.join("\n") + "\n";
}
