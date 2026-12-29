"""Intent: the owner asked that pointing at a figure makes something easier to see than the still picture does, as the figures of
https://www.wheresryan.sh do, and that the words in one can be selected with the mouse."""

import json
import sys

import pytest
from conftest import SKILL, box_of

import figure
from build import load, page

INKS = """() => [...document.querySelectorAll(".fgs svg.draw [data-key]")].map((n) => { const s = getComputedStyle(n); return [n.dataset.key, s.fill, s.stroke, s.opacity]; })"""
COPIED = """() => { let got = null; document.addEventListener("copy", (e) => { got = e.clipboardData.getData("text/plain") || getSelection().toString(); }, { once: true }); document.execCommand("copy"); return got; }"""


def key(tab, name):
    return tab.locator(f'.fgs svg.draw [data-key="{name}"]')


def settled(tab):
    tab.evaluate("() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)))")


def over(tab, selector):
    box = box_of(tab, f".fgs svg.draw {selector}")
    tab.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    settled(tab)


def drag(tab, first, last):
    """From the start of one line of words to the end of another, as a hand selects them."""
    a, b = box_of(tab, first), box_of(tab, last)
    tab.mouse.move(a["x"] + 1, a["y"] + a["height"] / 2)
    tab.mouse.down()
    tab.mouse.move(b["x"] + b["width"] - 1, b["y"] + b["height"] / 2, steps=8)
    tab.mouse.up()
    settled(tab)


ROWS = 'k.rows("way", 0, 10, k.W, { max: 40, rows: [{ id: "xz", name: "xz", marks: [{ bar: 25.6 }] }, { id: "gzip", name: "gzip", marks: [{ bar: 30.2 }] }] }); return 280;'
BARS = """k.bars("set", 0, 10, k.W, { max: 100, groups: ["cat", "dog"].map((id) => ({ id, name: id, bars: [{ id: "p", value: "9", marks: [{ bar: 90 }] }] })) }); return 280;"""
SPLIT = 'k.split("memory", 0, 40, k.W, [{ id: "weight", v: 4, label: "weight" }, { id: "adam", v: 8, label: "Adam", fill: "s4" }]); return 280;'
CHAIN = """const n = (title, at) => ({ title, at }); k.flow("f", 0, 10, k.W, { nodes: { a: n("Tasks", [0, 0]), b: n("Draw", [1, 0]), c: n("Judge", [2, 0]), d: n("Train", [3, 0]), e: n("Release", [3, 1]) },
  links: [{ from: "a", to: "b" }, { from: "b", to: "c" }, { from: "c", to: "d" }] }); return 280;"""


@pytest.mark.parametrize("js, pointed", [(ROWS, "way:xz:name"), (BARS, "set:cat:p:0"), (SPLIT, "memory:weight:label"), (CHAIN, "f:c")], ids=["a row", "a group of bars", "a part of a whole", "a box"])
def test_pointing_at_a_part_leaves_every_mark_as_dark_as_it_was(drawn, js, pointed):
    """The owner: a hover that only lights or shows what is already there is no use."""
    tab = drawn(js)
    before = tab.evaluate(INKS)
    over(tab, f'[data-key="{pointed}"]')
    assert tab.evaluate(INKS) == before


CURVES = """const ax = k.axes("c", { x: 40, y: 30, w: 700, h: 200, xd: [1, 8], yd: [0, 1], xt: [1, 8], yt: [0, 1] });
  k.curve("up", ax, [[1, 0.2], [2, 0.4], [4, 0.6], [8, 0.9]]); return 280;"""


def test_the_upright_line_of_a_chart_stands_where_the_pointer_is_between_two_points(drawn):
    """The owner: the grey line goes with the mouse and shows where it crosses the curve."""
    tab = drawn(CURVES)
    frame = box_of(tab, "svg.draw")
    # From 1 to 8 over 700 units starting at 40, so 290 is at 3.5, between the points at 340 (4) and 140 (2).
    tab.mouse.move(frame["x"] + 290, frame["y"] + 120)
    line, dot = tab.locator("line.reading"), tab.locator("circle.reading.cursor")
    assert float(line.get_attribute("x1")) == pytest.approx(290, abs=0.5)
    # Between (2, 0.4) and (4, 0.6) the drawn line is straight on screen: three quarters of the way is 0.55.
    assert (float(dot.get_attribute("cx")), float(dot.get_attribute("cy"))) == pytest.approx((290, 230 - 0.55 * 200), abs=0.5)
    assert tab.locator("text.reading", has_text="3.5").count() == 1
    tab.mouse.move(0, 0)
    assert line.get_attribute("visibility") == "hidden" and dot.get_attribute("visibility") == "hidden"


def test_a_value_that_appears_beside_a_name_in_the_legend_moves_nothing(drawn):
    tab = drawn("""k.legend("l", 0, 10, [{ id: "a", text: "cat", room: "100%", value: k.pointer ? "98%" : null }, { id: "b", text: "tiger" }]);
      k.hit("plot", 0, 40, 200, 60); return 280;""")
    name = '.fgs svg.draw [data-key="l:b:name"]'
    before = box_of(tab, name)
    over(tab, '[data-hit="plot"]')
    assert key(tab, "l:a:value").text_content() == "98%" and box_of(tab, name) == before


def test_pointing_at_a_cell_of_a_table_colours_no_cell(chromium_page):
    """The owner: a hover that only lights what is already there is no use."""
    tab = chromium_page(SKILL / "examples/clip-models")
    cells = lambda: tab.locator("tbody :is(td, th)").evaluate_all("all => all.map((n) => [getComputedStyle(n).color, getComputedStyle(n).backgroundColor])")
    before = cells()
    tab.locator("tbody tr[data-r]").nth(1).locator("td").nth(1).hover()
    assert cells() == before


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
    lines = '.fgs svg.draw [data-key^="say:l"]'
    assert tab.locator(lines).count() > 1
    drag(tab, lines, '.fgs svg.draw [data-key="other"]')
    assert tab.evaluate(COPIED) == f"{SENTENCE}\non a line of its own"


def test_words_stay_selected_while_the_figure_plays(tmp_path, chromium_page):
    (tmp_path / "figure.json").write_text(json.dumps({"says": "s", "caption": "c", "play": {"seconds": 4, "loop": True}}))
    (tmp_path / "figure.js").write_text('function draw(k) { k.text("word", 10, 40, "temperature"); k.circle("dot", 20 + 100 * k.time, 100, 4); return 280; }')
    tab = chromium_page(tmp_path, moving=True)
    tab.clock.run_for(500)
    dot = lambda: key(tab, "dot").get_attribute("cx")
    box = box_of(tab, '.fgs svg.draw [data-key="word"]')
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
