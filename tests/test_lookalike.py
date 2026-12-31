"""Intent: the owner: think of red-green blindness, red and green alone must not tell things apart. Where lightness cannot keep two
category colours apart, words in them are refused and lines in them need a dash or a name.

Bounded check: every pair of the five categories, as words and as lines, on white, every light grey down to #c0c0c0 and two dark
grounds, with neither, one or both lines dashed or named. The distance is test_colour.py's, which shares no code with the skill."""

import json
import math
import re
from itertools import combinations

import figure
import rules
from build import load
from conftest import SKILL
from test_colour import APART, SIGHT, seen
from test_ground import shown

import colour

STYLE = json.loads((SKILL / "style.json").read_text())
GROUNDS = ["#ffffff", *(f"#{v:02x}{v:02x}{v:02x}" for v in range(0xc0, 0xff)), "#0f1424", "#30353b"]


def on(ground: str) -> dict[str, str]:
    """The palette as check reads it off a page on this ground."""
    hexes = {k: colour.hexed(v) for k, v in colour.palette(STYLE).items()} if ground == "#ffffff" else shown(re.search(r"\{([^}]*)\}", colour.grounded(STYLE, ground))[1], {})
    return {name: "rgb({}, {}, {})".format(*(int(h[i : i + 2], 16) for i in (1, 3, 5))) for name, h in hexes.items()}


def looks_alike(a: str, b: str) -> bool:
    x, y = ("#%02x%02x%02x" % tuple(map(int, re.findall(r"\d+", v))) for v in (a, b))
    return min(math.dist(seen(x, s), seen(y, s)) for s in SIGHT) * 100 < APART


def record(tag: str, key: str, paint: str, *, dashed=False, names=None):
    return {"tag": tag, "key": key, "hit": False, "clip": False, "hushed": False, "text": "word" if tag == "text" else "", "dashed": dashed, "names": names, "series": None,
            "fill": paint if tag == "text" else None, "stroke": None if tag == "text" else paint}


def test_every_pair_of_categories_on_every_ground_is_refused_just_where_only_colour_tells_it():
    wrong, refused, worded = [], set(), set()
    for ground in GROUNDS:
        palette = on(ground)
        for a, b in combinations(range(1, 6), 2):
            words = [record("text", f"word:{n}", palette[f"c{n}-text"]) for n in (a, b)]
            want = looks_alike(palette[f"c{a}-text"], palette[f"c{b}-text"])
            if bool(rules.lookalikes(words, palette)) != want:
                wrong.append((ground, a, b, "words", want))
            for dashes in ((False, False), (True, False), (False, True), (True, True)):
                for named in ((), (a,), (b,), (a, b)):
                    lines = [record("path", f"way:{n}", palette[f"c{n}-line"], dashed=d) for n, d in zip((a, b), dashes)]
                    lines += [record("text", f"name:{n}", palette["ink"], names=json.dumps([str(n), "Name"])) for n in named]
                    want = dashes[0] == dashes[1] and not named and looks_alike(palette[f"c{a}-line"], palette[f"c{b}-line"])
                    if bool(rules.lookalikes(lines, palette)) != want:
                        wrong.append((ground, a, b, "lines", dashes, named, want))
                    elif want:
                        refused.add((ground, a, b))
            if bool(rules.lookalikes(words, palette)):
                worded.add((ground, a, b))
    assert not wrong, (len(wrong), wrong[:5])
    # Not vacuous: red and green words are refused on white and on a dark grey; lines only on a deep grey.
    assert {("#ffffff", 2, 3), ("#30353b", 2, 3)} <= worded
    assert ("#d4d4d4", 2, 3) in refused and ("#ffffff", 2, 3) not in refused


def alike_faults(folder, ground: str, body: str) -> list[str]:
    (folder / "figure.json").write_text(json.dumps({"says": "Two ways differ.", "caption": "Made-up values.", "marks": {"way": "one way", "word": "a way's name", "name": "a way's name"}}))
    (folder / "figure.js").write_text(f"function draw(k) {{ const w = k.W - 90; {body} return 255; }}")
    return [re.sub(r"^\[.*?\] ", "", f).split(": ")[0] for f in figure.check(load(folder), "3.25in", ground) if "look alike" in f]


def test_check_reads_colours_dashes_and_names_off_the_drawn_figure(tmp_path):
    lines = 'k.line("way:fast", 0, 30, w, 230, {{ stroke: "c2"{0} }}); k.line("way:slow", 0, 230, w, 30, {{ stroke: "c3" }});'
    words = 'k.text("word:fast", k.W, 60, "cached", { tone: "c2" , anchor: "end" }); k.text("word:slow", k.W, 210, "fetched", { tone: "c4", anchor: "end" });'
    named = 'k.ends("name", w + 6, [{ id: "slow", y: 30, text: "fetched" }]);'
    assert alike_faults(tmp_path, "#ffffff", lines.format("") + words) == ["word:fast and word:slow"]
    assert alike_faults(tmp_path, "#d4d4d4", lines.format("")) == ["way:fast and way:slow"]
    # The owner: red and green alone must not tell things apart, so words in them are refused even on white.
    assert alike_faults(tmp_path, "#ffffff", words.replace('"c4"', '"c3"')) == ["word:fast and word:slow"]
    inked = 'k.text("word:fast", k.W, 60, "cached", { tone: "c2", anchor: "end" }); k.circle("word:slow:dot", k.W - 70, 205, 3.5, { fill: "c3" }); k.text("word:slow", k.W, 210, "fetched", { tone: "key", anchor: "end" });'
    assert alike_faults(tmp_path, "#ffffff", inked) == []
    assert alike_faults(tmp_path, "#d4d4d4", lines.format(", dashed: true")) == []
    assert alike_faults(tmp_path, "#d4d4d4", lines.format("") + named) == []
