"""Intent: check holds every mark to the style's rules.

Rule 1: a figure with any drawn line, shape or text that has no explanation never passes.
Rule 2: a figure with any line width, text size or colour outside the style's lists never passes, however deeply
the mark is nested or scaled.

Each case adds one offending mark to the real rendered page of a shipped example and runs the real collector and rules."""

import json

import pytest
from conftest import SKILL, source
from hypothesis import HealthCheck, assume, given, seed, settings
from hypothesis import strategies as st

import figure
import rules
from build import load, page

ADD = """([m]) => {
  const svg = document.querySelector('.fgs svg'), make = (t) => document.createElementNS('http://www.w3.org/2000/svg', t);
  let parent = svg;
  for (const scale of m.nest) { const g = make('g'); g.setAttribute('transform', `scale(${scale})`); g.setAttribute('data-added', ''); parent.appendChild(g); parent = g; }
  const n = make(m.tag);
  n.setAttribute('data-added', '');
  const at = { path: { d: 'M2 2L40 2' }, rect: { x: 2, y: 2, width: 20, height: 20 }, circle: { cx: 10, cy: 10, r: 6 }, text: { x: 2, y: 12 } }[m.tag];
  for (const [a, v] of Object.entries(at)) n.setAttribute(a, v);
  if (m.key !== null) n.setAttribute('data-key', m.key);
  n.setAttribute('style', m.style);
  if (m.tag === 'text') n.textContent = 'x';
  parent.appendChild(n);
}"""
STYLE = json.loads((SKILL / "style.json").read_text())


@pytest.fixture(scope="module")
def rendered():
    meta = load(source("temperature"))
    with figure.browser() as b:
        with figure.opened(b, page(meta), width=798) as web, figure.opened(b, page(meta, paper_width=312), width=320) as paper:
            yield meta, {False: web[0], True: paper[0]}


def allowed(paper):
    scaled = [s * STYLE["line_multiplier"] for s in rules.STROKES]
    widths = [max(s, rules.PAPER_MIN_STROKE) if paper else s for s in scaled]
    return widths, rules.PAPER_SIZES if paper else rules.WEB_SIZES


nests = st.lists(st.sampled_from([1, 1, 0.5, 2]), max_size=3)
keys = st.sampled_from([None, "mystery", "mystery:1", "plots:2", "Curve:9"])
colour = st.tuples(*[st.integers(0, 255)] * 3).map(lambda c: "rgb(%d, %d, %d)" % c)


def problems_after(rendered, mark, paper):
    meta, tabs = rendered
    tab = tabs[paper]
    tab.evaluate(ADD, [mark])
    try:
        seen = tab.evaluate(figure.COLLECT)
    finally:
        tab.evaluate("() => document.querySelectorAll('[data-added]').forEach(n => n.remove())")
    return rules.drawn(seen["records"], meta, paper=paper, style=STYLE, palette=seen["palette"]), seen["palette"]


common = settings(max_examples=150, deadline=None, database=None, suppress_health_check=[HealthCheck.function_scoped_fixture])


@seed(20261228)
@common
@given(tag=st.sampled_from(["path", "rect", "circle", "text"]), key=keys, nest=nests, paper=st.booleans())
def test_an_unexplained_mark_never_passes(rendered, tag, key, nest, paper):
    mark = {"tag": tag, "key": key, "nest": nest, "style": "fill: var(--ink); stroke: none"}
    found, _ = problems_after(rendered, mark, paper)
    assert any("has no data-key" in p or "is not explained" in p for p in found), found


@seed(20261228)
@common
@given(kind=st.sampled_from(["width", "size", "colour", "stretch"]), tag=st.sampled_from(["path", "rect", "circle", "text"]),
       number=st.floats(0.1, 40), shade=colour, nest=nests, paper=st.booleans())
def test_a_mark_outside_the_style_never_passes(rendered, kind, tag, number, shade, nest, paper):
    scale = 1
    for n in nest:
        scale *= n
    widths, sizes = allowed(paper)
    style = "fill: var(--ink); stroke: none; font-size: %fpx" % (sizes[0] / scale)
    expect = None
    if kind == "width":
        assume(all(abs(number - w) > 0.05 for w in widths))
        style += "; stroke: var(--ink); stroke-width: %fpx" % (number / scale)
        expect = "line width"
    elif kind == "size":
        assume(tag == "text" and all(abs(number - s) > 0.05 for s in sizes))
        style = "fill: var(--ink); stroke: none; font-size: %fpx" % (number / scale)
        expect = "text size"
    elif kind == "colour":
        style += f"; fill: {shade}"
        expect = "fill colour"
    else:
        style += f"; stroke: var(--ink); stroke-width: {widths[0]}px; transform: scaleY(3)"
        expect = "is stretched"
    mark = {"tag": tag, "key": "curve:added", "nest": nest, "style": style}
    found, palette = problems_after(rendered, mark, paper)
    if kind == "colour":
        assume(shade not in palette.values())
    assert any("curve:added" in p and expect in p for p in found), (found, mark)


# Sizes on both sides of three to one, often within a unit or two of it, where a comparison written wrong shows.
TALL = st.integers(20, 500)
SIZES = st.one_of(st.tuples(st.integers(40, 1500), TALL), st.tuples(TALL, st.integers(-2, 2)).map(lambda t: (3 * t[0] + t[1], t[0])))


@seed(3)
@settings(max_examples=500, deadline=None, database=None)
@given(drawing=SIZES, charts=st.lists(SIZES, max_size=4), paper=st.booleans())
def test_nothing_wider_than_three_times_its_height_passes(drawing, charts, paper):
    """The owner: three times as wide as tall is the most, for every drawing and every chart, in print as on the web."""
    shape = {"drawing": list(drawing), "whole": [drawing[0], 10 * drawing[0]], "blank": [0, 0, 0, 0], "frames": []}
    told = rules.shaped(shape, [{"name": f"plot{i}", "w": w, "h": h} for i, (w, h) in enumerate(charts)], paper=paper)
    named = {p.split(" ")[0].rstrip(":") for p in told if "at most 3 to 1" in p}
    assert named == ({"the"} if drawing[0] > 3 * drawing[1] else set()) | {f"plot{i}" for i, (w, h) in enumerate(charts) if w > 3 * h}
