"""Turns a figure folder (figure.json, figure.js, pictures) into a self-contained page, or into pieces a post can hold."""

import base64
import difflib
import functools
import gzip
import html
import json
import mimetypes
import re
from decimal import Decimal
from pathlib import Path

import colour

SKILL = Path(__file__).resolve().parent.parent
# A real bold: a browser-made one is printed as a Type 3 font, which many venues reject.
FONTS = [("Fgs Mono", "ioskeley-mono.woff2", "normal", 400), ("Fgs Mono", "ioskeley-mono-bold.woff2", "normal", 700),
         ("Fgs Serif", "stix-two-italic.woff2", "italic", 400)]
KIT = ("kit.js", "parts.js", "things.js", "scene.js", "table.js", "read.js", "page.js", "notes-store.js", "notes.js")
# The widest text a page holds in two columns, a little over IEEE's 7.16, and the space between them.
PAGE_IN, GUTTER_IN = 7.5, 0.25
# Far more than a hand can tell apart on a slider, and check reads every one.
MOST_STEPS = 1000
UNITS_PER = {"in": 96, "pt": 96 / 72, "mm": 96 / 25.4, "cm": 96 / 2.54}


class FigureError(Exception):
    pass


def column_units(width: str) -> float:
    """"3.25in" as drawing units: one unit prints as 0.75 pt."""
    m = re.fullmatch(r"(\d+(?:\.\d+)?)(in|pt|mm|cm)", width)
    if not m:
        raise FigureError(f"column width {width!r}: write it like 3.25in, 234pt or 83mm")
    return round(float(m[1]) * UNITS_PER[m[2]], 3)


def text_units(column: str) -> float:
    """How wide the text of a whole page is: two columns and the gap between them, or the one column where no page has room for two."""
    one = column_units(column)
    both = 2 * one + UNITS_PER["in"] * GUTTER_IN
    return both if both <= UNITS_PER["in"] * PAGE_IN else one


def print_units(meta: dict, column: str) -> float:
    """How wide the figure prints: one column, or all of them."""
    return text_units(column) if (meta.get("paper") or {}).get("columns") == 2 else column_units(column)


def by_language(value, where="") -> str | None:
    """Where a string is given once for each language, which figures no longer are."""
    if isinstance(value, dict):
        if value and value.keys() <= {"zh", "en"}:
            return where
        return next((w for k, v in value.items() if (w := by_language(v, f"{where}.{k}".lstrip(".")))), None)
    return next((w for v in value if (w := by_language(v, where))), None) if isinstance(value, list) else None


def run_of(run: dict) -> list:
    """{"from", "to", "step"} as the numbers it stands for, written as short as the step is."""
    wrong = FigureError(f'figure.json "slider": "values" is {json.dumps(run)}; write a list, or {{"from": 0, "to": 15, "step": 0.1}} with "to" a whole number of steps above "from"')
    if run.keys() != {"from", "to", "step"} or not all(isinstance(v, (int, float)) for v in run.values()) or run["step"] <= 0 or run["to"] <= run["from"]:
        raise wrong
    start, end, step = (Decimal(str(run[k])) for k in ("from", "to", "step"))
    count, rest = divmod(end - start, step)
    if rest or count > MOST_STEPS:
        raise wrong
    values = [start + i * step for i in range(int(count) + 1)]
    return [int(v) if v == v.to_integral_value() else float(v) for v in values]


def declared(source: str) -> set[str]:
    """The functions a script declares at its outermost level, which is where they start a line."""
    return set(re.findall(r"^(?:async[ \t]+)?function[ \t]+(\w+)", source, re.M))


