"""Intent: the owner asked that every figure on a web page answer the pointer, as those of https://www.wheresryan.sh do, and
that the words in one can be selected with the mouse."""

import json
import sys

import pytest
from conftest import SKILL

import figure
from build import load, page

INK = """key => { const n = document.querySelector(`.fgs svg.draw [data-key="${key}"]`), s = getComputedStyle(n); return s.fill + " " + s.stroke; }"""
COPIED = """() => { let got = null; document.addEventListener("copy", (e) => { got = e.clipboardData.getData("text/plain") || getSelection().toString(); }, { once: true }); document.execCommand("copy"); return got; }"""


def key(tab, name):
    return tab.locator(f'.fgs svg.draw [data-key="{name}"]')


def settled(tab):
    tab.evaluate("() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)))")


def over(tab, selector):
    # Found and measured in one step: the figure replaces its elements on every redraw.
    box = tab.evaluate("s => document.querySelector(s).getBoundingClientRect().toJSON()", f".fgs svg.draw {selector}")
    tab.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    settled(tab)


def drag(tab, first, last):
    """From the start of one line of words to the end of another, as a hand selects them."""
    a, b = first.bounding_box(), last.bounding_box()
    tab.mouse.move(a["x"] + 1, a["y"] + a["height"] / 2)
    tab.mouse.down()
    tab.mouse.move(b["x"] + b["width"] - 1, b["y"] + b["height"] / 2, steps=8)
    tab.mouse.up()
    settled(tab)


ROWS = 'k.rows("way", 0, 10, k.W, { max: 40, rows: [{ id: "xz", name: "xz", marks: [{ bar: 25.6 }] }, { id: "gzip", name: "gzip", marks: [{ bar: 30.2 }] }] }); return 280;'
BARS = """k.bars("set", 0, 10, k.W, { max: 100, groups: ["cat", "dog"].map((id) => ({ id, name: id, bars: [{ id: "p", value: "9", marks: [{ bar: 90 }] }] })) }); return 280;"""
SPLIT = 'k.split("memory", 0, 40, k.W, [{ id: "weight", v: 4, label: "weight" }, { id: "adam", v: 8, label: "Adam", fill: "s4" }]); return 280;'
CHAIN = """const n = (title, at) => ({ title, at }); k.flow("f", 0, 10, k.W, { nodes: { a: n("Tasks", [0, 0]), b: n("Draw", [1, 0]), c: n("Judge", [2, 0]), d: n("Train", [3, 0]), e: n("Release", [3, 1]) },
  links: [{ from: "a", to: "b" }, { from: "b", to: "c" }, { from: "c", to: "d" }]%s }); return 280;"""


@pytest.mark.parametrize("js, pointed, back, kept", [
    (ROWS, "way:xz:name", "way:gzip:name", "way:xz:name"),
    (BARS, "set:cat:p:0", "set:dog:p:0", "set:cat:p:0"),
    (SPLIT, "memory:weight:label", "memory:adam", "memory:weight"),
    (CHAIN % "", "f:c", "f:a", "f:b"),
    (CHAIN % "", "f:c", "f:e", "f:d"),
    (CHAIN % ", trace: true", "f:c", "f:e", "f:a"),
], ids=["a row", "a group of bars", "a part of a whole", "two boxes away", "a box not joined", "a traced way"])
def test_what_is_pointed_at_stays_lit_and_the_rest_steps_back_until_the_pointer_leaves(drawn, js, pointed, back, kept):
    """A row or a box is pointed at by its words too, which lie over the area that answers."""
    tab = drawn(js)
    before = {name: tab.evaluate(INK, name) for name in (back, kept)}
    over(tab, f'[data-key="{pointed}"]')
    assert tab.evaluate(INK, back) != before[back]
    assert tab.evaluate(INK, kept) == before[kept]
    tab.mouse.move(0, 0)
    settled(tab)
    assert tab.evaluate(INK, back) == before[back]


CURVES = """const ax = k.axes("c", { x: 40, y: 30, w: 700, h: 200, xd: [1, 8], yd: [0, 1], xt: [1, 8], yt: [0, 1] });
  k.curve("up", ax, [[1, 0.2], [2, 0.4], [4, 0.6], [8, 0.9]]); return 280;"""


