"""Intent: the owner asked that where curves share axes and every x has a value, a grey line goes with the pointer and shows
the value of each where it crosses them, with no delay behind the hand; that near a measured point the line settles on it,
gently enough that every x beside it is still read, with a larger dot only once it is on the point; that where the x goes only from stop to stop there
is no line and the dots of the nearest stop are picked out; that on a scatter only a real point is picked out, and nothing
where there is none; that a click answers at once; and that where values are read, nothing lies on anything else."""

import json
import math

import pytest
from conftest import SKILL, box_of
from hypothesis import HealthCheck, given, seed, settings
from hypothesis import strategies as st

import figure
from build import load, page

# Two curves that cross, named at their ends. The plot starts at 40 and is 140 narrower than the drawing, which is 750 wide on a page of 798.
CROSSING = """const ax = k.axes("c", { x: 40, y: 30, w: k.W - 140, h: 200, xd: [0, 10], yd: [0, 1], xt: [0, 5, 10], yt: [0, 0.5, 1], say: (v) => v.toFixed(2) });
  k.curve("c:up", ax, [[0, 0], [10, 1]], { name: "up" }); k.curve("c:down", ax, [[0, 1], [10, 0]], { name: "down", stroke: "c2" });
  k.ends("n", ax.x + ax.w + 7, [{ id: "up", y: ax.y + 20, text: "up" }, { id: "down", y: ax.y + 180, text: "down" }]); return 270;"""

# What the page shows, read in the same task as the event that moved the pointer: nothing that waits for a frame, a timer or a spring can have run.
MOVED = """([x, y]) => {
  const svg = document.querySelector("svg.draw"), r = svg.getBoundingClientRect();
  svg.dispatchEvent(new PointerEvent("pointermove", { clientX: r.left + x, clientY: r.top + y, bubbles: true }));
  const shown = (q) => [...svg.querySelectorAll(q)].filter((n) => n.getAttribute("visibility") !== "hidden");
  return { line: shown("line.reading").map((n) => +n.getAttribute("x1")), dots: shown("circle.reading.cursor").map((n) => [+n.getAttribute("cx"), +n.getAttribute("cy")]),
    values: shown("text.reading").map((n) => n.textContent).filter(Boolean) };
}"""


def snapped(x, points):
    """The approved setting: held on a point within 5 pixels, free from 10, even in between; near neighbours halve the way."""
    near = min(points, key=lambda p: abs(p - x))
    d, side = abs(x - near), 1 if x > near else -1
    beyond = [p for p in points if (p - near) * side > 0.01]
    free = min([10] + [abs(p - near) / 2 for p in beyond])
    if d <= free / 2:
        return near
    return x if d >= free else near + side * (d - free / 2) * 2


@pytest.mark.parametrize("width", [343, 592, 798])
def test_a_recorded_hand_is_followed_in_each_of_its_own_events(drawn, width):
    """The owner: lines shown on hover must reach the mouse at once, as if stuck to the hand."""
    trace = json.loads((SKILL.parents[1] / "tests/fixtures/hand-track.json").read_text())["x"]
    tab = drawn(CROSSING, width)
    wide = tab.evaluate("document.querySelector('svg.draw').viewBox.baseVal.width") - 140
    for share in trace:
        seen = tab.evaluate(MOVED, [40 + share * wide, 120])
        x = snapped(40 + share * wide, [40, 40 + wide])
        assert seen["line"] == pytest.approx([x], abs=0.05), share
        up = (x - 40) / wide
        assert [d for dot in seen["dots"] for d in dot] == pytest.approx([x, 230 - up * 200, x, 30 + up * 200], abs=0.6), share


@pytest.mark.parametrize("share, values", [(0.3, ["≈0.30", "≈0.70", "3"]), (0.995, ["1.00", "0.00", "10"])], ids=["between points", "within reach of a point"])
def test_a_value_between_measured_points_is_marked_as_near(drawn, share, values):
    """The approved design: a value between two measured points carries ≈, and near a point the measured value stands."""
    tab = drawn(CROSSING)
    assert sorted(tab.evaluate(MOVED, [40 + share * 610, 120])["values"]) == sorted(values)


# Two side by side, each of two curves over three named places; the plots start at 40 and 440 and are 300 wide.
STOPS = """for (const [id, x] of [["a", 40], ["b", 440]]) { const ax = k.axes(id, { x, y: 30, w: 300, h: 200, xd: [0, 2], yd: [0, 1], xt: [0, 1, 2], yt: [0, 1], fx: (v) => ["low", "mid", "high"][v] });
  k.curve(id + ":up", ax, [[0, 0.2], [1, 0.5], [2, 0.8]], { dots: true }); k.curve(id + ":flat", ax, [[0, 0.1], [1, 0.1], [2, 0.1]], { dots: true, stroke: "c2" }); } return 270;"""


