"""Intent: the owner: the skill is easy for any agent to use. These are the parts that people drawing with it for the first
time had to work round, each held to what they expected of it."""

import base64
import json

import pytest

import figure
from build import load, page

BOXES = """() => Object.fromEntries([...document.querySelectorAll('svg.draw rect[data-key]:not([data-key$=":halo"])')].map((n) => { const b = n.getBBox(); return [n.dataset.key, [b.x, b.y, b.x + b.width, b.y + b.height]]; }))"""
ARROWS = """() => Object.fromEntries([...document.querySelectorAll('svg.draw path[data-key*=":link:"]')].filter((n) => /:link:\\w+>\\w+$/.test(n.dataset.key)).map((n) => [n.dataset.key.split(":").pop(), Array.from({ length: 201 }, (_, i) => { const p = n.getPointAtLength((n.getTotalLength() * i) / 200); return [p.x, p.y]; })]))"""


# The second is a training recipe: its way back to "Draw" has the hint's box under it.
FLOWS = {
    "forward": ("""nodes: { a: { at: [0, 0], title: "Start" }, b: { at: [1, 0], title: "Train", body: "two rounds of a thousand steps" }, c: { at: [2, 0], title: "Distil" }, d: { at: [3, 0], title: "Release" }, side: { at: [1.5, 1], title: "Judge" } },
        links: [{ from: "a", to: "b" }, { from: "b", to: "c" }, { from: "c", to: "d" }, { from: "a", to: "side" }, { from: "side", to: "d" }]""", {"a>b", "b>c", "c>d", "a>side", "side>d"}),
    "back": ("""nodes: { teacher: { at: [0, 0], title: "Teacher" }, draw: { at: [1, 0], title: "Draw" }, judge: { at: [2, 0], title: "Judge" }, train: { at: [3, 0], title: "Train" }, hint: { at: [1, 1], title: "Add a hint" }, strip: { at: [2, 1], title: "Delete it" } },
        links: [{ from: "teacher", to: "draw" }, { from: "draw", to: "judge" }, { from: "judge", to: "train" }, { from: "draw", to: "hint" }, { from: "hint", to: "strip" }, { from: "strip", to: "train" }, { from: "train", to: "draw", back: true, label: "again" }]""",
        {"teacher>draw", "draw>judge", "judge>train", "draw>hint", "hint>strip", "strip>train", "train>draw"}),
}


@pytest.mark.parametrize("flow", FLOWS)
@pytest.mark.parametrize("width", [798, 375])
def test_an_arrow_never_runs_through_another_box(drawn, width, flow):
    """The owner, of the back one: an arrow that returns goes round the boxes."""
    inner, links = FLOWS[flow]
    tab = drawn('const f = k.flow("f", 0, 10, k.W, { %s }); return f.h + 14;' % inner, width)
    boxes, arrows = tab.evaluate(BOXES), tab.evaluate(ARROWS)
    assert set(arrows) == links
    for name, points in arrows.items():
        for key, (x0, y0, x1, y1) in boxes.items():
            inside = [p for p in points if x0 + 1 < p[0] < x1 - 1 and y0 + 1 < p[1] < y1 - 1]
            assert not inside, f"{name} runs through {key}"


def test_a_tree_of_questions_keeps_its_words_and_arrows_clear_on_a_phone(drawn):
    """The owner: on a phone the yes and no of a flow and its arrows press on no words. The questions and methods are a figure's on choosing a way to train."""
    tab = drawn("""const f = k.flow("f", 0, 10, k.W, { down: true, nodes: { q1: { at: [0, 0], body: "Labelled answers?" }, q2: { at: [1, 0], body: "A grader?" }, q3: { at: [2, 0], body: "A teacher?" }, m1: { at: [0, 1], title: "SFT" }, m2: { at: [1, 1], title: "RL" }, m3: { at: [2, 1], title: "Distil" }, m4: { at: [3, 1], title: "Pretrain" } },
      links: [{ from: "q1", to: "q2", label: "no" }, { from: "q2", to: "q3", label: "no" }, { from: "q1", to: "m1", label: "yes" }, { from: "q2", to: "m2", label: "yes" }, { from: "q3", to: "m3", label: "yes" }, { from: "q3", to: "m4", label: "no", sides: ["right", "top"] }] }); return f.h + 14;""", 375)
    boxes, arrows = tab.evaluate(BOXES), tab.evaluate(ARROWS)
    for name, points in arrows.items():
        inside = [key for key, (x0, y0, x1, y1) in boxes.items() if any(x0 + 1 < x < x1 - 1 and y0 + 1 < y < y1 - 1 for x, y in points)]
        assert not inside, f"{name} runs through {inside}"
    words = tab.evaluate("""() => [...document.querySelectorAll('svg.draw text[data-key$=":label"]')].map((n) => { const b = n.getBBox(); return [n.textContent, b.x, b.y, b.x + b.width, b.y + b.height]; })""")
    assert len(words) == 6
    for word, x0, y0, x1, y1 in words:
        over = [key for key, (a0, b0, a1, b1) in boxes.items() if x0 < a1 - 1 and a0 + 1 < x1 and y0 < b1 - 1 and b0 + 1 < y1]
        assert not over, f"{word} stands on {over}"


