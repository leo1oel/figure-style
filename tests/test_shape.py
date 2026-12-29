"""Intent: the owner: a box with words in a small part of it and the rest left blank looks bad. The
check can only hold a figure to that if the blank place it measures is the largest there is.

Bounded check: every way to fill a drawing of four by three cells, 4096 of them, laid out by the real browser. The answer
is found again here by trying all sixty rectangles of cells."""

from conftest import SKILL

import figure

COLS, ROWS, CELL = 4, 3, 6
SPOTS = [(c, r) for r in range(ROWS) for c in range(COLS)]
MEASURE = """([shape, spots, cell, w, h]) => {
  const measure = eval(shape);
  return Array.from({ length: 2 ** spots.length }, (_, filled) => {
    document.body.innerHTML = `<div class="fgs"><svg class="draw" width="${w}" height="${h}">` + spots.map(([c, r], i) => (filled >> i & 1 ? `<rect x="${c * cell + 1}" y="${r * cell + 1}" width="4" height="4"/>` : "")).join("") + "</svg></div>";
    return measure().blank.map((v) => v / cell);
  });
}"""


def cells(x0, y0, x1, y1) -> int:
    """A rectangle of cells as one bit for each of them."""
    return sum(1 << i for i, (c, r) in enumerate(SPOTS) if x0 <= c < x1 and y0 <= r < y1)


def test_no_blank_place_is_larger_than_the_one_the_check_measures():
    with figure.browser() as b:
        tab = b.new_page()
        found = tab.evaluate(MEASURE, [(SKILL / "scripts/shape.js").read_text(), SPOTS, CELL, COLS * CELL, ROWS * CELL])
    every = [(x1 - x0) * (y1 - y0) for x0 in range(COLS) for x1 in range(x0 + 1, COLS + 1) for y0 in range(ROWS) for y1 in range(y0 + 1, ROWS + 1)]
    masks = [cells(x0, y0, x1, y1) for x0 in range(COLS) for x1 in range(x0 + 1, COLS + 1) for y0 in range(ROWS) for y1 in range(y0 + 1, ROWS + 1)]
    assert len(found) == 4096 and len(every) == 60
    for filled, (x0, y0, x1, y1) in enumerate(found):
        largest = max((size for size, mask in zip(every, masks) if not mask & filled), default=0)
        assert (x1 - x0) * (y1 - y0) == largest and not cells(x0, y0, x1, y1) & filled, (bin(filled), (x0, y0, x1, y1), largest)