def test_charts_of_categories_pick_out_the_nearest_ones_dots_with_no_line(drawn):
    """The owner: where the line cannot stand between two points it says nothing more, so the points grow a little instead."""
    tab = drawn(STOPS)
    seen = tab.evaluate(MOVED, [150, 120])
    assert seen["line"] == []
    assert [d for dot in seen["dots"] for d in dot] == pytest.approx([190, 130, 190, 210, 590, 130, 590, 210])
    assert seen["values"].count("0.5") == 2 and seen["values"].count("mid") == 2
    # The arrow keys go from one category to the next.
    tab.locator("svg.draw").press("ArrowRight")
    assert float(tab.locator("circle.reading.cursor").first.get_attribute("cx")) == 340


@seed(2026)
@settings(max_examples=60, deadline=None, database=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(curves=st.lists(st.lists(st.integers(0, 100), min_size=5, max_size=5), min_size=1, max_size=4), stops=st.integers(2, 5), pointer=st.tuples(st.floats(40, 640), st.floats(30, 230)))
def test_anywhere_on_a_chart_of_stops_the_dots_are_the_nearest_stops_and_no_line_shows(drawn, curves, stops, pointer):
    """The owner: where the x can only stop at a few places there is no grey line, whatever the chart holds."""
    curves = [ys[:stops] for ys in curves]
    tab = drawn(f"""const ax = k.axes("c", {{ x: 40, y: 30, w: 600, h: 200, xd: [0, {stops - 1}], yd: [0, 100], xt: [0, {stops - 1}], yt: [0, 100], stops: {list(range(stops))} }});
      {json.dumps(curves)}.forEach((ys, i) => k.curve("c:" + i, ax, ys.map((v, j) => [j, v]), {{ dots: true }})); return 270;""")
    seen = tab.evaluate(MOVED, list(pointer))
    step = 600 / (stops - 1)
    nearest = min(range(stops), key=lambda j: abs(40 + j * step - pointer[0]))
    assert seen["line"] == []
    assert [d for dot in seen["dots"] for d in dot] == pytest.approx([d for ys in curves for d in (40 + nearest * step, 230 - 2 * ys[nearest])], abs=0.01)


def cloud(points):
    """A scatter of two kinds of run over x from 0 to 10 and y from 0 to 100, on a plot 600 by 200 whose corner is at 40, 230."""
    return f"""k.legend("key", 0, 0, [{{ id: "a", text: "SFT", room: "00.00" }}, {{ id: "b", text: "RL", tone: "c1", room: "00.00" }}]);
      const ax = k.axes("c", {{ x: 40, y: 30, w: 600, h: 200, xd: [0, 10], yd: [0, 100], xt: [0, 5, 10], yt: [0, 100] }});
      k.scatter("run", ax, [{{ id: "a", points: {json.dumps(points[0])}, stroke: "s3" }}, {{ id: "b", points: {json.dumps(points[1])}, stroke: "c1" }}]); return 270;"""


def test_a_scatter_reads_its_real_points_and_nothing_between_them(drawn):
    """The owner: where no point of a kind is, no dot and no value of it show; no line and no average."""
    tab = drawn(cloud([[[2, 40], [8, 20]], [[2, 60]]]))
    seen = tab.evaluate(MOVED, [163, 152])
    assert seen == {"line": [], "dots": [[160, 150]], "values": ["40", "2"]}
    assert tab.evaluate(MOVED, [280, 150]) == {"line": [], "dots": [], "values": []}
    # The arrow keys go from point to point, from the low x to the high.
    svg, at = tab.locator("svg.draw"), lambda: tab.evaluate("""() => [...document.querySelectorAll("circle.reading.cursor")].filter((n) => n.getAttribute("visibility") !== "hidden").map((n) => [+n.getAttribute("cx"), +n.getAttribute("cy")])""")
    seen = []
    for _ in range(4):
        svg.press("ArrowRight")
        seen += at()
    assert seen == [[160, 110], [160, 150], [520, 190], [520, 190]]


runs = st.lists(st.tuples(st.integers(0, 100).map(lambda v: v / 10), st.integers(0, 100)).map(list), min_size=1, max_size=12)


@seed(2026)
@settings(max_examples=80, deadline=None, database=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(points=st.tuples(runs, runs), pointer=st.tuples(st.floats(40, 640), st.floats(30, 230)), near=st.integers(0, 23), by=st.tuples(st.floats(-10, 10), st.floats(-10, 10)), on_one=st.booleans())
def test_anywhere_on_a_scatter_only_the_nearest_real_point_within_reach_is_shown(drawn, points, pointer, near, by, on_one):
    """The owner: only a real point can be pointed at, with its own value, and where there is none nothing shows."""
    every = [(40 + 60 * x, 230 - 2 * y, x, y) for kind in points for x, y in kind]
    if on_one:
        px, py, *_ = every[near % len(every)]
        pointer = (min(640, max(40, px + by[0])), min(230, max(30, py + by[1])))
    tab = drawn(cloud(points))
    seen = tab.evaluate(MOVED, list(pointer))
    away = [math.dist(pointer, p[:2]) for p in every]
    assert seen["line"] == []
    if min(away) > 8.01:
        assert seen["dots"] == [] and seen["values"] == []
    elif min(away) < 7.99:
        nearest = [p for p, far in zip(every, away) if far < min(away) + 1e-6]
        assert len(seen["dots"]) == 1 and any(seen["dots"][0] == pytest.approx(p[:2], abs=0.01) and sorted(seen["values"]) == sorted([f"{p[2]:g}", f"{p[3]:g}"]) for p in nearest), seen


@pytest.mark.parametrize("key", ["pointer", "keys"])
def test_a_redraw_puts_the_reading_back_where_it_was_on_a_log_axis(tmp_path, key):
    """The owner: the grey line and its values are of the x under the pointer, which a redraw does not move."""
    (tmp_path / "figure.json").write_text(json.dumps({"says": "s", "caption": "c", "tabs": [{"id": "a", "label": "one"}, {"id": "b", "label": "two"}]}))
    (tmp_path / "figure.js").write_text("""function draw(k) { const ax = k.axes("c", { x: 40, y: 30, w: 600, h: 200, xd: [1, 10000], xlog: true, yd: [0, 4], xt: [1, 100, 10000], yt: [0, 4] });
      k.curve("a", ax, [1, 10, 100, 1000, 10000].map((x, i) => [x, i])); return 270; }""")
    with figure.browser() as b, figure.opened(b, page(load(tmp_path)), width=798) as (tab, faults):
        svg = tab.locator("svg.draw")
        if key == "pointer":
            frame = box_of(tab, "svg.draw")
            tab.mouse.move(frame["x"] + 490, frame["y"] + 120)
        else:
            svg.press("ArrowLeft")
            for _ in range(10):
                svg.press("ArrowLeft")
        read = """() => [+document.querySelector("line.reading").getAttribute("x1"), ...[...document.querySelectorAll("text.reading")].map((n) => n.textContent).filter(Boolean)]"""
        before = tab.evaluate(read)
        assert before[0] == pytest.approx(490, abs=0.05)
        tab.evaluate("""() => { window.was = document.querySelector("line.reading"); document.querySelectorAll('[role="tab"]')[1].click(); }""")
        tab.wait_for_function("document.querySelector('line.reading') !== window.was")
        after = tab.evaluate(read)
        assert after[0] == pytest.approx(before[0], abs=0.05) and after[1:] == before[1:] and faults == []


def test_curves_drawn_by_hand_on_axes_are_read_too(drawn):
    """The owner: sometimes there is no line at all. Curves stroked with k.path had none."""
    tab = drawn("""const ax = k.axes("c", { x: 40, y: 30, w: 600, h: 200, xd: [0, 1], yd: [0, 1], xt: [0, 1], yt: [0, 1] });
      for (const [id, f] of [["a", (t) => t * t], ["b", (t) => 1 - t * t]]) k.path("own:" + id, "M" + Array.from({ length: 61 }, (_, i) => ax.px(i / 60) + " " + ax.py(f(i / 60))).join("L"), { stroke: "s5" });
      return 270;""")
    assert [d for dot in tab.evaluate(MOVED, [340, 120])["dots"] for d in dot] == pytest.approx([340, 180, 340, 80], abs=0.6)


def test_a_reading_drawn_by_hand_is_followed_in_the_pointers_own_event():
    """The owner: the rate that six-ways reads out by hand changes in the same frame as the grey line under the pointer."""
    with figure.browser() as b, figure.opened(b, page(load(SKILL / "examples/six-ways")), width=798) as (tab, faults):
        left, right = tab.evaluate("""() => { const n = document.querySelector('[data-key="rate:axis"]').getBBox(); return [n.x, n.x + n.width]; }""")
        # The warm-up ends at a tenth of the way, and the cosine after it is at half its height at 0.55.
        for share, said in [(0.55, "LR 50%"), (0.1, "LR 100%")]:
            x = left + share * (right - left)
            seen = tab.evaluate("""([x, y]) => {
              const svg = document.querySelector("svg.draw"), r = svg.getBoundingClientRect(), at = (k) => svg.querySelector(`[data-key="${k}"]`);
              svg.dispatchEvent(new PointerEvent("pointermove", { clientX: r.left + x, clientY: r.top + y, bubbles: true }));
              return [+at("rate:now")?.getAttribute("d").match(/M([\\d.]+)/)[1], at("rate:now:value")?.textContent];
            }""", [x, 80])
            assert seen == [pytest.approx(x, abs=0.05), said], share
        assert faults == []


def test_two_charts_of_one_x_axis_are_read_together(drawn):
    tab = drawn("""for (const [id, x] of [["a", 40], ["b", 440]]) { const ax = k.axes(id, { x, y: 30, w: 300, h: 160, xd: [0, 10], yd: [0, 1], xt: [0, 10], yt: [0, 1], xl: "step" }); k.curve(id + ":c", ax, [[0, 0], [10, 1]]); } return 240;""")
    assert sorted(tab.evaluate(MOVED, [190, 100])["line"]) == pytest.approx([190, 590], abs=0.05)


def test_arrow_keys_step_a_fortieth_and_escape_leaving_and_looking_away_clear(drawn):
    """The approved design: the reading answers the keyboard, and goes as soon as the reader does."""
    tab = drawn(CROSSING)
    svg, line = tab.locator("svg.draw"), tab.locator("line.reading")
    at = lambda: None if line.get_attribute("visibility") == "hidden" else float(line.get_attribute("x1"))
    svg.press("ArrowRight")
    assert at() == 40
    svg.press("ArrowRight")
    assert at() == pytest.approx(40 + 610 / 40, abs=0.05)
    svg.press("Escape")
    assert at() is None
    svg.press("ArrowLeft")
    assert at() == 650
    svg.evaluate("n => n.blur()")
    assert at() is None
    frame = box_of(tab, "svg.draw")
    tab.mouse.move(frame["x"] + 300, frame["y"] + 100)
    assert at() == 300
    tab.mouse.move(frame["x"] + 300, frame["y"] + frame["height"] + 40)
    assert at() is None


def test_a_click_glides_within_a_fifth_of_a_second_and_a_drag_does_not_glide(tmp_path):
    """The owner: after a click things answer at once; what a hand drags is where the hand is."""
    meta = {"says": "s", "caption": "c", "tabs": [{"id": "a", "label": "one"}, {"id": "b", "label": "two"}], "slider": {"label": "n", "values": [1, 4], "start": 1}}
    (tmp_path / "figure.json").write_text(json.dumps(meta))
    (tmp_path / "figure.js").write_text("""function draw(k) { k.rect("bar", 10, 20, k.ease("w", (k.tab === "a" ? 50 : 250) * k.value), 20); return 280; }""")
    with figure.browser() as b, figure.opened(b, page(load(tmp_path)), width=1200, moving=True) as (tab, faults):
        wide = lambda: float(tab.locator('svg.draw [data-key="bar"]').get_attribute("width"))
        tab.clock.run_for(100)
        tab.get_by_role("tab", name="two").click()
        tab.clock.run_for(32)
        assert 50 < wide() < 250
        tab.clock.run_for(168)
        assert wide() == 250
        rail = tab.locator(".rail input").bounding_box()
        tab.mouse.move(rail["x"] + 2, rail["y"] + rail["height"] / 2)
        tab.mouse.down()
        tab.mouse.move(rail["x"] + rail["width"] - 1, rail["y"] + rail["height"] / 2, steps=4)
        tab.mouse.up()
        tab.clock.run_for(16)
        assert wide() == 1000 and faults == []


@seed(2026)
@settings(max_examples=40, deadline=None, database=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(width=st.sampled_from([343, 480, 592, 640, 798]), curves=st.lists(st.lists(st.integers(0, 100), min_size=2, max_size=9), min_size=2, max_size=5), share=st.floats(0, 1))
def test_anywhere_on_a_chart_the_line_and_dots_are_on_the_pointer_and_no_word_lies_on_another(drawn, width, curves, share):
    """The owner: each crossing shows its value. At any width and place the line is the pointer's, the dots are on the curves and words stay apart."""
    names = [f"model {i}" for i in range(len(curves))]
    tab = drawn(f"""const ax = k.axes("c", {{ x: 40, y: 30, w: k.W - 160, h: 200, xd: [0, 1], yd: [0, 100], xt: [0, 0.5, 1], yt: [0, 100] }});
      {json.dumps(curves)}.forEach((ys, i) => k.curve("c:" + i, ax, ys.map((v, j) => [j / (ys.length - 1), v]), {{ name: "model " + i }}));
      k.ends("n", ax.x + ax.w + 7, {json.dumps(names)}.map((text, i) => ({{ id: String(i), text, y: ax.y + 20 + 24 * i }}))); return 270;""", width)
    wide = tab.evaluate("document.querySelector('svg.draw').viewBox.baseVal.width") - 160
    x = 40 + share * wide
    seen = tab.evaluate(MOVED, [x, 120])
    x = snapped(x, sorted({40 + wide * j / (len(ys) - 1) for ys in curves for j in range(len(ys))}))
    share = (x - 40) / wide
    assert seen["line"] == pytest.approx([x], abs=0.05)

    def height(ys):
        i = min(int(share * (len(ys) - 1)), len(ys) - 2)
        t = share * (len(ys) - 1) - i
        return 230 - 2 * (ys[i] + (ys[i + 1] - ys[i]) * t)

    assert sorted(y for _, y in seen["dots"]) == pytest.approx(sorted(height(ys) for ys in curves), abs=0.6)
    boxes = tab.evaluate("""() => [...document.querySelectorAll("svg.draw text")].filter((n) => n.textContent && n.getAttribute("visibility") !== "hidden").map((n) => { const b = n.getBBox(); return [n.textContent, b.x, b.y, b.x + b.width, b.y + b.height]; })""")
    pressed = [(a[0], b[0]) for i, a in enumerate(boxes) for b in boxes[i + 1 :] if a[1] < b[3] and b[1] < a[3] and a[2] + 2 < b[4] and b[2] + 2 < a[4]]
    assert not pressed, pressed


# Points at x 40, 340, 352 and 640 on the screen: two of them nearer than twice the reach of a point.
NEAR = """const ax = k.axes("c", { x: 40, y: 30, w: 600, h: 200, xd: [0, 600], yd: [0, 1], xt: [0, 600], yt: [0, 1] });
  k.curve("c:a", ax, [[0, 0.1], [300, 0.5], [312, 0.6], [600, 0.9]], { name: "a", dots: true }); return 270;"""


@pytest.mark.parametrize("x, line, radius, about", [(335, 340, 3.5, False), (332.5, 335, 2.8, True), (325, 325, 2.8, True), (343, 340, 3.5, False), (346, 346, 2.8, True), (350, 352, 3.5, False), (359.5, 357, 2.8, True)],
    ids=["held", "letting go", "free", "held beside a near neighbour", "between two near points", "held on the neighbour", "letting go of the neighbour"])
def test_near_a_measured_point_the_line_settles_on_it_and_its_dot_grows(drawn, x, line, radius, about):
    """The owner's setting: hold within 5 pixels, free from 10; a dot is large, and a value bare of ≈, only on a point."""
    tab = drawn(NEAR)
    seen = tab.evaluate(MOVED, [x, 120])
    assert seen["line"] == pytest.approx([line], abs=0.05)
    assert float(tab.locator("circle.reading.cursor").get_attribute("r")) == radius
    assert any("≈" in v for v in seen["values"]) == about


def test_the_hold_of_a_point_is_measured_on_the_screen(drawn):
    """The owner's setting is in screen pixels, on a figure shown at twice its size too."""
    tab = drawn(NEAR)
    tab.evaluate("""() => { const s = document.querySelector("svg.draw"); s.style.transformOrigin = "0 0"; s.style.transform = "scale(2)"; }""")
    # 4 units short of the point is 8 pixels: letting go, 6 pixels and so 3 units short of it.
    assert tab.evaluate(MOVED, [672, 240])["line"] == pytest.approx([337], abs=0.05)


@seed(2026)
@settings(max_examples=30, deadline=None, database=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(points=st.lists(st.integers(0, 600), min_size=2, max_size=8, unique=True))
def test_the_line_runs_on_without_a_jump_so_every_x_between_two_points_is_read(drawn, points):
    """The owner: the hold must not be so strong that an x near a point cannot be read."""
    points = sorted(points)
    tab = drawn(f"""const ax = k.axes("c", {{ x: 40, y: 30, w: 600, h: 200, xd: [0, 600], yd: [0, 1], xt: [0, 600], yt: [0, 1] }});
      k.curve("a", ax, {json.dumps([[p, 0.5] for p in points])}, {{ dots: true }}); return 270;""")
    pointers = [40 + i / 4 for i in range(2401)]
    lines = tab.evaluate("""(xs) => { const svg = document.querySelector("svg.draw"), r = svg.getBoundingClientRect();
      return xs.map((x) => { svg.dispatchEvent(new PointerEvent("pointermove", { clientX: r.left + x, clientY: r.top + 120, bubbles: true })); return +svg.querySelector("line.reading").getAttribute("x1"); }); }""", pointers)
    # A quarter unit of the hand moves the line forward by half a unit at most.
    assert all(-0.05 <= b - a <= 0.55 for a, b in zip(lines, lines[1:]))
    for p in points:
        assert lines[4 * p] == pytest.approx(40 + p, abs=0.05)


def test_the_arrow_keys_stop_on_a_measured_point_and_step_off_it(drawn):
    """The owner: the keys must not be caught by a point. On a chart 200 wide a key's step is no longer than a point's hold."""
    tab = drawn(NEAR.replace("w: 600", "w: 200"))
    svg, line = tab.locator("svg.draw"), tab.locator("line.reading")
    seen = []
    for _ in range(36):
        svg.press("ArrowRight")
        seen.append(float(line.get_attribute("x1")))
    assert all(b > a for a, b in zip(seen, seen[1:]))
    assert {140, 144} <= set(seen)


def checked(tmp_path, js, meta=None):
    (tmp_path / "figure.json").write_text(json.dumps({"says": "s", "caption": "c"} | (meta or {})))
    (tmp_path / "figure.js").write_text("function draw(k) {" + js + "}")
    return figure.check(load(tmp_path), "3.25in")


def test_check_names_curves_that_no_grey_line_reads(tmp_path):
    """The approved design: make fails where curves share a chart and no grey line reads them."""
    found = checked(tmp_path, """for (const [id, f] of [["a", (t) => t * t], ["b", (t) => 1 - t * t]]) k.path("own:" + id, "M" + Array.from({ length: 61 }, (_, i) => (60 + 500 * i / 60) + " " + (230 - 200 * f(i / 60))).join("L"), { stroke: "s5" }); return 280;""")
    assert any("share a chart that nothing reads" in p for p in found), found


def test_check_refuses_pointing_that_only_changes_how_dark_things_are(tmp_path):
    """The owner: a hover that only lights or dims is no use."""
    found = checked(tmp_path, """const on = k.pointer?.hit; for (const i of [0, 1, 2]) k.rect("box:" + i, 60 + 200 * i, 40, 120, 80, { fill: "s4", opacity: on && on !== "box:" + i ? 0.3 : 1, hit: "box:" + i }); return 280;""")
    assert any("only changes how dark things are" in p for p in found), found


def test_check_passes_a_figure_that_stays_still_under_the_pointer(tmp_path):
    """The owner: no interaction is not a fault."""
    found = checked(tmp_path, """for (const i of [0, 1, 2]) k.rect("box:" + i, 60 + 200 * i, 40, 120, 80, { fill: "s4", hit: "box:" + i }); return 280;""")
    assert not [p for p in found if "pointing" in p or "grey line" in p], found


# What of the grey line and its dots lies on a word's patch: the parts of the line its dashes leave drawn, and the dots shown.
CROSSED = """(word) => {
  const svg = document.querySelector("svg.draw"), frame = svg.getBoundingClientRect();
  const text = [...svg.querySelectorAll("text")].find((n) => n.textContent === word), patch = svg.querySelector(`[data-key="${text.dataset.key}:halo"]`).getBoundingClientRect();
  const [left, top, right, bottom] = [patch.left - frame.left, patch.top - frame.top, patch.right - frame.left, patch.bottom - frame.top];
  const line = svg.querySelector("line.reading"), x = +line.getAttribute("x1"), y1 = +line.getAttribute("y1"), y2 = +line.getAttribute("y2");
  const lengths = (line.style.strokeDasharray || String(y2 - y1)).split(/[ ,]+/).map(parseFloat);
  let y = y1, drawn = 0;
  for (let i = 0; y < y2 - 0.01; i++) { const long = lengths[i % lengths.length]; if (i % 2 === 0) drawn += Math.max(0, Math.min(y + long, y2, bottom) - Math.max(y, top)); y += long; }
  const dots = [...svg.querySelectorAll("circle.reading.cursor")].filter((n) => n.getAttribute("visibility") !== "hidden" && +n.getAttribute("cx") + 3.5 > left && +n.getAttribute("cx") - 3.5 < right && +n.getAttribute("cy") + 3.5 > top && +n.getAttribute("cy") - 3.5 < bottom);
  return { line: x > left && x < right ? drawn : 0, dots: dots.length, inked: y2 - y1 };
}"""


@pytest.mark.parametrize("around", ["{}", "k.group(0, 0, () => {{ {} }});"], ids=["in the chart", "in a group of its own"])
def test_a_word_with_a_halo_is_never_crossed_by_the_grey_line_or_its_dots(drawn, around):
    """The owner: where values are read, nothing lies on anything else."""
    label = around.format('k.text("word", 300, 134, "a threshold", { class: "say", halo: true });')
    tab = drawn(f"""const ax = k.axes("c", {{ x: 40, y: 30, w: 600, h: 200, xd: [0, 1], yd: [0, 1], xt: [0, 1], yt: [0, 1] }});
      k.curve("a", ax, [[0, 0.5], [1, 0.5]]); {label} return 270;""")
    seen = tab.evaluate(MOVED, [330, 80])
    assert seen["line"] == [330]
    assert tab.evaluate(CROSSED, "a threshold") == {"line": 0, "dots": 0, "inked": 200}
    tab.evaluate(MOVED, [500, 80])
    assert tab.evaluate("""() => [document.querySelector("line.reading").style.strokeDasharray, document.querySelector("circle.reading.cursor").getAttribute("visibility")]""") == ["", "visible"]


def test_a_static_value_by_the_x_axis_stays_away_while_its_curve_is_read(drawn):
    """A value written at rest gives its place to the reading and comes back when the reading goes."""
    tab = drawn("""const ax = k.axes("c", { x: 40, y: 30, w: 560, h: 200, xd: [0, 10], yd: [0, 1], xt: [0, 10], yt: [0, 1] });
      k.curve("c:low", ax, [[0, 0.1], [10, 0.05]], { name: "low" }); k.ends("n", ax.x + 400, [{ id: "low", y: ax.y + ax.h + 4, text: "low", value: "0.05" }]); return 280;""")
    hidden = """() => document.querySelector('[data-key="n:low:value"]').getAttribute("visibility") === "hidden\""""
    assert not tab.evaluate(hidden)
    tab.evaluate(MOVED, [320, 120])
    assert tab.evaluate(hidden)
    tab.locator("svg.draw").dispatch_event("pointerleave")
    assert not tab.evaluate(hidden)


def test_a_formula_in_a_reading_is_drawn_as_a_formula(drawn):
    """A formula is drawn as symbols under the axis and beside a name, as it is on the axis."""
    tab = drawn("""const ax = k.axes("c", { x: 40, y: 30, w: 600, h: 200, xd: [18, 23], yd: [0, 1], xt: [18, 23], yt: [0, 1], fx: (v) => `$10^{${v}}$`, say: (v) => `$x_{${v.toFixed(1)}}$` });
      k.curve("a", ax, [[18, 0], [23, 1]]); return 270;""")
    seen = tab.evaluate(MOVED, [340, 120])
    assert seen["values"] == ["≈x0.5", "1020.5"]
    raised = tab.evaluate("""() => [...document.querySelectorAll("text.reading tspan.script")].map((n) => [n.textContent, n.getAttribute("dy")])""")
    assert ["20.5", "-5"] in raised and ["0.5", "3"] in raised


def test_check_passes_formulas_in_the_readings_it_points_at(tmp_path):
    """The parts guide: a formula from fx, fy or say is set as math in the reading too, so check holds nothing against it."""
    found = checked(tmp_path, """const ax = k.axes("c", { x: 40, y: 30, w: k.W - 140, h: 200, xd: [18, 23], yd: [0, 1], xt: [18, 23], yt: [0, 1], fx: (v) => `$10^{${v}}$`, say: (v) => `$x_{${v.toFixed(1)}}$` });
      k.curve("c:a", ax, [[18, 0], [23, 1]], { name: "a" }); k.ends("c:n", ax.x + ax.w + 7, [{ id: "a", y: ax.y + 20, text: "a" }]); return 270;""", {"marks": {"c": "the chart"}})
    assert not [p for p in found if "tspan" in p], found


UNREAD = """const ax = k.axes("c", { x: 40, y: 30, w: 600, h: 200, xd: [0, 1], yd: [0, 1], xt: [0, 1], yt: [0, 1], read: false });
      k.curve("a", ax, [[0, 0.2], [1, 0.8]]); """


def test_a_chart_of_one_curve_can_be_left_unread(drawn):
    """An unread chart shows nothing under the pointer and takes no keyboard focus."""
    tab = drawn(UNREAD + "return 270;")
    assert tab.evaluate(MOVED, [340, 120]) == {"line": [], "dots": [], "values": []}
    assert tab.locator("svg.draw").get_attribute("tabindex") is None


def test_check_refuses_to_leave_curves_that_share_a_chart_unread(tmp_path):
    """Curves with a value at every x are compared by the grey line, so they keep it."""
    found = checked(tmp_path, UNREAD + """k.curve("b", ax, [[0, 0.8], [1, 0.2]]); return 270;""")
    assert any("read: false is for a chart of one curve" in p for p in found), found


def test_check_lets_a_chart_of_categories_or_of_points_stay_still(tmp_path):
    """The owner: not every chart of several needs the reading."""
    found = checked(tmp_path, """const ax = k.axes("c", { x: 40, y: 30, w: 600, h: 200, xd: [0, 1], yd: [0, 1], xt: [0, 1], yt: [0, 1], stops: [0, 1], read: false });
      k.curve("a", ax, [[0, 0.2], [1, 0.8]]); k.curve("b", ax, [[0, 0.8], [1, 0.2]]); return 270;""")
    assert not [p for p in found if "read: false" in p], found


def test_check_refuses_a_curve_that_is_read_but_not_drawn(tmp_path):
    """The owner asked where a dot that is on no point came from: an average, stroked unseen for the line to read."""
    found = checked(tmp_path, """const ax = k.axes("c", { x: 40, y: 30, w: 600, h: 200, xd: [0, 10], yd: [0, 1], xt: [0, 10], yt: [0, 1] });
      k.curve("mean", ax, [[0, 0.6], [10, 0.2]], { opacity: 0 }); return 270;""")
    assert any("it is not drawn" in p for p in found), found


# The reading dots as the reader sees them, lowest first: where each is, how large, and its curve's colour.
RINGS = """([x, y]) => {
  const svg = document.querySelector("svg.draw"), r = svg.getBoundingClientRect();
  svg.dispatchEvent(new PointerEvent("pointermove", { clientX: r.left + x, clientY: r.top + y, bubbles: true }));
  return [...svg.querySelectorAll("circle:not(.halo)")].filter((n) => n.getAttribute("visibility") !== "hidden" && (n.matches(".cursor") || +n.getAttribute("cx") === x))
    .map((n) => [n.matches(".cursor") ? "read" : "drawn", n.style.fill.match(/--(\\w+)/)[1], +(+n.getAttribute("r")).toFixed(2)]);
}"""
AXES = """const ax = k.axes("c", { x: 40, y: 30, w: 600, h: 200, xd: [0, 600], yd: [0, 1], xt: [0, 600], yt: [0, 1] });"""


@pytest.mark.parametrize("points, x, radius", [
    ("""k.curve("a", ax, pts, { dots: true }); k.circle("big", 340, 130, 4);""", 340, 4.7),
    ("""k.scatter("run", ax, [{ id: "a", points: pts }]); k.circle("big", 340, 130, 4);""", 340, 4.7),
    ("""k.path("own", "M40 170L340 130L640 90"); k.circle("big", 340, 130, 4);""", 340, 4.7),
    ("""k.curve("a", ax, pts, { dots: true }); k.circle("halo", 340, 130, 6, { fill: "paper", note: false }); k.circle("area", 340, 130, 30, { opacity: 0.2 });""", 340, 3.5),
    ("""k.curve("a", ax, pts, { dots: true }); k.circle("big", 340, 130, 4);""", 200, 2.8),
], ids=["a curve's point", "a point of a cloud", "a curve drawn by hand", "no larger point", "between points"])
def test_a_reading_dot_is_larger_than_the_point_it_stands_on(drawn, points, x, radius):
    """The owner: the dot pointed at grows a little, also where figure.js drew a larger point than a curve's own."""
    tab = drawn(f"{AXES} const pts = [[0, 0.3], [300, 0.5], [600, 0.7]]; {points} return 270;")
    seen = tab.evaluate(RINGS, [x, 125])
    assert [r for kind, _, r in seen if kind == "read"] == [radius], seen


@pytest.mark.parametrize("stops", ["", "stops: [0, 300, 600], "], ids=["with the grey line", "at stops"])
def test_the_dot_of_a_measured_point_lies_over_that_of_a_curve_drawn_by_hand(drawn, stops):
    """The owner: where a curve drawn by hand runs through a real point, the point stays on top."""
    tab = drawn(AXES.replace("yt: [0, 1] }", f"yt: [0, 1], {stops}}}") + """ k.curve("a", ax, [[0, 0.3], [300, 0.5], [600, 0.7]], { dots: true, stroke: "c1" });
      k.path("own", "M40 90L340 130L640 170", { stroke: "s4" }); return 270;""")
    assert [(kind, tone) for kind, tone, _ in tab.evaluate(RINGS, [340, 120])] == [("read", "s4"), ("drawn", "c1"), ("read", "c1")]


def test_a_point_nothing_reads_lies_over_the_dot_of_a_curve_drawn_by_hand(drawn):
    """The owner: a real point that figure.js drew itself is not covered by the reading of another curve."""
    tab = drawn(AXES + """ k.path("own", "M40 90L340 130L640 170", { stroke: "s4" }); k.circle("run", 340, 130, 4, { fill: "c1" }); return 270;""")
    assert tab.evaluate(RINGS, [340, 120]) == [["read", "s4", 2.8], ["drawn", "c1", 4]]


# A curve of 61 points without dots, with its lowest, at x 340 on the screen, marked by figure.js.
LOWEST = AXES + """ const pts = Array.from({ length: 61 }, (_, i) => [10 * i, 0.2 + ((i - 30) / 40) ** 2]);
  k.curve("a", ax, pts, { name: "a" }); k.ends("n", 660, [{ id: "a", y: 60, text: "a" }]);"""


@pytest.mark.parametrize("shape", [
    """k.circle("low", 340, 190, 4.5, { measured: [300, 0.2] });""",
    """k.mark("low", "diamond", 340, 190, 4, { measured: [300, 0.2] });""",
], ids=["a circle", "another shape"])
def test_a_point_figure_js_says_is_measured_holds_the_line_like_a_dot(drawn, shape):
    """The owner: a point figure.js drew on a curve is settled on and grows as a curve's own dot does, with no ≈."""
    tab = drawn(f"{LOWEST} {shape} return 270;")
    assert [v for v in tab.evaluate(MOVED, [100, 120])["values"]][0] != "0.2"
    for x, line, grown in [(344, 340, True), (347.5, 345, False), (351, 351, False), (336, 340, True)]:
        seen = tab.evaluate(MOVED, [x, 120])
        ring = tab.locator("circle.reading.cursor")
        assert seen["line"] == pytest.approx([line], abs=0.05), x
        assert (float(ring.get_attribute("r")) > 3.5) == grown, x
        assert not any("≈" in v for v in seen["values"]), x
    assert tab.evaluate(MOVED, [340, 120])["values"] == ["0.2", "300"]


def test_a_marked_point_leaves_the_curve_as_it_was_elsewhere(drawn):
    """The owner: one marked point does not make the rest of a curve a guess, or its value the curve's at rest."""
    tab = drawn(f"""{LOWEST} k.circle("low", 340, 190, 4.5, {{ measured: [300, 0.2] }}); return 270;""")
    assert tab.evaluate("[...document.querySelectorAll('text.reading')].map((n) => n.textContent).join('')") == ""


@pytest.mark.parametrize("decoration", ["{}", '{ data: { kind: "point", series: "a", x: 300, value: 0.2 } }'], ids=["bare", "with data"])
def test_a_mark_not_said_to_be_measured_does_not_hold_the_line(drawn, decoration):
    """The owner: a dot that is only there to be seen must not be taken for a measured point."""
    tab = drawn(f"""{LOWEST} k.circle("low", 340, 190, 4.5, {decoration}); return 270;""")
    assert tab.evaluate(MOVED, [344, 120])["line"] == pytest.approx([344], abs=0.05)


def test_a_measured_point_of_a_curve_drawn_by_hand_holds_the_line(drawn):
    """The owner: registering works on a curve stroked with k.path too."""
    tab = drawn(AXES + """ k.path("own", "M40 90L340 130L640 170", { stroke: "c1" }); k.circle("run", 340, 130, 4, { fill: "c1", measured: [300, 0.5] }); return 270;""")
    assert tab.evaluate(MOVED, [344, 120]) == {"line": [340], "dots": [[340, 130]], "values": ["0.5", "300"]}


@pytest.mark.parametrize("js, said", [
    ("""k.curve("a", ax, [[0, 0.5], [600, 0.5]]); k.circle("p", 340, 70, 4, { measured: [300, 0.8] });""", "on a curve"),
    ("""k.curve("a", ax, [[0, 0.5], [600, 0.5]]); k.circle("p", 340, 130, 4, { measured: [200, 0.5] });""", "where the mark is drawn"),
    ("""k.scatter("run", ax, [{ id: "a", points: [[100, 0.5]] }]); k.circle("p", 340, 130, 4, { measured: [300, 0.5] });""", "k.scatter"),
], ids=["off every curve", "other values than where it stands", "in a chart of points"])
def test_check_names_a_measured_point_the_chart_cannot_read(tmp_path, js, said):
    """The owner: a registration that does nothing is said, not left silent."""
    found = checked(tmp_path, AXES + js + " return 280;")
    assert any("p: measured" in p and said in p for p in found), found