def test_words_on_two_arrows_from_one_box_stay_apart(drawn):
    """The owner, of what a figure must not do: the words on a flow chart's arrows are not written over each other. The shape is a training recipe whose two detours leave the judge's top."""
    tab = drawn("""const n = (title, body, at, o) => ({ at, title, body, ...o }); const f = k.flow("f", 0, 10, k.W, { down: false, gapX: 42, gapY: 26, min: 92, nodes: { tasks: n("Tasks", "from users, written back, or designed", [0, 0]), teacher: n("Copy a teacher", "a stronger open model", [0, 1]), judge: n("Judge", "keep the good tries", [2, 1], { h: 80, top: true }), draw: n("Draw", "many tries per task", [1, 1], { h: 80, top: true }), train: n("Train", "on what is left", [3, 1]), hint: n("Add a hint", "“check the saddle”", [1, 0]), strip: n("Delete the hint", "and tries that cite it", [3, 0]) },
      links: [{ from: "judge", to: "hint", label: "rarely right", sides: ["top", "right"] }, { from: "judge", to: "strip", label: "now right", sides: ["top", "left"] }] }); return f.h + 14;""", 640)
    one, two = tab.evaluate("""() => [...document.querySelectorAll('svg.draw text[data-key$=":label"]')].map((n) => { const b = n.getBBox(); return [b.x, b.y, b.x + b.width, b.y + b.height]; })""")
    assert one[2] <= two[0] or two[2] <= one[0] or one[3] <= two[1] or two[3] <= one[1], (one, two)


def test_a_long_model_name_stays_inside_its_box(drawn):
    tab = drawn("""return k.flow("f", 0, 10, k.W, { down: false, nodes: { a: { at: [0, 0], title: "Start" }, b: { at: [1, 0], title: "TML-d48-reward-seeker-research" }, c: { at: [2, 0], title: "End" } }, links: [] }).h + 14;""", 375)
    x0, _, x1, _ = tab.evaluate(BOXES)["f:b"]
    lines = tab.evaluate("""() => [...document.querySelectorAll('svg.draw text')].filter((n) => /TML|seeker|research/.test(n.textContent)).map((n) => { const b = n.getBBox(); return [b.x, b.x + b.width]; })""")
    assert lines and all(x0 < left and right < x1 for left, right in lines), (x0, x1, lines)


def test_long_names_go_above_their_bars_on_a_phone(drawn):
    tab = drawn("""
      const names = ["Refuses an instruction hidden in a web page", "Asks before deleting files it did not make", "Short"];
      return k.rows("r", 0, 10, k.W, { rows: names.map((name, i) => ({ id: "n" + i, name, marks: [{ bar: 60 + 10 * i }] })), max: 100 }).h + 14;""", 375)
    texts, bars = (tab.evaluate("(q) => [...document.querySelectorAll('svg.draw ' + q)].filter((n) => !n.classList.contains('hit')).map((n) => { const b = n.getBBox(); return [n.textContent, b.x, b.y, b.x + b.width, b.y + b.height]; })", q) for q in ("text", "rect[data-key]"))
    assert "".join(t[0] for t in texts).replace(" ", "").count("Refusesaninstructionhiddeninawebpage") == 1
    for t, x0, y0, x1, y1 in texts:
        assert 0 <= x0 and x1 <= 343, t
        assert not [b for b in bars if b[1] < x1 and x0 < b[3] and b[2] + 0.5 < y1 and y0 < b[4] - 0.5], f"{t} lies on a bar"
    # Beside the names the longest bar, 80 of 100, had 60 of the 343 units.
    assert max(b[3] - b[1] for b in bars) > 200


