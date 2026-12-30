// The same work twice on one scale of time, so all that differs between the two ways is where the blocks stand.
function draw(k) {
  const { load, train, batches } = k.data, h = k.paper ? 14 : 20, gap = k.paper ? 3 : 5, mid = k.paper ? 3.2 : 4.2;
  const left = Math.max(k.measure(k.t("cpu"), "say"), k.measure(k.t("gpu"), "say")) + 10, unit = (k.W - left - 2) / (batches * (load + train));
  const at = (t) => left + t * unit;

  const way = (id, y, loadAt, trainAt) => {
    const end = trainAt(batches - 1) + train, cpu = y + (k.paper ? 17 : 21), gpu = cpu + h + gap;
    k.text(`way:${id}`, 0, y + 13, k.t(id), { class: "head", tone: "key" });
    k.text(`way:${id}:cpu`, left - 10, cpu + h / 2 + mid, k.t("cpu"), { class: "say", tone: "muted", anchor: "end" });
    k.text(`way:${id}:gpu`, left - 10, gpu + h / 2 + mid, k.t("gpu"), { class: "say", tone: "muted", anchor: "end" });
    const block = (kind, i, row, from, long, fill) => {
      k.rect(`${kind}:${id}-${i}`, at(from) + 1, row, long * unit - 2, h, { fill, rx: 3 });
      const name = k.t("batch", { n: i + 1 });
      // A block too narrow for the word, as on a phone, keeps the number.
      k.text(`${kind}:${id}-${i}:n`, at(from + long / 2), row + h / 2 + mid, k.measure(name, "say") + 6 < long * unit ? name : i + 1, { class: "say", anchor: "middle", tone: "ink" });
    };
    let free = 0;
    for (let i = 0; i < batches; i++) {
      const from = trainAt(i);
      block("load", i, cpu, loadAt(i), load, "s2");
      if (from > free) {
        k.rect(`wait:${id}-${i}`, at(free) + 1, gpu, (from - free) * unit - 2, h, { fill: "c2-pale", rx: 3 });
        k.text(`wait:${id}-${i}:word`, at((free + from) / 2), gpu + h / 2 + mid, k.t("wait"), { class: "say", anchor: "middle", tone: "c2" });
      }
      block("train", i, gpu, from, train, "accent-pale");
      free = from + train;
    }
    k.line(`end:${id}`, at(end), cpu - 4, at(end), gpu + h, { line: "measure" });
    // Beside the line where the lane above leaves room, else before it.
    const inside = at(end) + 6 + k.measure(k.t("done", { t: end }), "say") > k.W;
    k.text(`end:${id}:word`, at(end) + (inside ? -6 : 6), inside ? y + 13 : cpu + h / 2 + mid, k.t("done", { t: end }), { class: "say", tone: "key", anchor: inside ? "end" : "start" });
    return gpu + h;
  };

  const first = way("turns", 0, (i) => i * (load + train), (i) => i * (load + train) + load);
  // A batch is loaded while the one before it trains.
  const second = way("ahead", first + (k.paper ? 8 : 12), (i) => (i ? load + (i - 1) * train : 0), (i) => load + i * train);
  const foot = second + (k.paper ? 12 : 18);
  k.text("time:word", left, foot + 4, k.t("time"), { class: "say", tone: "muted" });
  k.arrow("time:way", left + k.measure(k.t("time"), "say") + 8, foot, left + 110, foot, { stroke: "muted" });
  return foot + 8;
}