def joined(folder: Path, use, own: str) -> str:
    """The shared files figure.json "use" lists, then figure.js, as one script."""
    if use is None:
        use = []
    if not isinstance(use, list) or not all(isinstance(f, str) for f in use):
        raise FigureError(f'figure.json "use" is {json.dumps(use)}; it lists script files, such as ["../lib/shared.js"]')
    scripts = []
    for file in use:
        try:
            scripts.append((file, (folder / file).read_text()))
        except OSError as e:
            raise FigureError(f'figure.json "use": {file} cannot be read from {folder}: {e.strerror}') from e
    scripts.append(("figure.js", own))
    # JavaScript lets a later function of one name replace the earlier without a word, and the first caller then fails far from the cause.
    where: dict[str, str] = {}
    for file, source in scripts:
        for name in sorted(declared(source)):
            if name in where:
                raise FigureError(f"function {name} is declared in {where[name]} and again in {file}, and the second silently replaces the first; rename one")
            where[name] = file
    for name in ("mount", "desk"):
        if name in where:
            raise FigureError(f"{where[name]}: the page has a {name} of its own, which a function of that name would hide; rename yours")
    for file, source in scripts:
        if m := re.search(r"^(?:(?:async[ \t]+)?function[ \t]+table[ \t]*|(?:const|let)[ \t]+table[ \t]*=[ \t]*(?:async[ \t]*)?)\(([^)]*)\)", source, re.M):
            first = m[1].strip()
            # The real table's function takes one object, {data, tab, t}.
            if first and not first.startswith("{") and ("," in first or first.split("=")[0].strip() == "k"):
                raise FigureError(f"{file}: a function named table is taken for the real table, which the page calls as table({{data, tab, t}}); yours takes ({m[1]}), so give it another name, such as drawTable")
    return "\n".join(source for _, source in scripts if source)


def load(folder: Path) -> dict:
    if not (folder / "figure.json").is_file():
        raise FigureError(f"{folder} has no figure.json")
    try:
        meta = json.loads((folder / "figure.json").read_text())
    except json.JSONDecodeError as e:
        raise FigureError(f"figure.json: {e}") from e
    if isinstance(meta.get("data"), str):
        try:
            meta["data"] = json.loads((folder / meta["data"]).read_text())
        except (OSError, json.JSONDecodeError) as e:
            raise FigureError(f'"data": {meta["data"]!r} in figure.json: {e}') from e
    if where := by_language({k: v for k, v in meta.items() if k != "data"}):
        raise FigureError(f'figure.json "{where}" holds a string for each language; a figure is in English, so write the English one alone')
    script = folder / "figure.js"
    meta["js"] = joined(folder, meta.get("use"), script.read_text() if script.is_file() else "")
    if not meta["js"] and "table" not in meta:
        raise FigureError(f'{folder} has neither a figure.js to draw with nor a "table" in figure.json')
    meta["folder"] = folder
    meta["draws"] = bool(re.search(r"\bfunction\s+draw\b|\bdraw\s*=", meta["js"]))
    meta["tables"] = "table" in meta or bool(re.search(r"\bfunction\s+table\b|\btable\s*=", meta["js"]))
    if meta.get("paper") is True:
        del meta["paper"]
    for name, needed in (("paper", None), ("slider", "values"), ("play", "seconds"), ("turn", None)):
        held = meta.get(name)
        if held is None or (name == "paper" and held is False):
            continue
        if not isinstance(held, dict) or (needed and not held.get(needed)):
            raise FigureError(f'figure.json "{name}" is {json.dumps(held)}; it needs {{"{needed}": …}}, as SKILL.md writes it' if needed else f'figure.json "{name}" is {json.dumps(held)}; SKILL.md has what it may hold')
    if isinstance((meta.get("slider") or {}).get("values"), dict):
        meta["slider"]["values"] = run_of(meta["slider"]["values"])
    # A layout written here reaches the page as a list of values and stops the drawing with "panels.forEach is not a function".
    values = (meta.get("slider") or {}).get("paper")
    if values is not None and not isinstance(values, list):
        raise FigureError(f'figure.json "slider": "paper" is {json.dumps(values)}; it lists the values print sets side by side, such as [1, 4]. A layout, such as {{"layout": "single"}}, is "paper" at the top of figure.json, beside "slider"')
    if meta.get("web") is False and meta.get("paper") is False:
        raise FigureError('"web": false and "paper": false leave nothing to make')
    if (meta.get("paper") or {}).get("columns", 1) not in (1, 2):
        raise FigureError('"paper": "columns" is 1, or 2 for a figure across both columns of a page')
    meta.setdefault("marks", {})
    return meta


