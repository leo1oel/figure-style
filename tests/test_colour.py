"""Intent: the owner on the palette: classic red, yellow, blue and green with black, white and greys, for red-green blind
readers too. A reader without red or without green cones can tell any two category colours apart, and
sees each line of them against the page.

Bounded check: every pair of the five categories, as fills and as thin lines, for ordinary sight and both kinds of red-green blindness. The colours are read as the hex a browser shows; the
simulation and the distance are written here from their papers and share no code with the skill."""

import json
import math
from itertools import combinations

from conftest import SKILL

import colour
import pytest

# Machado, Oliveira and Fernandes 2009, severity 1, on linear RGB.
SIGHT = {
    "ordinary": ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
    "no red cones": ((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216), (-0.003882, -0.048116, 1.051998)),
    "no green cones": ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413), (-0.011820, 0.042940, 0.968881)),
}
# Distance in OKLab, times 100. Below about 8 two thin lines or small dots are taken for each other.
APART = 10
FROM_PAGE = 3  # WCAG 1.4.11, for parts of a graphic
WORDS = 4.5  # WCAG 1.4.3, for text of the size figures use

STYLE = json.loads((SKILL / "style.json").read_text())


def light(hexed: str) -> list[float]:
    return [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in (int(hexed[i : i + 2], 16) / 255 for i in (1, 3, 5))]


def contrast(a: str, b: str) -> float:
    x, y = sorted((sum(w * v for w, v in zip((0.2126, 0.7152, 0.0722), light(h))) + 0.05 for h in (a, b)), reverse=True)
    return x / y


def oklab(rgb) -> tuple[float, float, float]:
    """Björn Ottosson 2020, from linear sRGB."""
    r, g, b = rgb
    l, m, s = (math.cbrt(v) for v in (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b, 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b, 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b))
    return 0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s, 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s, 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s


def seen(hexed: str, sight: str):
    rgb = light(hexed)
    return oklab([min(1, max(0, sum(w * v for w, v in zip(row, rgb)))) for row in SIGHT[sight]])


SHOWN = {name: colour.hexed(lch) for name, lch in colour.palette(STYLE).items()}


def test_a_figure_stands_on_white():
    """The owner: a figure that is not told where it goes is white."""
    assert SHOWN["paper"] == "#ffffff"


@pytest.mark.parametrize("strength", ["", "-line"])
def test_red_green_blind_readers_tell_any_two_categories_apart(strength):
    five = [f"c{i}{strength}" for i in range(1, 6)]
    near = {(a, b, sight): round(d, 1) for a, b in combinations(five, 2) for sight in SIGHT if (d := 100 * math.dist(seen(SHOWN[a], sight), seen(SHOWN[b], sight))) < APART}
    assert not near


def test_a_thin_line_of_every_category_is_seen_on_the_page():
    pale = {name: round(r, 2) for i in range(1, 6) if (r := contrast(SHOWN[name := f"c{i}-line"], SHOWN["paper"])) < FROM_PAGE}
    assert not pale


def test_words_can_be_read_on_every_ground_parts_md_gives_them():
    """Intent: the owner: the palette is easy on the eye."""
    grounds = {"ink": ["paper"], "key": ["paper"], "muted": ["paper"], "on-accent": ["accent"], **{f"c{i}-text": ["paper", f"c{i}-pale"] for i in range(1, 6)}}
    faint = {(words, on): round(r, 2) for words, on_ in grounds.items() for on in on_ if (r := contrast(SHOWN[words], SHOWN[on])) < WORDS}
    assert not faint
