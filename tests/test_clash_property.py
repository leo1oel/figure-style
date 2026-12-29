"""Intent: the owner on words that overlap something, which show a lack of care: make reports every word
that a line, a shape, another word or the figure's edge presses on, wherever the word stands, and says nothing of one that is clear.

Each case adds one word and one thing beside or on it to a real page and runs the real reader of overlaps. What it should
find follows from where the two were put, measured by the browser's own box of the word."""

import pytest
from hypothesis import HealthCheck, given, seed, settings
from hypothesis import strategies as st

import figure
from build import load, page

# Words of the shipped examples.
WORDS = ["probability", "20 cm", "a photo of a cat", "warm-up 10%", "98%", "Decompressing", "τ 0.01", "same length"]

PUT = """([c, clash]) => {
  const svg = document.querySelector('.fgs svg.draw');
  svg.replaceChildren();
  const add = (tag, attrs, key, style) => {
    const n = document.createElementNS('http://www.w3.org/2000/svg', tag);
    for (const [a, v] of Object.entries(attrs)) n.setAttribute(a, v);
    n.setAttribute('data-key', key); n.setAttribute('style', style); svg.appendChild(n); return n;
  };
  const words = (key, x, y, text) => { const n = add('text', { x, y }, key, 'font:12.5px var(--sans);fill:var(--ink)'); n.textContent = text; return n; };
  const probe = words('word', 0, 100, c.word), w = probe.getBBox().width;
  probe.remove();
  const x = { left: -c.by, right: svg.clientWidth - w + c.by }[c.side] ?? 100 + c.at * 400, y = 100 + c.at * 100;
  const line = (x1, y1, x2, y2) => add('line', { x1, y1, x2, y2 }, 'other', 'stroke:var(--ink);stroke-width:1');
  const box = (bx, by, bw, bh, fill = 'var(--s3)') => add('rect', { x: bx, y: by, width: bw, height: bh }, 'other', `fill:${fill}`);
  const solid = {
    'box across': () => box(x + w * c.share, y - 20, w, 30),
    'box beside': () => box(x + w + c.by, y - 20, 40, 30),
    'box around': () => box(x - c.by, y - 9 - c.by, w + 2 * c.by, 12 + 2 * c.by),
  };
  if (solid[c.put]) solid[c.put]();
  words('word', x, y, c.word);
  if (c.put === 'box over') box(x - c.by, y - 20, w + 2 * c.by, 30);
  if (c.put === 'line through') line(x - 10, y - 4, x + w + 10, y - 4);
  if (c.put === 'upright through') line(x + w * c.share, y - 30, x + w * c.share, y + 20);
  if (c.put === 'line below') line(x - 10, y + 1 + c.by, x + w + 10, y + 1 + c.by);
  if (c.put === 'line above') line(x - 10, y - 11 - c.by, x + w + 10, y - 11 - c.by);
  if (c.put === 'upright beside') line(x + w + c.by, y - 30, x + w + c.by, y + 20);
  if (c.put === 'word over') words('other', x + w * c.share, y + 3, c.word);
  if (c.put === 'word below') words('other', x, y + 14 + c.by, c.word);
  if (c.put === 'word beside') words('other', x + w + c.by, y, c.word);
  return eval(clash)();
}"""

PRESSED = {"box across": "across", "box over": "cover", "line through": "line", "upright through": "line", "word over": "text"}
CLEAR = ["box beside", "box around", "line below", "line above", "upright beside", "word below", "word beside"]


@pytest.fixture(scope="module")
def tab(tmp_path_factory):
    folder = tmp_path_factory.mktemp("bare")
    (folder / "figure.json").write_text('{"says": "s", "caption": "c"}')
    (folder / "figure.js").write_text("function draw(k) { return 300; }")
    with figure.browser() as b, figure.opened(b, page(load(folder)), width=798) as (tab, _):
        yield tab


cases = st.fixed_dictionaries({"word": st.sampled_from(WORDS), "put": st.sampled_from(sorted(PRESSED) + CLEAR + ["past left", "past right"]),
                               "at": st.floats(0, 1), "share": st.floats(0.2, 0.7), "by": st.floats(4, 20)})


@seed(20261229)
@settings(max_examples=400, deadline=None, database=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(case=cases)
def test_a_word_is_reported_exactly_when_something_presses_on_it(tab, case):
    side = case["put"].removeprefix("past ") if case["put"].startswith("past ") else None
    found = tab.evaluate(PUT, [case | {"side": side}, figure.CLASH])
    if side:
        assert [f[:3] for f in found] == [["edge", "word", side]], (case, found)
    elif case["put"] in PRESSED:
        assert PRESSED[case["put"]] in [f[0] for f in found if "word" in f[1:3]], (case, found)
    else:
        assert found == [], (case, found)
