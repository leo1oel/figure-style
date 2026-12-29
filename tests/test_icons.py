"""Intent: the owner on the pictures inside a figure: they should come from a set an agent can use without a server,
and like things should look alike, in thickness and in colour."""

import json

import pytest

import figure
from build import FigureError, load, page, spec_of

DRAW = """function draw(k) {
  k.line("rule", 0, 60, 100, 60, { line: "measure" });
  k.icon("small", "model", 30, 30, { size: 18 });
  k.icon("large", "model", 90, 30, { size: 48 });
  return 80;
}"""


def folder(at, icons):
    (at / "figure.json").write_text(json.dumps({"says": "s", "caption": "c", "icons": icons}))
    (at / "figure.js").write_text(DRAW)
    return load(at)


def test_a_wrong_icon_name_says_which_ones_are_near(tmp_path):
    with pytest.raises(FigureError, match=r'icons\.model: there is no icon "Shield"; near it: .*Shield01'):
        spec_of(folder(tmp_path, {"model": "Shield"}))


def test_an_icon_works_offline_and_only_the_figures_own_travel_with_it(tmp_path):
    """The whole set is a megabyte; a page in a post must not carry it."""
    spec = spec_of(folder(tmp_path, {"model": "AiChip"}))
    assert list(spec["icons"]) == ["model"]
    assert len(json.dumps(spec["icons"])) < 4000


def test_an_icon_has_the_lines_of_the_figure_at_any_size_and_stands_where_it_is_put(tmp_path):
    with figure.browser() as b, figure.opened(b, page(folder(tmp_path, {"model": "AiChip"})), width=798) as (tab, faults):
        got = tab.evaluate("""() => { const width = (n) => parseFloat(getComputedStyle(n).strokeWidth) * n.getCTM().a, of = (key) => document.querySelector(`svg.draw [data-key="${key}"]`);
          const box = (g) => { const b = g.getBoundingClientRect(), s = document.querySelector("svg.draw").getBoundingClientRect(); return [b.x - s.x + b.width / 2, b.y - s.y + b.height / 2, Math.max(b.width, b.height)]; };
          return { rule: width(of("rule")), lines: ["small", "large"].map((k) => [...of(k).children].filter((n) => getComputedStyle(n).stroke !== "none").map(width)), boxes: ["small", "large"].map((k) => box(of(k))) }; }""")
        assert faults == []
    assert all(lines for lines in got["lines"])
    assert all(abs(w - got["rule"]) < 0.02 for lines in got["lines"] for w in lines), got
    for (x, y, side), (want_x, size) in zip(got["boxes"], [(30, 18), (90, 48)], strict=True):
        # This one's pins reach the edge of its square, less a little.
        assert abs(x - want_x) < 0.5 and abs(y - 30) < 0.5 and 0.8 * size < side <= size + 2, got
