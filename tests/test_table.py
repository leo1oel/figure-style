"""Intent: the owner: a table is a real table, live on the web and ready to go into LaTeX. One table is
written once and read in two places, so the two must say the same: every cell the same number or words, and the best and
second best marked on the same cells, each in its own right place.

Property test: random tables drawn by the real page. The page is read cell by cell from the browser; the LaTeX is read
back by the small reader below, which follows TeX's own rules for quotes, dashes and escapes and shares no code with
the kit. Values are checked against the numbers that went in.

The owner: a table follows the norms for what stands in the middle, at the left and at the right. The norm
for a column of numbers: their decimal points stand under each other, on the page and in the LaTeX, for every table."""

import json
import re

import pytest
from hypothesis import HealthCheck, given, seed, settings
from hypothesis import strategies as st

import figure
import latex
from build import SKILL, load, page

FIGURE = {"says": "s", "caption": "c"}
DRAW = "window.SPEC = { cols: [{ label: 'a' }], rows: [['b']] };\nfunction table() { return window.SPEC; }\n"
READ = r"""(spec) => {
  window.SPEC = spec;
  fig.go({ view: "table" });
  const words = (n) => n.textContent, table = document.querySelector(".fgs table"), own = (c) => c.querySelector(":scope > span:not([class])") ?? c;
  // Empty room that keeps numbers under each other is not a word of the cell.
  const seen = (n) => { const out = [], walk = document.createTreeWalker(n, NodeFilter.SHOW_TEXT, (t) => (t.parentElement.closest(".room") ? 2 : 1)); while (walk.nextNode()) out.push(walk.currentNode); return out; };
  // Where the last digit before a decimal point ends on the page: of the number, and of what follows its ±.
  const ones = (c) => seen(own(c)).flatMap((t) => [...t.data.matchAll(/(?<![\d.])[\d,]*\d/g)].map((m) => { const r = document.createRange(); r.setStart(t, m.index + m[0].length - 1); r.setEnd(t, m.index + m[0].length); return r.getBoundingClientRect().right; }));
  return {
    tex: fig.tex({ caption: "c", label: "t" }),
    heads: [...table.querySelectorAll("thead tr:last-child th")].map(words),
    rows: [...table.querySelectorAll("tbody tr")].map((tr) => [...tr.children].map((c) => [seen(own(c)).map((t) => t.data).join(""), c.classList.contains("best") ? "best" : c.classList.contains("second") ? "second" : ""])),
    ones: [...table.querySelectorAll("tbody tr")].map((tr) => [...tr.children].map((c) => (c.matches("td.num") ? ones(c) : []))),
  };
}"""

COMMAND = {"textbackslash": "\\", "textasciitilde": "~", "textasciicircum": "^", "textasciigrave": "`", "ldots": "…", "checkmark": "✓"}
MATHS = {"times": "×", "pm": "±", "cdot": "·", "le": "≤", "ge": "≥", "neq": "≠", "approx": "≈", "infty": "∞", "to": "→", "leftarrow": "←", "uparrow": "↑", "downarrow": "↓", "tau": "τ", "alpha": "α", "mu": "µ"}
JOINED = {"---": "—", "--": "–", "``": "“", "''": "”", ",,": "„", "<<": "«", ">>": "»", "?`": "¿", "!`": "¡"}


def group(tex: str, i: int) -> int:
    """Where the brace group that opens at i closes."""
    depth = 0
    for j in range(i, len(tex)):
        depth += {"{": 1, "}": -1}.get(tex[j], 0) if tex[j - 1] != "\\" or tex[j - 2 : j] == "\\\\" else 0
        if depth == 0:
            return j
    raise AssertionError(f"unclosed brace in {tex!r}")