def test_the_upright_line_of_a_chart_follows_the_pointer_to_the_nearest_point(drawn):
    tab = drawn(CURVES)
    assert tab.locator(".cursor").count() == 0
    frame = tab.locator("svg.draw").bounding_box()
    # From 1 to 8 over 700 units starting at 40, so 4 stands at 340 and 8 at 740.
    for x, stands, says in [(330, 340, "4"), (700, 740, "8")]:
        tab.mouse.move(frame["x"] + x, frame["y"] + 120)
        settled(tab)
        tab.wait_for_function("x => Math.abs(document.querySelector('.cursor').getBBox().x - x) < 0.5", arg=stands)
        assert key(tab, "c:stop:at").text_content() == says
        assert key(tab, "up:stop").count() == 1
    tab.mouse.move(0, 0)
    settled(tab)
    assert tab.locator(".cursor").count() == 0


def test_a_value_that_appears_beside_a_name_in_the_legend_moves_nothing(drawn):
    tab = drawn("""k.legend("l", 0, 10, [{ id: "a", text: "cat", room: "100%", value: k.pointer ? "98%" : null }, { id: "b", text: "tiger" }]);
      k.hit("plot", 0, 40, 200, 60); return 280;""")
    name = key(tab, "l:b:name")
    before = name.bounding_box()
    over(tab, '[data-hit="plot"]')
    assert key(tab, "l:a:value").text_content() == "98%" and name.bounding_box() == before


def test_a_cell_of_a_table_lights_its_row_and_column(chromium_page):
    tab = chromium_page(SKILL / "examples/clip-models")
    word = lambda row, column: tab.locator("tbody tr[data-r]").nth(row).locator("td").nth(column)
    ink = lambda cell: cell.evaluate("n => getComputedStyle(n).color")
    before = [ink(word(row, column)) for row, column in [(0, 0), (0, 1), (1, 0)]]
    word(1, 1).hover()
    after = [ink(word(row, column)) for row, column in [(0, 0), (0, 1), (1, 0)]]
    assert after[0] != before[0] and after[1:] == before[1:]
    tab.mouse.move(0, 0)
    assert ink(word(0, 0)) == before[0]


@pytest.fixture
def chromium_page():
    with figure.browser() as b:
        opened = []

        def show(folder, moving=False):
            opened.append(figure.opened(b, page(load(folder)), width=798, moving=moving))
            tab, faults = opened[-1].__enter__()
            assert faults == []
            return tab

        yield show
        for one in reversed(opened):
            one.__exit__(None, None, None)


SENTENCE = "Each try is judged, and only the ones that pass are kept."
WRAPPED = f'k.wrap("say", 10, 40, 200, "{SENTENCE}", {{ class: "say" }}); k.text("other", 10, 140, "on a line of its own", {{ class: "say" }}); return 280;'


def test_words_are_selected_and_a_sentence_over_several_lines_is_copied_as_one(drawn):
    tab = drawn(WRAPPED)
    lines = tab.locator('.fgs svg.draw [data-key^="say:l"]')
    assert lines.count() > 1
    drag(tab, lines.first, key(tab, "other"))
    assert tab.evaluate(COPIED) == f"{SENTENCE}\non a line of its own"


def test_words_stay_selected_while_the_figure_plays(tmp_path, chromium_page):
    (tmp_path / "figure.json").write_text(json.dumps({"says": "s", "caption": "c", "play": {"seconds": 4, "loop": True}}))
    (tmp_path / "figure.js").write_text('function draw(k) { k.text("word", 10, 40, "temperature"); k.circle("dot", 20 + 100 * k.time, 100, 4); return 280; }')
    tab = chromium_page(tmp_path, moving=True)
    tab.clock.run_for(500)
    dot = lambda: key(tab, "dot").get_attribute("cx")
    box = key(tab, "word").bounding_box()
    tab.mouse.dblclick(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    held = dot()
    tab.clock.run_for(1000)
    assert tab.evaluate("() => getSelection().toString()") == "temperature" and dot() == held
    tab.evaluate("() => getSelection().removeAllRanges()")
    tab.clock.run_for(1000)
    assert dot() != held


@pytest.mark.skipif(sys.platform != "darwin", reason="-apple-system is a font of Apple's systems")
def test_the_check_reads_words_as_wide_as_the_reader_sees_them(drawn):
    """The check's browser took -apple-system for Helvetica, narrower than the reader's San Francisco, and missed overlaps."""
    tab = drawn('k.text("w", 0, 40, "Decompressed, MB per second; longer is better", { class: "say" }); return 280;')
    drawn_width, size = tab.evaluate("""() => { const n = document.querySelector('[data-key="w"]'); return [n.getComputedTextLength(), getComputedStyle(n).fontSize]; }""")
    system = tab.evaluate("""([size]) => { const c = document.createElement("canvas").getContext("2d"); c.font = `${size} system-ui`; return c.measureText("Decompressed, MB per second; longer is better").width; }""", [size])
    assert drawn_width == pytest.approx(system, abs=1)