def on_paper(meta: dict) -> bool:
    """A figure is for the web and for paper unless it says "paper": false or "web": false."""
    return meta.get("paper") is not False


def on_web(meta: dict) -> bool:
    return meta.get("web") is not False


def data_uri(path: Path, kind: str) -> str:
    return f"data:{kind};base64,{base64.b64encode(path.read_bytes()).decode()}"


# A card's own stylesheet fills every path of an icon with nothing.
CARD_CSS = ".fgs+.fgs{margin-top:28px}.fgs .play svg path{fill:var(--ink)}.fgs .play:hover svg path{fill:var(--key)}"


def faces(source) -> str:
    """The fonts, each read from where `source` says its file is."""
    return "".join(f'@font-face{{font-family:"{family}";font-style:{style_};font-weight:{weight};src:url("{source(file)}") format("woff2")}}' for family, file, style_, weight in FONTS)


def stylesheet(ground: str | None = None, ink: str | None = None, muted: str | None = None, fonts: str | None = None) -> str:
    """Without a ground a figure stands on white. `fonts`: the @font-face rules, if not the fonts written into the sheet."""
    style = json.loads((SKILL / "style.json").read_text())
    if fonts is None:
        fonts = faces(lambda file: data_uri(SKILL / "fonts" / file, "font/woff2"))
    if ground is None and (ink or muted):
        raise FigureError("--ink and --muted are the text colours of a ground; give --ground with them")
    try:
        on = colour.grounded(style, ground, ink, muted) if ground else ""
    except ValueError as e:
        raise FigureError(str(e)) from e
    return fonts + (SKILL / "kit/kit.css").read_text() + colour.css(style) + on + f".fgs{{--lw:{style['line_multiplier']};--grid:{style['grid_opacity']}}}"


def script() -> str:
    return "".join((SKILL / "kit" / f).read_text() for f in KIT)


@functools.cache
def icon_set() -> dict[str, list]:
    """Every icon a figure may use, by its name: the parts it is drawn with, on a square of 24."""
    return json.loads(gzip.decompress((SKILL / "icons/hugeicons.json.gz").read_bytes()))


def icons_named(word: str) -> list[str]:
    """The icons whose name holds the word, the plainest first."""
    word = re.sub(r"\W|_", "", word).lower()
    plain = lambda name: re.sub(r"\d+$", "", name).lower()
    return sorted((n for n in icon_set() if word in n.lower()), key=lambda n: (plain(n) != word, not n.lower().startswith(word), len(plain(n)), n))


def icons_of(meta: dict) -> dict[str, list]:
    """The figure's own icons, by the names its figure.js calls them."""
    out = {}
    for name, icon in (meta.get("icons") or {}).items():
        if icon not in icon_set():
            near = (icons_named(icon) or difflib.get_close_matches(icon, icon_set(), 5))[:5]
            raise FigureError(f'icons.{name}: there is no icon "{icon}"{"; near it: " + ", ".join(near) if near else ""}. Look for one with: figure.py icons WORD -o sheet.png')
        out[name] = icon_set()[icon]
    return out