def read_tex(tex: str, maths=False) -> tuple[str, set[str]]:
    """The characters TeX prints for a piece of source, and the marks round the whole of it."""
    out, marks, i = "", set(), 0
    while i < len(tex):
        c = tex[i]
        if c == "\\":
            m = re.compile(r"\\([a-zA-Z]+|.)").match(tex, i)
            name, i = m[1], m.end()
            if name in ("textbf", "underline", "textit", "texttt"):
                end = group(tex, i)
                inner, more = read_tex(tex[i + 1 : end])
                if m.start() == 0 and end == len(tex) - 1:
                    marks |= {name} | more
                out, i = out + inner, end + 1
            elif name == "phantom":
                i = group(tex, i) + 1
            elif name in COMMAND:
                out += COMMAND[name]
                i += 2 if tex[i : i + 2] == "{}" else 0
            elif maths and name in MATHS:
                out += MATHS[name]
            elif name == ",":
                out += "\u2009"
            else:
                assert name in "&%$#_{}", f"\\{name} in {tex!r}"
                out += name
        elif c == "$":
            end = tex.index("$", i + 1)
            out, i = out + read_tex(tex[i + 1 : end], True)[0], end + 1
        elif c in "{}":
            i += 1
        elif c == "~":
            out, i = out + "\u00a0", i + 1
        else:
            assert c not in "&#^%", f"a bare {c} in {tex!r}"
            joined = "" if maths else next((j for j in JOINED if tex.startswith(j, i)), "")
            out += JOINED.get(joined) or {"`": "‘", "'": "’", "-": "−" if maths else "-"}.get(c, c)
            i += len(joined) or 1
    return out, marks


def without_room(cell: str) -> str:
    """A cell without the empty room before and behind it, which is no part of what its marks go round."""
    return re.sub(r"^\\phantom\{[^}]*\}|\\phantom\{[^}]*\}$", "", cell)


def room_taken(cell: str) -> list[tuple[str, int]]:
    """For a number, and for what follows its ±: the signs, digits and commas up to its ones, empty room among them, and how many decimals follow."""
    text = re.sub(r"\d", "0", read_tex(cell.replace("\\phantom{", "{"))[0]).replace("−", "+")
    parts = (part.partition(".") for part in text.split(" ± "))
    return [("".join(sorted(whole)), len(decimals)) for whole, _, decimals in parts]


def split(line: str) -> list[str]:
    return re.split(r"(?<!\\) & ", line.removesuffix(" \\\\"))


def read_table(tex: str) -> tuple[list[str], list]:
    lines = tex[tex.index("\\toprule") : tex.index("\\bottomrule")].splitlines()[1:]
    head = max(i for i, line in enumerate(lines[: lines.index("\\midrule")]))
    rows = []
    for line in lines[lines.index("\\midrule") + 1 :]:
        if line == "\\midrule":
            continue
        section = re.fullmatch(r"\\multicolumn\{\d+\}\{@\{\}l\}\{\\textit\{(.*)\}\} \\\\", line)
        rows.append([(read_tex(section[1])[0], "")] if section else
                    [(text, "best" if "textbf" in marks else "second" if "underline" in marks else "") for text, marks in map(read_tex, map(without_room, split(line)))])
    return [read_tex(c)[0] for c in split(lines[head])], rows


def same(text: str) -> str:
    # TeX prints the typewriter apostrophe as a closing quote, as a printed page does.
    return text.replace("'", "’")


@pytest.fixture(scope="module")
def tab(tmp_path_factory):
    folder = tmp_path_factory.mktemp("table")
    (folder / "figure.json").write_text(json.dumps(FIGURE))
    (folder / "figure.js").write_text(DRAW)
    with figure.browser() as b, figure.opened(b, page(load(folder)), width=798) as (tab, faults):
        yield tab
        assert faults == []