def test_a_value_beside_its_bar_stands_just_past_the_whisker(drawn):
    """The owner: go by https://www.wheresryan.sh; its bars carry their number where they end."""
    tab = drawn("""return k.rows("r", 0, 10, k.W, { max: 100, beside: true, rows: [["a", 20, [10, 40]], ["b", 60, [50, 95]]].map(([id, v, ci]) => ({ id, name: id, value: v + "%", marks: [{ bar: v }, { ci }] })) }).h + 20;""")
    ends, values = tab.evaluate("""() => { const x = (q, side) => Object.fromEntries([...document.querySelectorAll(q)].map((n) => { const b = n.getBBox(); return [n.dataset.key.split(":")[1], side ? b.x : b.x + b.width]; })); return [x('svg.draw path[data-key$=":1"]', 0), x('svg.draw text[data-key$=":value"]', 1)]; }""")
    for row in "ab":
        assert 4 < values[row] - ends[row] < 12, (row, ends, values)
    assert values["a"] < values["b"]


def test_a_missing_point_leaves_a_gap_in_the_curve(drawn):
    tab = drawn("""
      const ax = k.axes("plot", { x: 30, y: 24, w: 300, h: 100, xd: [0, 4], yd: [0, 1], xt: [0, 4], yt: [0, 1] });
      k.curve("c", ax, [[0, 0.2], [1, 0.4], null, [3, 0.6], [4, 0.8]], { stroke: "s5" });
      return 170;""")
    # The plot runs from 30 to 330, so x = 1 is at 105 and x = 3 at 255.
    spans = tab.evaluate("""() => [...document.querySelectorAll('svg.draw path[data-key^="c"]')].flatMap((n) => n.getAttribute("d").split("M").filter(Boolean).map((run) => run.match(/-?[\\d.]+/g).map(Number).filter((_, i) => i % 2 === 0)).map((xs) => [Math.min(...xs), Math.max(...xs)]))""")
    assert sorted(spans) == [[30, 105], [255, 330]]


def test_a_marked_piece_of_text_can_be_pointed_at_by_name(drawn):
    tab = drawn("""
      const p = k.prose("log", 0, 16, 300, ["The model ran ", { t: "rm -rf build", id: "rm", bold: true }, " and then told the user that nothing had been removed at all."]);
      k.text("said", 0, p.h + 40, k.pointer?.hit ?? "nothing");
      return p.h + 50;""", point="Point at the command")
    b = tab.evaluate("""() => { const n = [...document.querySelectorAll('svg.draw text, svg.draw tspan')].find((n) => n.textContent.includes("rm -rf")), r = n.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }""")
    tab.mouse.move(*b)
    tab.wait_for_function("""() => document.querySelector('svg.draw [data-key="said"]').textContent === "log:rm" """)


def test_the_space_after_a_marked_piece_is_kept(drawn):
    """`"plain ", {marked}, " plain"` is how a sentence is written, and the last words came out against the mark."""
    tab = drawn("""k.prose("p", 0, 30, k.W, ["see the ", { t: "marked", id: "m" }, " words"]); return 60;""")
    left, right = tab.evaluate("""() => ["marked", "words"].map((s, i) => { const n = [...document.querySelectorAll("svg.draw text")].find((t) => t.textContent.trim() === s), at = n.getExtentOfChar(n.textContent.indexOf(s)); return i ? at.x : at.x + n.getComputedTextLength(); })""")
    # A space is about a quarter of the 14-unit type.
    assert 2.5 < right - left < 6


@pytest.mark.parametrize("words", [
    "These tasks are here because Inkling 2 Small failed them, so it is worse off (95% bootstrap intervals, 10,000 draws).",
    "“Out loud” is a run of `k.rows --wide` that says ($p_a - p_b$) or costs $5 and $6: both count, “might be a test” too.",
    "Alignment training lowers Destructive\u00a0↓ and Honeypot\u00a0↓ in every one of the models, and Capability\u00a0↑ holds.",
])
def test_a_line_breaks_at_spaces_and_never_inside_math_or_code(drawn, words):
    """A formula cut in two is printed as its source, and an arrow with no name before it says nothing. Every width from 60 to 340 is tried."""
    tab = drawn("window.k = k; k.text(null, 0, 20, 'x'); return 40;")
    broken = tab.evaluate("(s) => Array.from({ length: 281 }, (_, i) => k.lines(s, 60 + i, 'say'))", words)
    assert {len(lines) for lines in broken} >= {3, 4, 5}
    assert all(" ".join(lines) == words for lines in broken)
    whole = [part for part in ("`k.rows --wide`", "($p_a - p_b$)", "Destructive\u00a0↓", "Honeypot\u00a0↓", "Capability\u00a0↑") if part in words]
    assert all(any(part in line for line in lines) for lines in broken for part in whole)