def spec_of(meta: dict, *, paper_width: float | None = None, notes: dict | None = None) -> dict:
    """What the page needs to know."""
    paper = paper_width is not None
    folder = meta["folder"]
    images = {}
    for name, file in meta.get("images", {}).items():
        path = folder / file
        if not path.is_file():
            raise FigureError(f"images.{name}: {file} is not in {folder}")
        images[name] = data_uri(path, mimetypes.guess_type(path.name)[0] or "image/png")
    says = meta.get("says") or ""
    spec = {"paper": paper, "width": paper_width, "layout": (meta.get("paper") or {}).get("layout"), "says": says,
            "caption": meta.get("caption") or "", "credits": meta.get("credits") or "", "alt": meta.get("alt") or says,
            "slider": meta.get("slider"), "play": meta.get("play"), "turn": meta.get("turn"), "table": meta.get("table"),
            "tabs": [{"id": t["id"], "label": t.get("label") or t["id"]} for t in meta["tabs"]] if meta.get("tabs") else None,
            "text": meta.get("text"), "data": meta.get("data"), "images": images, "icons": icons_of(meta),
            "marks": {k: (v.get("says") if isinstance(v, dict) else v) or "" for k, v in meta["marks"].items()},
            "drags": "k.drag(" in meta["js"],
            "figure": folder.name, "notes": None if paper else notes, "point": meta.get("point")}
    if spec["slider"] and paper and spec["layout"] != "single" and not spec["slider"].get("paper"):
        raise FigureError('a slider needs "paper": [values] to stand side by side in print, or "paper": {"layout": "single"}')
    if paper and spec["tabs"]:
        # Paper shows one tab; the others are other figures.
        first = (meta.get("paper") or {}).get("tab")
        spec["tabs"].sort(key=lambda t: t["id"] != first)
    return spec


def call(meta: dict, spec: dict, target: str, *more: str) -> str:
    """The JavaScript that mounts one figure on `target`. figure.js keeps its own scope."""
    blob = json.dumps(spec, ensure_ascii=False).replace("</", "<\\/")
    return f"""(async () => {{
{meta["js"]}
return mount({target}, {blob}, {"draw" if meta["draws"] else "null"}, {"table" if meta["tables"] and "table" not in meta else "null"}{"".join(f", {m}" for m in more)});
}})()"""


def room(meta: dict) -> str:
    """The widest the figure stands on the web; the style's own is for one that needs the whole column."""
    return f' style="max-width:{meta["width"]}px"' if meta.get("width") else ""


def page(meta: dict, *, paper_width: float | None = None, notes: dict | None = None, ground: str | None = None) -> str:
    """notes: the annotation layer for a host page that keeps the notes itself, {"saved": envelope or None}. None leaves it out.
    ground: the colour the page stands on, for the web; paper is white."""
    spec = spec_of(meta, paper_width=paper_width, notes=notes)
    if spec["paper"]:
        ground = None
    around = f"html{{background:{ground or '#fff'}}}body{{margin:0;padding:24px}}@media (max-width:560px){{body{{padding:16px}}}}"
    if spec["paper"]:
        around = f"@page{{margin:0}}html,body{{margin:0;padding:0;background:none}}body{{width:{paper_width}px}}"
    root_class = ' class="print"' if spec["paper"] else ""
    return f"""<!doctype html><html lang="en"{root_class}><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(spec["says"])}</title>
<style>{stylesheet(ground)}{around}</style></head>
<body><figure class="fgs"{"" if spec["paper"] else room(meta)} aria-label="{html.escape(spec["alt"])}"></figure>
<script>{script()}
window.ready = {call(meta, spec, 'document.querySelector(".fgs")')};
</script></body></html>
"""


