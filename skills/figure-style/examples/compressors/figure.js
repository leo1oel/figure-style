function draw(k) {
  const small = k.tab === "size", all = Object.entries(k.data[k.tab]).map(([id, v]) => ({ id, v: [v].flat()[0], ci: [v].flat().slice(1) }));
  // Best first: the smallest size, the largest speed.
  all.sort((a, b) => (small ? a.v - b.v : b.v - a.v));
  const max = small ? 40 : k.tab === "pack" ? 400 : 1200, unit = small ? "%" : " MB/s", name = (id) => (id.startsWith("zstd-") ? k.t("level", { name: "zstd", n: id.slice(5) }) : id);
  k.text("way:axis", 0, 13, k.t(k.tab), { class: "say", tone: "muted" });
  const r = k.rows("way", 0, 26, k.W, {
    max, xl: k.t(k.tab), rowH: k.paper ? 22 : 30,
    rows: all.map((w, i) => ({ id: w.id, name: name(w.id), bold: i === 0, value: w.v + unit, marks: [{ bar: w.v, tone: i === 0 ? "s5" : "s3" }, ...(w.ci.length ? [{ ci: w.ci }] : [])] })),
  });
  return 26 + r.h + 8;
}