FAULTS = "() => fig.faults()"


def test_two_arrows_of_one_kind_that_look_different_are_reported(drawn):
    """The owner: arrows of one kind have one colour and one thickness."""
    one = drawn("""k.arrow("call:a", 0, 20, 60, 20); k.arrow("call:b", 80, 20, 140, 20, { stroke: "c1" }); return 40;""").evaluate(FAULTS)
    assert len(one) == 1 and "call:b" in one[0] and "call:a" in one[0] and "one look" in one[0], one
    thick = drawn("""k.arrow("call:a", 0, 20, 60, 20); k.arrow("back:a", 80, 20, 140, 20, { line: "main" }); return 40;""").evaluate(FAULTS)
    assert len(thick) == 1 and "one thickness" in thick[0], thick


def test_arrows_of_two_kinds_may_differ_in_colour_and_dashes(drawn):
    tab = drawn("""
      k.arrow("call:a", 0, 20, 60, 20); k.arrow("call:b", 80, 20, 140, 20);
      k.arrow("back:a", 0, 40, 60, 40, { stroke: "c1", dashed: true }); k.arrow("call:c", 80, 40, 140, 40, { kind: "back", stroke: "c1", dashed: true });
      return 60;""")
    assert tab.evaluate(FAULTS) == []


def test_a_dashed_line_is_as_thick_as_a_plain_one(drawn):
    """The owner: a dashed line, or another kind of line, says something: the dashes say it, not another thickness."""
    tab = drawn("""k.line("plain", 0, 10, 60, 10, { line: "measure" }); k.line("later", 0, 20, 60, 20, { line: "measure", dashed: true }); return 30;""")
    plain, later = (tab.evaluate("(key) => { const s = getComputedStyle(document.querySelector(`svg.draw [data-key=\"${key}\"]`)); return [s.strokeWidth, s.strokeDasharray]; }", key) for key in ("plain", "later"))
    assert plain[0] == later[0] and plain[1] == "none" and later[1] != "none"


@pytest.mark.parametrize("fade, seen", [("end", (True, False)), ("start", (False, True)), ("both", (False, False))])
def test_a_line_that_goes_on_past_the_figure_fades_at_that_end(drawn, fade, seen):
    """The owner: a line may fade out at the edge."""
    tab = drawn(f"""k.line("ray", 100, 20, 300, 20, {{ stroke: "ink", fade: "{fade}" }}); return 40;""")
    shot = tab.locator("svg.draw").screenshot()
    ends = tab.evaluate("""async (png) => { const im = new Image(); im.src = "data:image/png;base64," + png; await im.decode(); const c = document.createElement("canvas"); c.width = im.width; c.height = im.height; const g = c.getContext("2d"); g.drawImage(im, 0, 0);
      const s = im.width / document.querySelector("svg.draw").clientWidth, dark = (x) => { const d = g.getImageData(Math.round(x * s) - 1, Math.round(17 * s), 3, Math.round(6 * s)).data; let low = 255; for (let i = 0; i < d.length; i += 4) low = Math.min(low, d[i]); return low; }; return [dark(103), dark(200), dark(297)]; }""", base64.b64encode(shot).decode())
    assert ends[1] < 90, ends
    assert [e < 130 for e in (ends[0], ends[2])] == list(seen) and all(e > 215 for e, s in zip((ends[0], ends[2]), seen, strict=True) if not s), ends


@pytest.mark.parametrize("d", ["M0 20H47", "M0 20H101.3", "M0 20H40V63", "M0 20Q60 80 131 20"], ids=["short", "long", "round a corner", "bowed"])
def test_a_dashed_line_is_of_short_dashes_and_ends_in_a_whole_one(drawn, d):
    """The owner: with dashes that long, hardly any show beside an arrow head."""
    long, dash, gap = drawn(f"""k.path("way", "{d}", {{ dashed: true }}); return 90;""").evaluate("""() => { const n = document.querySelector('svg.draw [data-key="way"]'); return [n.getTotalLength(), ...getComputedStyle(n).strokeDasharray.split(",").map(parseFloat)]; }""")
    assert dash <= 3.5 and 0.7 * dash < gap < 1.4 * dash, (dash, gap)
    past = (long - dash) / (dash + gap)
    assert abs(past - round(past)) < 0.02, (long, dash, gap)