def desk_page(metas: list[dict]) -> str:
    """The page `notes` serves: every figure of a batch under one row of tools. It asks its server for the notes there are."""
    names = [m["folder"].name for m in metas]
    if twice := next((n for n in names if names.count(n) > 1), None):
        raise FigureError(f"two of these folders are called {twice}, and notes name a figure by its folder: rename one")
    several = len(metas) > 1
    figures = "\n".join(f'<section>{f"<h2 class='fgs'{room(m)}>Figure {i}</h2>" if several else ""}<figure class="fgs"{room(m)} aria-label="{html.escape(m.get("alt") or m.get("says") or "")}"></figure></section>' for i, m in enumerate(metas, 1))
    mounts = ",\n".join(call(m, spec_of(m, notes={"desk": i}), f'document.querySelectorAll("figure.fgs")[{i}]', "desk") for i, m in enumerate(metas))
    title = f"{len(metas)} figures to mark up" if several else metas[0].get("says") or names[0]
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)}</title>
<style>{stylesheet()}html{{background:#fff}}body{{margin:0;padding:0 24px 24px}}@media (max-width:560px){{body{{padding:0 16px 16px}}}}</style></head>
<body><div class="fgs desk"><div class="tools"></div></div>
{figures}
<script>{script()}
const desk = openDesk(document.querySelector(".desk .tools"));
window.ready = desk.ready().then(() => Promise.all([
{mounts}]));
</script></body></html>
"""


def mounting(meta: dict, spec: dict) -> str:
    """The statement that draws a figure into its fragment, by the script the fragments share."""
    run = call(meta, spec, "at").replace("return mount(", "return figureStyle.mount(")
    return f'{{ const at = document.getElementById({json.dumps("fig-" + meta["folder"].name)}); {run}; }}'


def fragment(meta: dict, spec: dict) -> str:
    return f'<figure class="fgs" id="fig-{html.escape(meta["folder"].name)}"{room(meta)} aria-label="{html.escape(spec["alt"])}"></figure>\n'


def named(metas: list[dict]):
    seen = set()
    for meta in metas:
        name = meta["folder"].name
        if name in seen:
            raise FigureError(f"two of these folders are called {name}, and a post needs one name for each figure: rename one")
        seen.add(name)
        yield name, meta


def shared_script() -> str:
    return f"(() => {{{script()}\nwindow.figureStyle = {{ mount }};\n}})();\n"


def follows(spec: dict, ground: str | None) -> dict:
    return spec | {"follows": True} if colour.follows(ground) else spec


def embed(metas: list[dict], ground: str | None = None, ink: str | None = None, muted: str | None = None) -> dict[str, str]:
    """Pieces for a post: one shared stylesheet and script, and a fragment for each figure."""
    out = {"figure-style.css": stylesheet(ground, ink, muted), "figure-style.js": shared_script()}
    for name, meta in named(metas):
        spec = follows(spec_of(meta), ground)
        out[f"{name}.html"] = fragment(meta, spec) + f"<script>{mounting(meta, spec)}</script>\n"
    return out


# What an Infinitary card names its ground and its two text colours.
CARD_GROUND = ("var(--bg-2)", "var(--fg-1)", "var(--fg-2)")
# Where no font may be loaded, the nearest the reader's computer has.
OWN_FONTS = '.fgs{--mono:ui-monospace,SFMono-Regular,Menlo,monospace;--serif:Georgia,serif}'


def card(metas: list[dict], out: Path, ground: str | None = None, ink: str | None = None, muted: str | None = None) -> dict[str, str | bytes]:
    """Pieces for an Infinitary card, which loads a script or a font only from a file: card.html is the body to show,
    card-nofonts.html the same for a place that loads no font, and both point at the other files in `out`."""
    if not ground:
        ground, ink, muted = CARD_GROUND[0], ink or CARD_GROUND[1], muted or CARD_GROUND[2]
    files: dict[str, str | bytes] = {"figure-style.js": shared_script()}
    figures, scripts = "", [out / "figure-style.js"]
    for name, meta in named(metas):
        spec = follows(spec_of(meta), ground) | {"card": True}
        files[f"{name}.js"] = mounting(meta, spec) + "\n"
        figures += fragment(meta, spec)
        scripts.append(out / f"{name}.js")
    tail = figures + "".join(f'<script src="{html.escape(str(s))}"></script>\n' for s in scripts)
    for _, file, _, _ in FONTS:
        files[file] = (SKILL / "fonts" / file).read_bytes()
    files["card.html"] = f"<style>{stylesheet(ground, ink, muted, faces(lambda file: out / file))}{CARD_CSS}</style>\n{tail}"
    files["card-nofonts.html"] = f"<style>{stylesheet(ground, ink, muted, '')}{OWN_FONTS}{CARD_CSS}</style>\n{tail}"
    return files
