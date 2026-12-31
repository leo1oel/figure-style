// Both robots see the same belt and think for as long; only where the move takes its position from differs.
function draw(k) {
  const two = k.W >= 560, gap = two ? 24 : 0, wide = two ? (k.W - gap) / 2 : k.W, u = Math.min(k.paper ? 1.65 : 1.8, (wide - 122) / 122);
  const speed = 5, first = 34, seenAt = 1.5, thought = 6.5;
  // Where the parcel's middle is, from the arm's base, in the parts' own units.
  const place = (t) => first + speed * t;
  const ease = (v) => { const c = Math.max(0, Math.min(1, v)); return c * c * (3 - 2 * c); };

  const robot = (id, x, y, ways) => {
    const t = k.now, { looks, grab, holds } = ways, [start, contact] = grab;
    const last = [...looks].reverse().find(([, to]) => t >= to);
    const aim = place(holds ? contact : seenAt);
    const top = y + 24, floor = top + 106 * u, base = x + 22 * u, belt = floor - 9 * u, scene = 122 * u;
    const at = (v) => base + v * u;

    k.text(`way:${id}`, x, y + 13, k.t(id), { class: "head", tone: "key" });
    if (k.value >= contact) {
      // Red and green words look alike to a red-green blind reader, so one outcome is in ink with its colour in a dot.
      if (holds) k.circle(`end:${id}:dot`, x + wide - 4, y + 8.5, 3.5, { fill: "c3" });
      k.text(`end:${id}`, x + wide - (holds ? 13 : 0), y + 13, k.t(holds ? "picked" : "missed"), { class: "head", tone: holds ? "key" : "c2", anchor: "end" });
    }
    k.view(`scene:${id}`, x, top, scene, floor - top + 6);
    // The air the arm moves through.
    k.empty(x, top, scene, 52 * u);
    k.belt(`belt:${id}`, at(18), belt, x + scene - 5 - at(18), { scale: u, moved: speed * u * t });

    const down = ease((t - start) / (contact - start)), lift = ease((t - contact) / 0.8);
    // The hand draws back toward the base as it lifts, which keeps the parcel within the arm's reach.
    const tip = [at(30 + (aim - 30) * down - 18 * lift), belt - (50 - 42 * down + 26 * lift) * u];
    const holding = holds && t >= contact;
    if (last) k.rect(`seen:${id}`, at(place(last[1])) - 13 * u, belt - 19 * u, 26 * u, 19 * u, { stroke: "muted", dashed: true, rx: 2 });
    k.parcel(`parcel:${id}`, holding ? tip[0] : at(place(t)), holding ? tip[1] + 8 * u : belt, { scale: u });
    k.arm(`arm:${id}`, base, floor, tip, { scale: u, open: holding ? 26 : !holds && t >= contact ? 10 : 28 });

    // What the program sees goes right, and the move it asks for comes back.
    const code = x + scene + 36, middle = top + (floor - top) / 2, leading = k.paper ? 14 : 18;
    k.loop(`loop:${id}`, [x + scene + 4, middle], [code - 9, middle]);
    const run = t < seenAt ? 0 : t < thought ? 1 : t <= contact ? 2 : null;
    k.code(`code:${id}`, code, middle - leading + 4, ["box = look()", "think()", holds ? "grab(look())" : "grab(box)"], { run });

    const strip = floor + 16;
    const parts = [
      { id: "look", from: 0, to: seenAt, fill: "c1-pale", words: k.t("look") },
      { id: "think", from: seenAt, to: thought, fill: "s2", words: k.t("think") },
      ...(holds ? [{ id: "relook", from: thought, to: start, fill: "c1-pale", words: [k.t("relook"), k.t("look")] }] : []),
      { id: "grab", from: start, to: contact, fill: "s4", words: k.t("grab") },
      { id: "after", from: contact, to: 10, dashed: true },
    ];
    return strip + k.strip(`time:${id}`, x, strip, wide, parts, { gap: 2, now: t });
  };

  const once = { looks: [[0, seenAt]], grab: [thought, 8], holds: false };
  const again = { looks: [[0, seenAt], [thought, 7.75]], grab: [7.75, 9], holds: true };
  const left = robot("once", 0, 0, once);
  return two ? Math.max(left, robot("again", wide + gap, 0, again)) + 2 : robot("again", 0, left + 16, again) + 2;
}