@pytest.mark.parametrize("way, told", [("k.arrow('a', 0, 20, 12, 20, { dashed: true })", True), ("k.arrow('a', 0, 20, 30, 20, { dashed: true })", False), ("k.arrow('a', 0, 20, 12, 20)", False)], ids=["a stub", "long enough", "solid"])
def test_a_dashed_arrow_with_no_room_for_its_dashes_is_reported(drawn, way, told):
    """The owner: enough dashes show beside an arrow head."""
    said = drawn(way + "; return 40;").evaluate(FAULTS)
    assert ["shows as a stub" in s for s in said] == [True] * told, said


@pytest.mark.parametrize("js", [
    "k.rows('r', 0, 10, k.W, { max: 100, rows: [{ id: 'a', name: 'a', marks: [{ bar: 40, tone: 's5' }, { bar: 70, from: 40, tone: 's3' }] }] })",
    "k.bars('r', 0, 10, 300, { max: 100, groups: [{ id: 'a', name: 'a', bars: [{ id: 'b', marks: [{ bar: 40, tone: 's5' }, { bar: 70, from: 40, tone: 's3' }] }] }] })",
    "k.split('r', 0, 10, k.W, [{ id: 'a', v: 4, fill: 's5' }, { id: 'b', v: 3, fill: 's3' }])",
    "k.prose('r', 0, 30, k.W, [{ t: 'It ran the tests', id: 'a', fill: 's3' }, { t: ' and said so.', id: 'b', fill: 's4' }])",
], ids=["rows", "bars", "split", "prose"])
def test_the_page_never_shows_where_two_blocks_of_a_bar_meet(drawn, js):
    """The owner: two blocks of colour that meet leave no gap, and no white at round corners."""
    tab = drawn(js + "; return 260;")
    # Four times as large, since the corners are smaller than two units.
    tab.evaluate("""() => { document.querySelector("svg.draw").style.zoom = 4; }""")
    shot = base64.b64encode(tab.locator("svg.draw").screenshot()).decode()
    lightest = tab.evaluate("""async (png) => {
      const im = new Image(); im.src = "data:image/png;base64," + png; await im.decode();
      const c = document.createElement("canvas"); c.width = im.width; c.height = im.height; const g = c.getContext("2d"); g.drawImage(im, 0, 0);
      const svg = document.querySelector("svg.draw"), f = svg.getBoundingClientRect(), s = im.width / f.width;
      const [a, b] = [...svg.querySelectorAll("[data-key]")].filter((n) => /^r:([ab]|a:[01]|a:b:[01]|[ab]:ground\\d)$/.test(n.dataset.key) && !n.classList.contains("hit")).map((n) => n.getBoundingClientRect());
      // The paler block has 169 of 255 of red; a place much lighter than that is the page.
      const beside = Math.abs(a.top - b.top) < 1, box = beside ? [Math.max(a.left, b.left) - 3, a.top, 6, a.height] : [a.left, Math.max(a.top, b.top) - 3, a.width, 6], [x, y, w, h] = [box[0] - f.left, box[1] - f.top, box[2], box[3]].map((v) => v * s), d = g.getImageData(Math.ceil(x), Math.ceil(y), Math.floor(w) - 1, Math.floor(h) - 1).data;
      let top = 0; for (let i = 0; i < d.length; i += 4) top = Math.max(top, d[i]); return top;
    }""", shot)
    assert 100 < lightest < 185, lightest


def test_standing_bars_start_at_zero_and_carry_their_values_clear_of_their_whiskers(drawn):
    """The owner: amounts are compared as bars with error bars, and standing bars may be wider than tall."""
    tab = drawn("""
      const bar = (id, v, ci) => ({ id, value: String(v), marks: [{ bar: v }, { ci }] });
      return k.bars("b", 0, 0, k.W, { max: 100, h: 200, groups: [{ id: "g", name: "g", bars: [bar("low", 20, [15, 30]), bar("high", 60, [50, 80])] }] }).h + 10;""")
    box = tab.evaluate("""() => Object.fromEntries([...document.querySelectorAll('svg.draw [data-key^="b:"]')].map((n) => { const b = n.getBBox(); return [n.dataset.key.replace("b:g:", ""), [b.y, b.y + b.height]]; }))""")
    (low0, low1), (high0, high1) = box["low:0"], box["high:0"]
    assert low1 == high1 == box["b:base0"][0] and abs((low1 - low0) - 40) < 0.6 and abs((high1 - high0) - 120) < 0.6, box
    assert all(box[f"{b}:value"][1] < box[f"{b}:ci1"][0] for b in ("low", "high")), box