# What names of models, files, units and measures are made of, and every character TeX gives a meaning of its own.
piece = st.sampled_from(["GPT", "a_b", "$\\tau$", "$\\alpha$", "`x_1 --flag`", "50%", "R&D", "#1", "{", "}", "~", "^", "\\", "|", "<", ">", "-", "--", "---", "'", "''", '"', "“q”", "`", ",", "?", "!", " ", " ", "é", "×", "±", "≤", "→", "–", "\u00a0", "\u2009", "3.5", "…", "✓", "[CLS]", "*"])
# A digit straight after a closing $ makes it a price, not math, so no name is written that way.
words = st.lists(piece, min_size=1, max_size=5).map("".join).filter(lambda s: s.strip(" ") == s and "  " not in s and s.count("`") % 2 == 0 and "**" not in s and not re.search(r"\$\d", s))
number = st.one_of(st.floats(-2e4, 2e4).map(lambda v: round(v, 3)), st.integers(-3, 3), st.sampled_from([0, -0.04, 0.05, 99.95, 1234567, 11.2, 11.2, 3e-7]))
cell = st.one_of(number, number, st.none(), st.tuples(number, st.floats(0, 9).map(lambda v: round(v, 2))).map(lambda p: {"v": p[0], "pm": p[1]}))
way = st.sampled_from(["max", "min", None])


@st.composite
def tables(draw):
    n, across = draw(st.integers(1, 4)), draw(st.booleans())
    cols = [{"label": draw(words)}] + [{k: v for k, v in {"label": draw(words), "unit": draw(st.sampled_from([None, "%", "ms"])), "best": None if across else draw(way), "digits": draw(st.sampled_from([None, None, 0, 1, 2])), "ranked": draw(st.sampled_from([None, None, False])) if across else None, "signed": draw(st.sampled_from([None, None, True]))}.items() if v is not None} for _ in range(n)]
    rows = []
    for _ in range(draw(st.integers(1, 6))):
        if draw(st.integers(0, 4)) == 0:
            rows.append({"section": draw(words), **({"best": draw(way)} if across else {})})
        rows.append([draw(words)] + [draw(cell) for _ in range(n)])
    return {"cols": cols, "rows": rows, "across": across, **({"best": draw(way)} if across else {})}


def shown(text: str) -> float:
    return float(text.replace(",", "").replace("−", "-"))


def holds(text: str, given: float, digits: int | None):
    """The number written is the one given: every decimal of it, or as many as the column asks for."""
    places = len(text.partition(".")[2])
    assert abs(shown(text) - given) <= (1e-9 * abs(given) if digits is None else 0.5 * 10**-digits + 1e-9) and places == (places if digits is None else digits), (given, text)


def marks_due(values: list, best) -> list[str]:
    """Every cell that ties for first is best; the next value is second when at least three compete."""
    there = sorted({v for v in values if v is not None}, reverse=best == "max")
    count = sum(v is not None for v in values)
    return ["best" if best and count > 1 and v is not None and v == there[0] else "second" if best and count > 2 and len(there) > 1 and v == there[1] else "" for v in values]


def numbers_stand_under_each_other(out, spec):
    lines = [split(line) for line in out["tex"].split("\\midrule", 1)[1].splitlines() if " & " in line]
    places = [at for at, row in zip(out["ones"], spec["rows"], strict=True) if isinstance(row, list)]
    body = [row for row in spec["rows"] if isinstance(row, list)]
    for j in range(1, len(spec["cols"])):
        there = [i for i, row in enumerate(body) if row[j] is not None]
        for n in (0, 1):
            across = [places[i][j][n] for i in there if len(places[i][j]) > n]
            assert not across or max(across) - min(across) < 0.6, ("page", j, n, across)
        assert len({str(room_taken(lines[i][j])) for i in there}) <= 1, ("latex", j, [lines[i][j] for i in there])


