"""Intent: the owner: a figure has the colour of the page it stands on, not a white block in it, follows that page when its
theme changes, and everything on it can still be read; a card loads it from plain script and font files.

Bounded check: every grey, and every colour whose channels are multiples of 0x33, as the ground. What the page shows is
worked out here from the CSS, with test_colour.py's maths, which shares no code with the skill. Where no colour at all
reaches a ratio on a ground near the middle, the figure's has to come nearly as far as black or white would."""

import json
import math
import re
from itertools import combinations, product

import pytest

import figure
from build import card, embed, load, stylesheet
from conftest import SKILL
from test_colour import APART, FROM_PAGE, SIGHT, WORDS, contrast, light, oklab, seen as sight_of

import colour

STYLE = json.loads((SKILL / "style.json").read_text())
STEPS = range(0, 256, 0x33)
GROUNDS = sorted({f"#{v:02x}{v:02x}{v:02x}" for v in range(256)} | {"#%02x%02x%02x" % rgb for rgb in product(STEPS, STEPS, STEPS)}
                 | {"#fafafa", "#30353b", "#0f1424"})


def hex_of_oklab(L: float, a: float, b: float) -> str:
    """Björn Ottosson 2020, to sRGB."""
    l, m, s = ((L + i * a + j * b) ** 3 for i, j in ((0.3963377774, 0.2158037573), (-0.1055613458, -0.0638541728), (-0.0894841775, -1.291485548)))
    rgb = (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s, -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s)
    return "#" + "".join(f"{round(255 * (12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055)):02x}" for v in (min(1, max(0, v)) for v in rgb))


def shown(block: str, host: dict[str, str]) -> dict[str, str]:
    """Each variable of one rule as the hex a browser shows; `host` holds the page's own variables."""
    values = dict(re.findall(r"--([\w-]+):([^;}]+)", block))

    def of(value: str) -> str:
        if value.startswith("#"):
            return value
        if mix := re.fullmatch(r"color-mix\(in oklab,var\(--ink\) (\d+)%,var\(--paper\)\)", value):
            part = int(mix[1]) / 100
            return hex_of_oklab(*(part * i + (1 - part) * j for i, j in zip(oklab(light(of(values["ink"]))), oklab(light(of(values["paper"]))))))
        name, fallback = re.fullmatch(r"var\(--([\w-]+)(?:,(.+))?\)", value).groups()
        return host.get(name) or (of(values[name]) if name in values else of(fallback))

    return {name: of(value) for name, value in values.items()}


def unread(seen: dict[str, str]) -> dict:
    """The words and lines that stand off too little from what they lie on."""
    out = {}
    needs = [("ink", ["paper"], WORDS), ("muted", ["paper"], WORDS),
             *((f"c{i}-text", ["paper", f"c{i}-pale"], WORDS) for i in range(1, 6)), *((f"c{i}-line", ["paper"], FROM_PAGE) for i in range(1, 6))]
    for name, under, least in needs:
        ratio = min(contrast(seen[name], seen[u]) for u in under)
        best = max(min(contrast(end, seen[u]) for u in under) for end in ("#000000", "#ffffff"))
        if ratio < min(least, 0.93 * best):
            out[name] = (seen[name], [seen[u] for u in under], round(ratio, 2))
    return out


def test_words_and_lines_can_be_read_on_every_colour_given_as_the_ground():
    faults = {}
    for ground in GROUNDS:
        seen = shown(colour.grounded(STYLE, ground), {})
        if seen["paper"] != ground or (wrong := unread(seen)):
            faults[ground] = (seen["paper"], unread(seen))
    assert not faults, (len(faults), dict(list(faults.items())[:3]))


# A theme's ground may be any grey up to the palest dark one, or from the deepest light one to white.
@pytest.mark.parametrize("dark, greys", [(False, range(235, 256)), (True, range(0, 58))])
def test_words_and_lines_can_be_read_on_every_grey_a_variable_ground_may_be(dark, greys):
    css = colour.grounded(STYLE, "var(--page)", "var(--words)", "var(--quiet)")
    blocks = re.findall(r"\.fgs(\[data-dark\])?\{([^}]*)\}", css)
    block = next(body for mark, body in blocks if bool(mark) == dark)
    text, quiet = ("#e5e8ec", "#b3b8ca") if dark else ("#222427", "#4c536b")
    faults = {}
    for v in greys:
        ground = f"#{v:02x}{v:02x}{v:02x}"
        if wrong := unread(shown(block, {"page": ground, "words": text, "quiet": quiet})):
            faults[ground] = wrong
    assert not faults, (len(faults), dict(list(faults.items())[:3]))


def test_red_green_blind_readers_tell_the_lines_apart_on_every_light_grey_ground():
    """A variable ground is included: its light colours are also what a white card gets."""
    blocks = {f"#{v:02x}{v:02x}{v:02x}": colour.grounded(STYLE, f"#{v:02x}{v:02x}{v:02x}") for v in range(235, 256)}
    blocks["var"] = colour.grounded(STYLE, "var(--page)").split(".fgs[data-dark]")[0]
    near = {}
    for ground, css in blocks.items():
        lines = shown(re.search(r"\{([^}]*)\}", css)[1], {})
        for a, b in combinations(range(1, 6), 2):
            for sight in SIGHT:
                if (d := 100 * math.dist(sight_of(lines[f"c{a}-line"], sight), sight_of(lines[f"c{b}-line"], sight))) < APART:
                    near[ground, a, b, sight] = round(d, 1)
    assert not near, (len(near), dict(list(near.items())[:4]))