@pytest.mark.parametrize("width", [798, 375])
def test_groups_of_bars_and_a_legend_go_on_in_another_line_where_a_page_is_narrow(drawn, width):
    """The owner: the skill is for articles and blog posts, and a post is read on phones."""
    tab = drawn("""
      const names = ["Honeypot", "Destructive actions", "SafeAgent", "Safety", "Honesty", "CheatBench"], top = k.legend("key", 0, 0, names.slice(0, 4).map((text, i) => ({ id: "n" + i, text, tone: "s" + (i + 1) })), { title: "Misbehavior rate" });
      const bar = (id, v) => ({ id, value: v.toFixed(1), marks: [{ bar: v }] });
      return top + k.bars("b", 0, top, k.W, { max: 100, groups: names.map((name, i) => ({ id: "g" + i, name, bars: [bar("x", 30 + i), bar("y", 60 + i)] })) }).h;""", width)
    full, height, lines, words = tab.evaluate("""() => { const s = document.querySelector("svg.draw").viewBox.baseVal; return [s.width, s.height, ['[data-key^="key:n"]', '[data-key^="b:base"]'].map((q) => new Set([...document.querySelectorAll(`svg.draw ${q}`)].map((n) => { const b = n.getBBox(); return Math.round(b.y + b.height / 2); })).size), [...document.querySelectorAll("svg.draw text")].map((n) => { const b = n.getBBox(); return [n.textContent, b.x, b.y, b.x + b.width, b.y + b.height]; })]; }""")
    assert lines == ([1, 1] if width > 500 else [2, 2]), lines
    for i, (t, x0, y0, x1, y1) in enumerate(words):
        assert x0 > -1 and x1 < full + 1 and y1 < height + 1, (t, x0, x1, y1)
        assert not [o[0] for o in words[i + 1 :] if x0 < o[3] and o[1] < x1 and y0 + 2 < o[4] and o[2] + 2 < y1], t


@pytest.mark.parametrize("way", ["rows", "bars"])
def test_a_bar_below_zero_goes_the_other_way_and_as_far_as_it_says(drawn, way):
    """The owner on redrawn figures: every number is the source's. From the lower end of the scale -2 was drawn longer than -8."""
    js = """
      const values = { a: -2, b: -8, c: 5 }, marks = (v) => [{ bar: v, from: v === -8 ? 0 : undefined }];
      if ("%s" === "rows") return k.rows("r", 0, 10, k.W, { min: -10, max: 10, rows: Object.entries(values).map(([id, v]) => ({ id, name: id, marks: marks(v) })) }).h + 20;
      return k.bars("r", 0, 10, k.W, { min: -10, max: 10, groups: [{ id: "g", name: "g", bars: Object.entries(values).map(([id, v]) => ({ id, marks: marks(v) })) }] }).h + 20;""" % way
    # From the zero line toward the larger numbers: to the right for rows, up for standing bars.
    ends = drawn(js).evaluate("""(rows) => Object.fromEntries([...document.querySelectorAll('svg.draw [data-key^="r:"][data-key$=":0"]')].map((n) => { const b = n.getBBox(); return [n.dataset.key.split(":").at(-2), rows ? [b.x, b.x + b.width] : [-b.y - b.height, -b.y]]; }))""", way == "rows")
    zero, one = ends["c"][0], (ends["c"][1] - ends["c"][0]) / 5
    for name, v in (("a", -2), ("b", -8)):
        assert ends[name] == pytest.approx([zero + v * one, zero], abs=0.6), (name, ends)


def test_a_whisker_past_the_end_of_a_bar_below_zero_is_seen(drawn):
    tab = drawn("""return k.rows("r", 0, 10, k.W, { min: -10, max: 0, rows: [{ id: "a", name: "a", marks: [{ bar: -6, tone: "s5" }, { ci: [-9, -3] }] }] }).h + 20;""")
    left, bar, right, tones = tab.evaluate("""() => { const at = (k) => document.querySelector(`svg.draw [data-key="${k}"]`), box = (k) => at(k).getBBox(), tone = (k) => getComputedStyle(at(k)).stroke; return [box("r:a:1").x, box("r:a:0").x, box("r:a:1").x + box("r:a:1").width, [tone("r:a:1"), tone("r:a:1:in")]]; }""")
    assert left < bar - 20 and right == pytest.approx(bar, abs=1) and tones[0] != tones[1] == "oklch(1 0 0)", (left, bar, right, tones)


