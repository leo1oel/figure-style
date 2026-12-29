"""Intent: a note keeps its number for good, deleting one note touches only that one, the one
just deleted can be put back, and what is saved reads back the same.

Bounded check: every sequence of up to 7 steps of add, rewrite, delete (first, second or third listed), put back and
save-then-reopen, run on the real kit/notes-store.js. The expected list is kept here, apart from the store."""

from conftest import SKILL

import figure

CHECK = """(depth) => {
  const WORDS = ["", "换个颜色", '"</script>" \\\\', "🙂\\n\\u2028"];
  const STEPS = ["add", "say", "del0", "del1", "del2", "back", "reopen"];
  const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
  let sequences = 0, failure = null;
  const run = (steps) => {
    let store = makeStore(null), want = [], gone = null, added = 0;
    for (const [i, step] of steps.entries()) {
      if (step === "add") {
        added += 1;
        const record = { mark: ["circle", "arrow", "point"][added % 3], on: [{ key: "cell:" + added }], say: WORDS[added % 4], at: [[added / 10, 0.5]] };
        store.add(record);
        want.push({ n: added, ...record });
        gone = null;
      } else if (step === "say" && want.length) {
        const words = WORDS[i % 4] + i;
        store.say(want[0].n, words);
        want[0] = { ...want[0], say: words };
      } else if (step.startsWith("del")) {
        const target = want[+step[3]];
        if (!target) continue;
        store.remove(target.n);
        want = want.filter((m) => m !== target);
        gone = target;
      } else if (step === "back") {
        store.restore();
        if (gone) want = [...want, gone].sort((a, b) => a.n - b.n);
        gone = null;
      } else if (step === "reopen") {
        const file = JSON.stringify(store.pack("figure", "wide"));
        store = makeStore(JSON.parse(file));
        gone = null;
        if (JSON.stringify(store.pack("figure", "wide")) !== file) return "reopening changed the file at step " + i;
      }
      if (!same(store.notes, want)) return `after step ${i} the store holds ${JSON.stringify(store.notes)}, not ${JSON.stringify(want)}`;
    }
    return null;
  };
  const walk = (steps) => {
    if (failure) return;
    if (steps.length === depth) {
      sequences += 1;
      const why = run(steps);
      if (why) failure = { steps, why };
      return;
    }
    for (const step of STEPS) walk([...steps, step]);
  };
  walk([]);
  return { sequences, failure };
}"""


def test_every_order_of_up_to_seven_steps_keeps_the_numbers_and_records():
    with figure.browser() as b:
        tab = b.new_page()
        tab.add_script_tag(content=(SKILL / "kit/notes-store.js").read_text())
        out = tab.evaluate(CHECK, 7)
    assert out["failure"] is None, out["failure"]
    # A sequence of 7 checks every shorter one on its way.
    assert out["sequences"] == 7**7


# Intent: after an agent has changed a figure and drawn it again, each note still points at the same data.
#
# Bounded check: a 4 by 2 table and 4 curves of two points drawn with every subset of the rows in every order (65
# drawings), each time with a step measured before the first, and a note on each cell, each curve and each point looked
# up in each drawing by the real find() of kit/notes.js.
FOLLOW = """() => {
  const NAMES = ["cat", "tiger", "dog", "lion"], COLUMNS = ["0.07", "0.01"], STEPS = [10, 20];
  const draw = (rows, steps) => rows.flatMap((name, i) => [
    { key: "curve:" + i, data: { kind: "curve", series: name } },
    ...steps.map((x, j) => ({ key: `curve:${i}:p${j}`, data: { kind: "point", series: name, x } })),
    ...COLUMNS.map((column, j) => ({ key: `table:r${i}c${j}`, data: { kind: "cell", row: name, column, value: name + column } })),
  ]);
  const orders = (left) => [[], ...left.flatMap((x) => orders(left.filter((y) => y !== x)).map((rest) => [x, ...rest]))];
  const notes = draw(NAMES, STEPS).map((t) => ({ key: t.key, ...t.data }));
  let cases = 0;
  for (const rows of orders(NAMES)) for (const item of notes) {
    cases += 1;
    const name = item.series ?? item.row, got = find(item, draw(rows, [0, ...STEPS]));
    const right = rows.includes(name) ? got && (got.data.series ?? got.data.row) === name && got.data.column === item.column && got.data.x === item.x : !got;
    if (!right) return { cases, failure: { rows, item, got } };
  }
  return { cases, failure: null };
}"""


def test_a_note_never_moves_to_other_data_when_rows_change():
    with figure.browser() as b:
        tab = b.new_page()
        tab.add_script_tag(content=(SKILL / "kit/notes.js").read_text())
        out = tab.evaluate(FOLLOW)
    assert out["failure"] is None, out["failure"]
    assert out["cases"] == 65 * 20