def test_words_in_the_grounds_colour_can_be_read_on_the_fourth_grey_of_every_light_grey_ground():
    """The kit writes them there, such as the name of a stretch of a strip."""
    faint = {}
    for v in range(0xc0, 0x100):
        seen = shown(re.search(r"\{([^}]*)\}", colour.grounded(STYLE, f"#{v:02x}{v:02x}{v:02x}"))[1], {})
        if (ratio := contrast(seen["paper"], seen["s4"])) < WORDS:
            faint[seen["paper"]] = round(ratio, 2)
    assert not faint


def test_without_a_ground_nothing_is_added_and_with_one_the_white_margin_goes():
    assert "data-dark]{" not in stylesheet() and "box-shadow:none;color-scheme" not in stylesheet()
    assert "box-shadow:none;color-scheme:dark;--paper:#0f1424;" in stylesheet("#0f1424")


@pytest.mark.parametrize("ground", ["grey", "#fff", "var(--paper)", "var(--ink, #000000)", "red;} body{display:none"])
def test_a_ground_that_cannot_be_used_is_refused(ground):
    with pytest.raises(figure.FigureError, match="ground"):
        stylesheet(ground)


THEMES = "<style>html{--page:#ffffff;--words:#1b2033;--quiet:#4c536b}html[data-theme=dark]{--page:#0f1424;--words:#e7e9f2;--quiet:#b3b8ca}body{background:var(--page)}</style>"


def test_a_piece_of_a_post_takes_the_pages_colour_and_follows_its_theme():
    pieces = embed([load(SKILL / "examples/temperature")], "var(--page)", "var(--words)", "var(--quiet)")
    body = f'{THEMES}<style>{pieces["figure-style.css"]}</style><script>{pieces["figure-style.js"]}</script>{pieces["temperature.html"]}'
    with figure.browser() as b, figure.opened(b, f"<!doctype html><html><head></head><body>{body}</body></html>", width=798) as (tab, faults):
        look = "() => { const f = document.querySelector('.fgs'), s = getComputedStyle(f); return [s.backgroundColor, s.color, f.hasAttribute('data-dark')]; }"
        assert tab.evaluate(look) == ["rgb(255, 255, 255)", "rgb(27, 32, 51)", False]
        tab.evaluate("document.documentElement.dataset.theme = 'dark'")
        tab.wait_for_function("document.querySelector('.fgs').hasAttribute('data-dark')", timeout=3000)
        assert tab.evaluate(look) == ["rgb(15, 20, 36)", "rgb(231, 233, 242)", True]
        tab.evaluate("delete document.documentElement.dataset.theme")
        tab.wait_for_function("!document.querySelector('.fgs').hasAttribute('data-dark')", timeout=3000)
        assert faults == []


def test_a_card_draws_its_figures_from_files_alone_and_without_fonts_where_none_may_load(tmp_path):
    files = card([load(SKILL / "examples/robot-sort")], tmp_path)
    for name, content in files.items():
        (tmp_path / name).write_bytes(content if isinstance(content, bytes) else content.encode())
    shown_, plain = files["card.html"], files["card-nofonts.html"]
    assert "data:" not in shown_ and "@font-face" in shown_
    # A change card's own part takes no font and no form control.
    assert "@font-face" not in plain and not re.search(r"<(input|select|textarea|button|form)\b", plain)
    with figure.browser() as b:
        for body in ("card.html", "card-nofonts.html"):
            (tmp_path / "page.html").write_text(f'<!doctype html><html><head><meta charset="utf-8"><style>html{{--bg-2:#0f1424;--fg-1:#e7e9f2;--fg-2:#b3b8ca}}svg path:not([fill]){{fill:none}}</style></head><body>{files[body]}</body></html>')
            tab = b.new_page()
            faults = []
            tab.on("pageerror", lambda e: faults.append(str(e)))
            tab.goto((tmp_path / "page.html").as_uri())
            tab.wait_for_selector(".fgs svg.draw path", state="attached")
            seen = tab.evaluate("() => [document.querySelector('.fgs').hasAttribute('data-dark'), getComputedStyle(document.querySelector('.fgs .play svg path')).fill, document.querySelector('.fgs svg.draw').getAttribute('tabindex')]")
            # A drawing the reader works is kept from the card's picture viewer by its tabindex.
            assert seen == [True, "rgb(231, 233, 242)", "0"] and faults == [], (body, seen, faults)
            tab.close()


def test_hidden_words_are_not_read_as_black_ones_on_a_dark_ground(tmp_path):
    (tmp_path / "figure.json").write_text(json.dumps({"says": "s", "caption": "c"}))
    (tmp_path / "figure.js").write_text('function draw(k) { const n = k.text("later", 10, 20, "later"); n.setAttribute("visibility", "hidden"); k.text("now", 10, 40, "now"); return 60; }')
    with figure.browser() as b, figure.opened(b, figure.page(load(tmp_path), ground="#0f1424"), width=798) as (tab, _):
        read = {who: ratio for who, ratio, _ in tab.evaluate(figure.COLLECT)["contrast"]}
        assert list(read) == ["now"] and read["now"] > WORDS, read