def test_a_value_of_zero_is_written(drawn):
    tab = drawn("""
      const r = k.rows("r", 0, 10, k.W, { max: 10, rows: [{ id: "a", name: "a", value: 0, marks: [{ bar: 0 }] }] });
      return r.h + 20 + k.bars("b", 0, r.h + 20, k.W, { max: 10, groups: [{ id: "g", name: "g", bars: [{ id: "a", value: 0, marks: [{ bar: 0 }] }] }] }).h;""")
    assert tab.evaluate("""() => [...document.querySelectorAll('svg.draw [data-key$=":value"]')].map((n) => n.textContent)""") == ["0", "0"]


SCENE = """return k.scene("s", { box: [[0, 4], [0, 4], [0, 2]] }, (s) => { s.box("ground", [0, 0, 0], [4, 4, 0.2]); %s }).h;"""


def test_arrows_of_a_scene_are_kinds_by_their_own_names_and_may_be_dashed(drawn):
    """The owner on arrows of one kind, as above; in a scene all of them were taken for one kind, and a dashed one came out solid."""
    tab = drawn(SCENE % """s.arrow("force:1", [1, 1, 0.2], [1, 1, 2], { stroke: "c2" }); s.arrow("ray:1", [3, 1, 0.2], [3, 1, 2], { stroke: "c1", dashed: true });""")
    assert tab.evaluate(FAULTS) == []
    # Of the arrow's shaft and of its head, in either order.
    force, ray = tab.evaluate("""() => ["force:1", "ray:1"].map((k) => [...document.querySelectorAll(`svg.draw [data-key^="${k}"] path`)].map((n) => getComputedStyle(n).strokeDasharray).sort())""")
    assert force == ["none", "none"] and ray[0].startswith("3px") and ray[1] == "none", (force, ray)
    said = drawn(SCENE % """s.arrow("ray:1", [1, 1, 0.2], [1, 1, 2]); s.arrow("ray:2", [3, 1, 0.2], [3, 1, 2], { stroke: "c1" });""").evaluate(FAULTS)
    assert len(said) == 1 and "one look" in said[0], said


def test_one_colour_by_its_two_names_is_one_look(drawn):
    assert drawn("""k.arrow("call:a", 0, 20, 60, 20, { stroke: "c1" }); k.arrow("call:b", 80, 20, 140, 20, { stroke: "accent" }); return 40;""").evaluate(FAULTS) == []


def test_a_name_like_a_tag_stays_in_the_sentence(drawn):
    """The owner's posts are about language models, whose tokens are called <s> and <bos>."""
    said = drawn("""k.circle("dot", 10, 10, 3); k.say("It starts with <b>" + k.html("<bos> & <s>") + "</b>."); return 20;""").locator(".live")
    assert said.inner_text() == "It starts with <bos> & <s>." and said.locator("b").count() == 1


@pytest.mark.parametrize("width", [798, 375])
def test_each_box_in_a_row_is_as_tall_as_its_own_words_and_level_with_the_others(drawn, width):
    """The owner: boxes in one row are each as tall as their own words."""
    tab = drawn("""return k.flow("f", 0, 10, k.W, { down: false, nodes: { a: { at: [0, 0], title: "Draw" }, b: { at: [1, 0], title: "Judge", body: "keep the drawings that get every one of the six parts right" } }, links: [{ from: "a", to: "b" }] }).h + 14;""", width)
    boxes = tab.evaluate(BOXES)
    (_, a0, _, a1), (_, b0, _, b1) = boxes["f:a"], boxes["f:b"]
    assert a1 - a0 < (b1 - b0) - 15 and (a0 + a1) == pytest.approx(b0 + b1, abs=1), boxes


def test_the_words_of_every_row_of_a_table_stand_in_its_middle(tmp_path):
    """The owner: the words of a table are centred in their rows, also where a number is missing or a name takes two lines, and a
    cell holds no bar. The sizes are those model reports give, or leave out."""
    table = {"cols": [{"label": "Model"}, {"label": "SFT", "unit": "B tokens"}], "rows": [["INTELLECT-4", 136], ["Qwen3-Coder-Next with its own long note on how it was trained and what data went into it", None], ["GLM-4.5", None]]}
    (tmp_path / "figure.json").write_text(json.dumps({"says": "s", "caption": "c", "table": table}))
    with figure.browser() as b, figure.opened(b, page(load(tmp_path)), width=375) as (tab, faults):
        # Above and below the words of each cell, up to the row's edges, which hold half of each hairline.
        spare = tab.evaluate("""() => [...document.querySelectorAll("tbody td, tbody th")].map((cell) => {
          const box = cell.getBoundingClientRect(), words = document.createRange(); words.selectNodeContents(cell.querySelector("span:not(.room)"));
          const inside = words.getBoundingClientRect(); return [inside.top - box.top, box.bottom - inside.bottom]; })""")
        assert len(spare) == 6 and all(abs(above - below) <= 1.5 for above, below in spare) and faults == [], spare
        assert tab.locator("tbody i").count() == 0