def judge(tab, spec):
    out = tab.evaluate(READ, spec)
    numbers_stand_under_each_other(out, spec)
    # After \\ and after a rule TeX looks past the line's end for a [ or a * of its own.
    assert not re.search(r"(\\\\|\\toprule|\\midrule)\s*[\[*]", out["tex"]), out["tex"]
    heads, rows = read_table(out["tex"])
    assert [same(h) for h in heads] == [same(h) for h in out["heads"]], "heads"
    web = [[(same(t), m) for t, m in r] for r in out["rows"]]
    assert [[(same(t), m) for t, m in r] for r in rows] == web, "cells"
    body, best = [], spec.get("best")
    for given_row, row in zip(spec["rows"], web, strict=True):
        if isinstance(given_row, dict):
            best = given_row.get("best") or spec.get("best")
            continue
        values = []
        for col, g, (text, mark) in zip(spec["cols"][1:], given_row[1:], row[1:], strict=True):
            v = g["v"] if isinstance(g, dict) else g
            assert (text == "–") == (v is None), (g, text)
            value, _, spread = text.partition(" ± ")
            values.append(None if v is None else shown(value))
            assert text.startswith("+") == bool(col.get("signed") and v is not None and values[-1] > 0), (g, text)
            if v is not None:
                holds(value, v, col.get("digits"))
                assert bool(spread) == isinstance(g, dict), (g, text)
                if spread:
                    holds(spread, g["pm"], col.get("digits"))
        body.append((values, [m for _, m in row[1:]], best))
    if spec.get("across"):
        for values, marks, best in body:
            # A column of differences, say, stands beside the ones that compete.
            competing = [None if col.get("ranked") is False else v for col, v in zip(spec["cols"][1:], values, strict=True)]
            assert marks == marks_due(competing, best), (values, marks, best)
    else:
        for j, col in enumerate(spec["cols"][1:]):
            assert [m[j] for _, m, _ in body] == marks_due([v[j] for v, _, _ in body], col.get("best")), col


@seed(20261228)
@settings(max_examples=400, deadline=None, database=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(spec=tables())
def test_the_latex_table_says_what_the_page_says(tab, spec):
    judge(tab, spec)


@pytest.mark.parametrize("name", ["-–", "a''b"])
def test_signs_that_tex_would_join_stay_apart(tab, name):
    """Found by the property test: a hyphen before a dash printed as one longer dash."""
    judge(tab, {"cols": [{"label": name}, {"label": "x"}], "rows": [[name, 1]]})


@pytest.mark.skipif(not latex.engine(), reason="no LaTeX on this computer")
def test_a_table_of_awkward_characters_compiles(tab):
    awkward = ["a_b & 50% #1 {x} ~ ^ \\ | < >", "“q” 'r' \"s\" -- --- …", "× ± ≤ → – ✓ µ $\\tau_1 \\le 2$ `x_1 --flag`"]
    out = tab.evaluate(READ, {"cols": [{"label": "R&D_x"}, {"label": "50%", "unit": "%", "best": "max"}], "rows": [{"section": "A & B"}] + [[a, i + 0.5] for i, a in enumerate(awkward)], "note": "100% & more"})
    width, faults = latex.width_of(out["tex"], 3.25)
    assert faults == [] and 2 < width < 6, (width, faults)


def test_a_computed_table_takes_its_words_from_figure_json(tab, tmp_path):
    (tmp_path / "figure.json").write_text(json.dumps({**FIGURE, "text": {"m": "Model"}, "data": {"score": 1}}))
    (tmp_path / "figure.js").write_text("function table({ t, data }) { return { cols: [{ label: t('m') }, { label: 'Score' }], rows: [['A', data.score]] }; }")
    with figure.opened(tab.context.browser, page(load(tmp_path)), width=798) as (tab, _):
        assert read_table(tab.evaluate("() => fig.tex({ caption: 'c', label: 't' })")) == (["Model", "Score"], [[("A", ""), ("1", "")]])


def test_the_best_cell_is_marked_in_the_accent(tab):
    """The owner, of a table that had taken the yellow of the page it was redrawn from: every table has the skill's own colours."""
    tab.evaluate(READ, {"cols": [{"label": "a"}, {"label": "b", "best": "max"}], "rows": [["x", 1], ["y", 2]]})
    best, accent, yellow = tab.evaluate("""() => { const probe = document.createElement("i"), of = (v) => { probe.style.background = v; document.querySelector(".fgs").append(probe); return getComputedStyle(probe).backgroundColor; }; return [getComputedStyle(document.querySelector(".fgs td.best > span:not(.room)")).backgroundColor, of("var(--accent-pale)"), of("var(--c4-pale)")]; }""")
    assert best == accent != yellow, (best, accent, yellow)