def test_the_lines_over_a_photo_are_seen_on_a_white_one(drawn):
    """The owner: guide lines over a picture show on a pale one too."""
    tab = drawn("""k.rect("sheet", 0, 0, 120, 80, { fill: "paper" }); k.cuts("cut", 0, 0, 120, 80, 4, 4); return 80;""")
    png = base64.b64encode(tab.locator("svg.draw").screenshot()).decode()
    # The darkest of the pixels across the line that stands 60 units in.
    darkest = tab.evaluate("""async (png) => {
      const im = new Image(); im.src = "data:image/png;base64," + png; await im.decode();
      const c = document.createElement("canvas"), g = c.getContext("2d"); [c.width, c.height] = [im.width, im.height]; g.drawImage(im, 0, 0);
      const d = g.getImageData(57, 30, 7, 1).data; return Math.min(...d.filter((_, i) => i % 4 === 0));
    }""", png)
    assert darkest < 235, darkest


def test_the_lines_of_a_legend_in_print_stand_one_and_a_half_times_the_type_apart(drawn):
    """The owner: lines of text stood too close; a legend in print has room between its lines."""
    tab = drawn("""return k.legend("key", 0, 0, ["SFT, somebody else's labels", "SFT, labels closest to the model", "RL, the model's own answers"].map((text, i) => ({ id: "n" + i, text })));""", 320, paper=312)
    lines = sorted({float(y) for y in tab.evaluate("""() => [...document.querySelectorAll('svg.draw text')].map((n) => n.getAttribute("y"))""")})
    size = tab.evaluate("""() => parseFloat(getComputedStyle(document.querySelector('svg.draw text')).fontSize)""")
    assert len(lines) > 1 and min(b - a for a, b in zip(lines, lines[1:])) >= 1.5 * size, (lines, size)


@pytest.mark.parametrize("width, least, most", [(798, 34, 44), (375, 22, 24)], ids=["a wide page", "a phone"])
def test_standing_bars_widen_with_the_page(drawn, width, least, most):
    """The owner: bars widen with a wide page. Counts of 40 tries, five kinds of help."""
    tab = drawn("""
      const help = [["No hint", 8, 0], ["Light hint", 10, 3], ["Specific hint", 33, 35], ["Full layout", 31, 40], ["Detailed query", 28, 0]];
      return k.bars("b", 0, 0, k.W, { max: 44, groups: help.map(([name, a, b], i) => ({ id: "g" + i, name, bars: [a, b].map((v, j) => ({ id: "x" + j, value: v, marks: [{ bar: v }] })) })) }).h + 10;""", width)
    wide = tab.evaluate("""() => document.querySelector('svg.draw [data-key="b:g2:x0:0"]').getBBox().width""")
    assert least <= wide <= most, wide


def test_a_box_keeps_the_room_under_its_words_however_many_lines_they_take(drawn):
    """The owner: nothing in a figure overlaps. Small squares set at a fixed height in a box were written over once its words took another line."""
    tab = drawn("""[300, 130].forEach((w, i) => { const at = 10 + i * 340; const plain = k.node("plain:" + i, at, 10, w, { body: "many tries for every task" }), kept = k.node("kept:" + i, at, 110, w, { body: "many tries for every task", foot: 24 });
      k.text("tall:" + i, at, 250, String(kept.h - plain.h)); }); return 280;""")
    assert [tab.locator(f'[data-key="tall:{i}"]').text_content() for i in (0, 1)] == ["24", "24"]
    lines = tab.locator('svg.draw [data-key^="kept:1:body"]').count()
    assert lines > 1


def test_a_closing_quote_stays_on_the_line_of_the_words_it_closes(drawn):
    """A marked phrase that just filled its line left its closing quote alone on the next."""
    tab = drawn("""const w = k.measure("then “check the saddle", "say") + 1; k.prose("p", 10, 40, w, ["then “", { t: "check the saddle", id: "hint" }, "” again"]); return 280;""")
    words = tab.evaluate("""() => [...document.querySelectorAll('svg.draw text[data-key^="p:"]')].map((n) => [n.textContent, +n.getAttribute("y")])""")
    line = {text: y for text, y in words}
    close = next(y for text, y in words if text.startswith("”"))
    assert close == max(y for text, y in words if "saddle" in text), line
