# /// script
# requires-python = ">=3.11"
# dependencies = ["playwright>=1.50", "pypdf>=5"]
# ///
"""figure-style: one figure folder, a web page, a paper PDF or LaTeX table, and a check for all of them.

  uv run figure.py new DIR [--like NAME]   a folder to start from, printed as it is written
  uv run figure.py make DIR [-o OUT]       check, then write everything and one picture of it to look at
  uv run figure.py look DIR "SETTING"...   pictures of the settings you name
  uv run figure.py embed DIR... -o OUT     pieces to put in a blog post; --card for an Infinitary card
                                           make, look, check and embed take --ground, the colour of the page
  uv run figure.py notes DIR... [--wait]   one page of these figures for the owner to mark up
  uv run figure.py icons WORD... [-o PNG]  the icons a figure may use, by a word in their names
"""

import argparse
import base64
import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
import webbrowser
from contextlib import contextmanager
from pathlib import Path

# The skill folder is often a link into a repository; leave nothing behind in it.
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import latex  # noqa: E402
import pdf as pdfrules  # noqa: E402
import rules  # noqa: E402
from build import SKILL, FigureError, card, column_units, desk_page, embed, icon_set, icons_named, load, on_paper, on_web, page, print_units, text_units  # noqa: E402

COLLECT, SHAPE, CLASH = ((Path(__file__).resolve().parent / f).read_text() for f in ("collect.js", "shape.js", "clash.js"))
# NARROW is a post whose own column is narrower than the page here: neither the wide layout's room nor the phone's.
WEB, NARROW, PHONE = 798, 640, 375
# Words run into things at one width and not at the next, so every page width between a small phone's and the widest is read.
WIDTHS = (*range(304, WEB, 8), WEB)


@contextmanager
def browser():
    from playwright.sync_api import Error, sync_playwright

    # The headless shell with a mock keychain never raises a macOS password prompt.
    args = ["--use-mock-keychain", "--password-store=basic"]
    with sync_playwright() as p:
        try:
            b = p.chromium.launch(args=args)
        except Error as e:
            if "Executable doesn't exist" not in str(e):
                raise
            print("Downloading the headless browser once…", file=sys.stderr)
            subprocess.run([sys.executable, "-m", "playwright", "install", "chromium-headless-shell"], check=True, timeout=600)
            b = p.chromium.launch(args=args)
        try:
            yield b
        finally:
            b.close()


@contextmanager
def opened(b, source: str, *, width: int, scale=1, moving=False, touch=False, watch=False):
    """The page, loaded with no network, and every fault it raised on the way. `moving` runs its motion on a clock the caller winds; `watch` remembers the options figure.js gives."""
    context = b.new_context(viewport={"width": width, "height": 900}, reduced_motion="no-preference" if moving else "reduce", device_scale_factor=scale, has_touch=touch)
    context.set_default_timeout(30_000)
    faults = []
    with tempfile.TemporaryDirectory() as tmp:
        file = Path(tmp) / "figure.html"
        file.write_text(source)

        def route(r):
            if r.request.url.startswith(("file:", "data:")):
                r.continue_()
            else:
                faults.append(f"the page asks the network for {r.request.url}")
                r.abort()

        context.route("**/*", route)
        tab = context.new_page()
        if watch:
            tab.add_init_script(path=str(SKILL / "scripts/watch.js"))
        tab.on("pageerror", lambda e: faults.append(f"figure.js: {e.message}"))
        tab.on("console", lambda m: m.type == "error" and faults.append(f"console: {m.text}"))
        if moving:
            tab.clock.install(time=0)
            # An installed clock still runs with the real one until it is paused.
            tab.clock.pause_at(1000)
        try:
            tab.goto(file.as_uri())
            try:
                tab.evaluate("async () => { window.fig = await window.ready }")
                if moving:
                    # A figure starts once the browser tells it that it is seen, in real time and not on this clock; the browser tells observers in the order they were made.
                    tab.evaluate("() => new Promise(seen => new IntersectionObserver(seen).observe(document.documentElement))")
            except Exception as e:
                faults.append(f"figure.js: {str(e).splitlines()[0]}")
            yield tab, faults
        finally:
            context.close()


def print_pdf(b, meta: dict, column: str, out: Path) -> None:
    units = print_units(meta, column)
    with opened(b, page(meta, paper_width=units), width=max(320, int(units) + 1)) as (tab, faults):
        if faults:
            raise FigureError("; ".join(faults))
        height = tab.evaluate("document.querySelector('.fgs svg.draw').getAttribute('height') * 1")
        tab.pdf(path=str(out), width=f"{units}px", height=f"{height + 1}px", print_background=True)


def states(meta: dict) -> list[tuple[str, dict]]:
    """Every setting of a figure worth judging: each tab, the slider's ends, the scene from other sides, moments of its motion."""
    out = [("", {})]
    slider, turn, play = meta.get("slider"), meta.get("turn"), meta.get("play")
    if slider:
        start, marks = slider.get("start", slider["values"][0]), [v for v in slider.get("marks") or [] if v in slider["values"]]
        out += [(f"at {v}", {"value": v}) for v in dict.fromkeys([slider["values"][0], *(marks if len(marks) < 8 else []), slider["values"][-1]]) if v != start]
        out.append(("", {"value": start}))
    for t in (meta.get("tabs") or [])[1:]:
        out.append((f"tab {t['id']}", {"tab": t["id"]}))
    if meta.get("tabs"):
        out.append(("", {"tab": meta["tabs"][0]["id"]}))
    if turn:
        yaw, pitch, low, high = turn.get("yaw", 30), turn.get("pitch", 24), turn.get("min", 8), turn.get("max", 75)
        out += [(f"turned to {y:g}, {p:g}", {"turn": {"yaw": y, "pitch": p}}) for y, p in ((yaw + 80, low), (yaw + 165, pitch), (yaw - 100, high), (yaw, pitch))]
    if play:
        seconds, rest = play["seconds"], play.get("rest", play["seconds"])
        out += [(f"{t:g} s in", {"time": t}) for t in (0, seconds * 0.35, seconds * 0.7)] + [("", {"time": rest})]
    return out


def show(tab, setting: dict) -> None:
    tab.evaluate("s => { if (s.turn) s = { ...s, turn: { ...window.fig.state().turn, ...s.turn } }; window.fig.go(s); }", setting)


def caption_of(meta: dict) -> str:
    """What stands under a figure in print: the sentence, then the caption and the source where the figure has them."""
    says = meta["says"].replace("**", "").strip()
    return " ".join(filter(None, [f"**{says if says.endswith(('.', '?', '!')) else says + '.'}**", meta.get("caption"), meta.get("credits")]))


def tables(tab, meta: dict, name: str, column: str, pictures: Path | None = None) -> tuple[dict[str, str], list[str]]:
    """The LaTeX of each table the page holds, {file name: source}, and what is wrong with it. As LaTeX sets them, they are left in `pictures`."""
    column_in, text_in = column_units(column) / 96, text_units(column) / 96
    own = meta.get("table")
    tabs = [] if own and "tabs" not in own else meta.get("tabs") or []
    out, faults = {}, []
    for t in [t["id"] for t in tabs] or [None]:
        title = f"{name}-{t}" if t else name
        caption = caption_of(meta)
        ask = lambda wide: tab.evaluate("([o, t]) => window.fig.tex(o, t)", [{"caption": caption, "label": title, "wide": wide}, t])
        try:
            source = ask(False)
        except Exception as e:
            faults.append(f"table{f' {t}' if t else ''}: {str(e).splitlines()[0].replace('Page.evaluate: Error: ', '')}")
            continue
        picture = pictures and pictures / f"{title}.png"
        width, wrong = latex.width_of(source, column_in, picture)
        faults += wrong
        if width and width > column_in:
            source = ask(True)
            if picture:
                latex.width_of(source, text_in, picture)
            if width > text_in:
                faults.append(f"table{f' {t}' if t else ''}: {width} in wide in LaTeX, more than a whole page ({text_in:g} in); shorten the heads or drop a column")
        out[f"{title}.tex"] = source
    return out, faults


# What a hand brings up: [what is written and drawn, how it is shaded]. A tint behind words is shade, so filled boxes count only there.
SHOWN = """() => {
  const svg = document.querySelector(".fgs svg.draw"), live = document.querySelector(".fgs .live");
  if (!svg) return ["", ""];
  const all = [...svg.querySelectorAll("*")], seen = all.filter((n) => n.getAttribute("visibility") !== "hidden");
  const drawn = seen.filter((n) => n.tagName === "text" || n.tagName === "image" || (n.matches("path,line,circle,ellipse,polygon,polyline") || (n.tagName === "rect" && n.style.fill === "none")));
  const what = drawn.map((n) => [n.tagName, n.tagName === "text" ? n.textContent : "", ...["d", "x", "y", "x1", "y1", "x2", "y2", "cx", "cy", "width", "height", "points", "href", "transform"].map((a) => n.getAttribute(a))]);
  return [JSON.stringify([live?.textContent ?? "", what]), JSON.stringify(all.map((n) => [n.tagName, n.getAttribute("style"), n.getAttribute("class"), n.getAttribute("opacity"), n.getAttribute("r")]))];
}"""

def check(meta: dict, column: str, ground: str | None = None) -> list[str]:
    style = json.loads((SKILL / "style.json").read_text())
    paper, web = on_paper(meta), on_web(meta)
    found: dict[str, str] = {}

    def note(messages, where):
        for m in messages:
            found.setdefault(m, where)

    note(rules.written(meta), "figure.json")
    drawn_families: set[str] = set()

    def judge(tab, where, on_page=False, turned=False):
        seen = tab.evaluate(COLLECT)
        seen["narrow"] = where.startswith("narrow")
        drawn_families.update(rules.family(r["key"]) for r in seen["records"] if r["key"])
        note(rules.drawn(seen["records"], meta, paper=on_page, style=style, palette=seen["palette"]), where)
        note(rules.pressed(tab.evaluate(CLASH), turned=turned), where)
        note(rules.around(seen, meta), where)
        note(rules.one_picture(tab.evaluate("() => window.fig.pictures()"), seen["records"][0]["canvas"] if seen["records"] else None), where)
        note(tab.evaluate("() => window.fig.faults()"), where)
        if seen["overflow"]:
            note(["the page scrolls sideways"], where)
        return seen

    def sized(tab, where, on_page=False):
        note(rules.shaped(tab.evaluate(SHAPE), tab.evaluate("() => window.fig.charts()"), paper=on_page), where)

    def drew(where, change) -> bool:
        """Whether figure.js could draw the setting; what stopped it is told in one line."""
        try:
            change()
            return True
        except Exception as e:
            note([f"figure.js: {str(e).splitlines()[0].replace('Page.evaluate: Error: ', '')}"], where)
            return False

    def hovered(tab, where, points, turned=False):
        points = points + [{**p, "hit": None, "key": None} for p in tab.evaluate("() => window.fig.tries()")]
        tab.evaluate("() => window.fig.point(null)")
        words, shade = tab.evaluate(SHOWN)
        for point in points:
            here = f"{where}, pointing at {point['hit'] or f'{point['x']:.0f},{point['y']:.0f}'}"
            if drew(here, lambda: tab.evaluate("p => window.fig.point(p)", point)):
                judge(tab, here, turned=turned)
                now = tab.evaluate(SHOWN)
                if now[0] == words and now[1] != shade:
                    note(["pointing only changes how dark things are, which tells the reader nothing new; show a number or a line there, or leave the figure still"], here)
        tab.evaluate("() => window.fig.point(null)")

    given: set[str] = set()
    read: set[str] = set()

    def watched(tab):
        options = tab.evaluate("window.fgsOptions")
        given.update(options["given"])
        read.update(options["read"])

    with browser() as b:
        source = page(meta, notes={"saved": None}, ground=ground)
        for width, device in ((WEB, "web"), (PHONE, "phone")) if web else ():
            with opened(b, source, width=width, watch=True) as (tab, faults):
                note(faults, device)
                if faults:
                    continue
                for i, (name, setting) in enumerate(states(meta)):
                    if setting and not drew(f"{device} {name}".strip(), lambda: show(tab, setting)):
                        continue
                    if setting and not name:
                        continue
                    seen = judge(tab, f"{device} {name}".strip(), turned="turn" in setting)
                    if device == "web" and (i == 0 or "tab" in setting):
                        sized(tab, f"{device} {name}".strip())
                    hovered(tab, f"{device} {name}".strip(), seen["points"] + seen["bare"] if i == 0 else seen["points"][:2], turned="turn" in setting)
                if meta["draws"] and meta["tables"]:
                    tab.evaluate("() => window.fig.go({ view: 'table' })")
                    judge(tab, f"{device}, table")
                    tab.evaluate("() => window.fig.go({ view: 'graph' })")
                if device == "web":
                    tab.set_viewport_size({"width": NARROW, "height": 900})
                    for name, setting in [("", {})] + [s for s in states(meta) if s[0].startswith("tab ")]:
                        if drew(f"narrow {name}".strip(), lambda: show(tab, setting)):
                            judge(tab, f"narrow {name}".strip())
                            sized(tab, f"narrow {name}".strip())
                note(faults, device)
                watched(tab)
        if web:
            note(moves(b, source, meta), "motion")
            if meta["draws"]:
                swept(b, page(meta, ground=ground), meta, note)
        if paper:
            units = print_units(meta, column)
            with opened(b, page(meta, paper_width=units), width=max(320, int(units) + 1), watch=True) as (tab, faults):
                note(faults, "paper")
                if not faults:
                    if meta["draws"]:
                        images = judge(tab, "paper", True)["images"]
                        sized(tab, "paper", True)
                        watched(tab)
                        with tempfile.TemporaryDirectory() as tmp:
                            out = Path(tmp) / "figure.pdf"
                            print_pdf(b, meta, column, out)
                            note(pdfrules.problems(out, units, images), "pdf")
                    if meta["tables"]:
                        note(tables(tab, meta, meta["folder"].name, column)[1], "latex")
    # An option may matter only on the phone or in print, so all of them are read before one is called idle.
    if not any(m.startswith("figure.js:") for m in found):
        note([f'{call}: "{name}" changes nothing; parts.md has the names it takes' for call, name in sorted(o.split(" ", 1) for o in given - read)], "figure.js")
    for name in meta["marks"]:
        if name not in drawn_families:
            print(f"note: mark \"{name}\" is explained but never drawn")
    return folded([f"[{where}] {message}" for message, where in found.items()])


SWEEP = """([settings, clash]) => {
  const read = eval(clash);
  return settings.map((s) => {
    try {
      window.fig.go(s);
      const found = read();
      // With a chart read at each of its places, the x and the values stand clear too.
      for (const p of window.fig.tries()) { window.fig.at(p); found.push(...read()); }
      window.fig.at(null);
      return found;
    } catch { return []; }
  });
}"""


def swept(b, source: str, meta: dict, note) -> None:
    """Words clear of everything at every width and every step of the slider, in every tab."""
    slider, play = meta.get("slider"), meta.get("play")
    values = [{"value": v} for v in slider["values"]] if slider else [{}]
    tabs = [{"tab": t["id"]} for t in meta.get("tabs") or []] or [{}]
    settings = [{**tab, **value} for tab in tabs for value in values]
    # A figure that sweeps its slider has no other moments than the slider's steps.
    if play and not play.get("sweep"):
        settings += [{**tabs[0], **values[0], "time": play["seconds"] * part / 8} for part in range(9)]
    seen = set()
    with opened(b, source, width=WEB) as (tab, faults):
        if faults:
            return
        for width in WIDTHS:
            tab.set_viewport_size({"width": width, "height": 900})
            # A figure narrower than the page stands the same at every width above its own.
            stage = tab.evaluate("document.querySelector('.fgs .stage').clientWidth")
            if stage in seen:
                continue
            seen.add(stage)
            for setting, found in zip(settings, tab.evaluate(SWEEP, [settings, CLASH]), strict=True):
                at = ", ".join(f"{k} {v:g}" if isinstance(v, float) else f"{k} {v}" for k, v in setting.items())
                note(rules.pressed(found, turned=False), f"{width} wide{f', {at}' if at else ''}")


def folded(problems: list[str], shown=3) -> list[str]:
    """One fault on the four hundred pieces of a curved sheet is one thing to mend, so it is told a few times and then counted."""
    alike: dict[str, list[str]] = {}
    for p in problems:
        alike.setdefault(re.sub(r"[-−]?\d+(\.\d+)?", "#", p), []).append(p)
    return [line for same in alike.values() for line in (same if len(same) <= shown + 1 else [*same[:shown], f"… and {len(same) - shown} more like it"])]


def moves(b, source: str, meta: dict) -> list[str]:
    """Runs the figure's real motion on a clock that only goes when told, and reads what a still page cannot show."""
    if not meta["draws"]:
        return []
    picture, out = "() => document.querySelector('.fgs svg.draw').innerHTML", []
    with opened(b, source, width=WEB, moving=True) as (tab, faults):
        if faults:
            return faults
        run = lambda ms: tab.clock.run_for(ms)
        run(1500)
        if meta.get("play"):
            shots = set()
            for part in range(5):
                tab.evaluate("t => window.fig.go({ time: t })", meta["play"]["seconds"] * part / 5)
                # What follows the slider on a spring needs a moment to set off.
                run(100)
                shots.add(tab.evaluate(picture))
            if len(shots) < 3:
                out.append('"play" is set, but the drawing hardly changes with k.time')
            tab.evaluate("t => window.fig.go({ time: t })", meta["play"].get("rest", meta["play"]["seconds"]))
        # Jump between settings, then let every spring come to rest.
        for _, setting in states(meta)[1:]:
            if "time" not in setting:
                show(tab, setting)
                run(120)
                out += [f"while moving, {fault}" for fault in tab.evaluate(COLLECT)["broken"][:2]]
        run(4000)
        before = tab.evaluate("() => window.fig.state().renders")
        run(1000)
        if tab.evaluate("() => window.fig.state().renders") - before > 2:
            out.append("the figure goes on redrawing with nothing left to move: a k.ease target changes on every draw")
        return out + faults


def shot(tab, name: str, selector=".fgs") -> tuple[str, bytes, float]:
    return name, tab.locator(selector).screenshot(), tab.evaluate("s => document.querySelector(s).getBoundingClientRect().width", selector)


def compose(b, shots: list[tuple[str, bytes, float]], size, out: Path) -> None:
    """Pictures side by side under their names. size(name) is how large each is shown."""
    cells = "".join(f'<figure><figcaption>{html.escape(name)}</figcaption><img src="data:image/png;base64,{base64.b64encode(data).decode()}" style="width:{w * size(name):.0f}px"></figure>' for name, data, w in shots)
    tab = b.new_page(viewport={"width": 1240, "height": 400})
    try:
        tab.set_content(f"<style>body{{margin:0;padding:14px;background:#fff;display:flex;flex-wrap:wrap;gap:14px 24px;align-items:flex-start;width:1212px}}figure{{margin:0}}figcaption{{font:12px/1.6 -apple-system,sans-serif;color:#b0006d}}img{{display:block;outline:1px solid #ddd}}</style>{cells}")
        tab.wait_for_function("[...document.images].every(i => i.complete)")
        tab.screenshot(path=str(out), full_page=True)
    finally:
        tab.close()


INK = """() => {
  const im = document.images[0], c = document.createElement("canvas"), g = c.getContext("2d");
  [c.width, c.height] = [im.naturalWidth, im.naturalHeight];
  g.drawImage(im, 0, 0);
  const d = g.getImageData(0, 0, c.width, c.height).data, xs = [], ys = [];
  for (let i = 0; i < d.length; i += 4) if (d[i] < 200) { xs.push((i / 4) % c.width); ys.push(Math.floor(i / 4 / c.width)); }
  const least = (l) => l.reduce((a, v) => Math.min(a, v), 1e9), most = (l) => l.reduce((a, v) => Math.max(a, v), 0);
  return { x: least(xs) - 10, y: least(ys) - 10, width: most(xs) - least(xs) + 20, height: most(ys) - least(ys) + 20 };
}"""


def trimmed(b, file: Path) -> tuple[str, bytes, float]:
    """A page LaTeX set, cut down to what is on it."""
    tab = b.new_page(viewport={"width": 1400, "height": 1600})
    try:
        tab.set_content(f'<style>body{{margin:0}}img{{display:block}}</style><img src="data:image/png;base64,{base64.b64encode(file.read_bytes()).decode()}">')
        tab.wait_for_function("document.images[0].complete")
        box = tab.evaluate(INK)
        return f"in LaTeX, {file.stem}", tab.screenshot(clip=box), box["width"]
    finally:
        tab.close()


def sheet(b, meta: dict, column: str, out: Path, printed: Path, ground: str | None = None) -> None:
    """One picture with every side of the figure, small enough to look at in one go. `printed` holds what LaTeX set."""
    web, shots = page(meta, ground=ground), []

    if on_web(meta):
        with opened(b, web, width=WEB) as (tab, faults):
            if faults:
                raise FigureError("; ".join(faults))
            shots.append(shot(tab, "web"))
            for name, setting in states(meta)[1:]:
                show(tab, setting)
                if name:
                    shots.append(shot(tab, name))
            if meta["draws"] and meta["tables"]:
                tab.evaluate("() => window.fig.go({ view: 'table' })")
                shots.append(shot(tab, "table"))
        with opened(b, web, width=PHONE) as (tab, _):
            shots.append(shot(tab, "phone"))
    if on_paper(meta) and meta["draws"]:
        units = print_units(meta, column)
        with opened(b, page(meta, paper_width=units), width=max(320, int(units) + 1), scale=2) as (tab, _):
            shots.append(shot(tab, "paper"))
    for file in sorted(printed.glob("*.png")):
        shots.append(trimmed(b, file))
    # One setting may be another by a different name, such as the slider's start and the first moment of play.
    seen: dict[bytes, tuple] = {}
    for one in shots:
        seen.setdefault(one[1], one)
    shots = list(seen.values())
    # The first web view and the phone at full size, so their type can be read; the other settings smaller.
    big = {"web": 1.0, "phone": 1.0, "paper": 1.6, "table": 0.8}
    rest = 0.62 if sum(1 for n, *_ in shots if n not in big) < 5 else 0.5
    compose(b, shots, lambda name: big.get(name, 0.8 if name.startswith("in LaTeX") else rest), out)


POINTED = """(id) => {
  const xy = /^(-?[\\d.]+),(-?[\\d.]+)$/.exec(id), sheet = document.querySelector(".fgs .sheet:not([hidden])"), svg = sheet || document.querySelector(".fgs svg.draw");
  if (xy) return { x: +xy[1], y: +xy[2], hit: null, key: null };
  const n = svg.querySelector(`[data-hit="${CSS.escape(id)}"]`) || svg.querySelector(`[data-key="${CSS.escape(id)}"]`);
  if (!n) return [...new Set([...svg.querySelectorAll("[data-hit],[data-key]")].map((e) => e.getAttribute("data-hit") || e.getAttribute("data-key")))];
  const b = n.getBoundingClientRect(), f = svg.getBoundingClientRect();
  return { x: b.x + b.width / 2 - f.x, y: b.y + b.height / 2 - f.y, hit: n.closest("[data-hit]")?.getAttribute("data-hit") ?? null, key: n.closest("[data-key]")?.getAttribute("data-key") ?? null };
}"""


FLAGS = {"phone", "narrow", "table", "paper"}


def look(meta: dict, asked: list[str], out: Path, column: str = "3.25in", ground: str | None = None) -> int:
    """A picture of each setting asked for, such as "value=60 point=time phone"."""
    shots, web, units = [], page(meta, ground=ground), print_units(meta, column)
    with browser() as b:
        for words in asked:
            flags, setting, last = set(), {}, None
            for w in words.split():
                if "=" in w:
                    last, value = w.split("=", 1)
                    setting[last] = value
                elif w in FLAGS or not last:
                    flags.add(w)
                else:
                    # A name may hold spaces: point=Inkling 2 Mini
                    setting[last] += f" {w}"
            wrong = (flags - FLAGS) | (setting.keys() - {"value", "tab", "time", "yaw", "pitch", "point"})
            if wrong:
                raise FigureError(f"{', '.join(sorted(wrong))}: a setting is value=, tab=, time=, yaw=, pitch=, point= (a mark, or x,y), phone, narrow, table or paper")
            tabs = [t["id"] for t in meta.get("tabs") or []]
            if "tab" in setting and setting["tab"] not in tabs:
                raise FigureError(f"no tab is called {setting['tab']}; the tabs are {', '.join(tabs) or 'none'}")
            go = {k: setting[k] if k == "tab" else json.loads(setting[k]) for k in ("value", "tab", "time") if k in setting}
            turn = {k: float(setting[k]) for k in ("yaw", "pitch") if k in setting}
            printed = "paper" in flags or not on_web(meta)
            if printed and not meta["draws"]:
                raise FigureError("a table is printed by LaTeX; look at it on the sheet make writes")
            width = max(320, int(units) + 1) if printed else PHONE if "phone" in flags else NARROW if "narrow" in flags else WEB
            with opened(b, page(meta, paper_width=units) if printed else web, width=width, scale=2 if printed or len(asked) == 1 else 1) as (tab, faults):
                if faults:
                    raise FigureError("; ".join(faults))
                show(tab, {**go, **({"turn": turn} if turn else {}), **({"view": "table"} if "table" in flags else {})})
                if "point" in setting:
                    point = tab.evaluate(POINTED, setting["point"])
                    if isinstance(point, list):
                        raise FigureError(f"nothing is called {setting['point']}; the pointer finds {', '.join(point[:40]) or 'nothing here'}")
                    if tab.locator(".fgs .sheet:not([hidden])").count():
                        tab.locator(f'.fgs .sheet [data-key="{point["key"]}"]').hover()
                    else:
                        tab.evaluate("p => window.fig.point(p)", point)
                shots.append(shot(tab, words or "as it opens"))
        out.parent.mkdir(parents=True, exist_ok=True)
        if len(shots) == 1:
            out.write_bytes(shots[0][1])
        else:
            compose(b, shots, lambda _: 1.0 if len(shots) < 3 else 0.78, out)
    print(out)
    return 0


def make(meta: dict, column: str, folder: Path, ground: str | None = None) -> int:
    """Everything a figure is delivered as, once it passes."""
    problems = check(meta, column, ground)
    for p in problems:
        print(p, flush=True)
    folder.mkdir(parents=True, exist_ok=True)
    name, files = meta["folder"].name, []
    with browser() as b:
        if on_web(meta):
            files.append(folder / f"{name}.html")
            files[-1].write_text(page(meta, ground=ground))
        else:
            # One left from before the figure was only for print would pass for its page.
            (folder / f"{name}.html").unlink(missing_ok=True)
        if on_paper(meta):
            if meta["draws"]:
                files.append(folder / f"{name}.pdf")
                print_pdf(b, meta, column, files[-1])
                with opened(b, page(meta), width=WEB) as (tab, _):
                    caption = tab.evaluate("s => texOf(s)", caption_of(meta))
                files.append(folder / f"{name}-figure.tex")
                env, width = ("figure*", "textwidth") if print_units(meta, column) > column_units(column) else ("figure", "columnwidth")
                files[-1].write_text(f"% Needs \\usepackage{{graphicx}}.\n\\begin{{{env}}}[t]\n\\centering\n\\includegraphics[width=\\{width}]{{{name}.pdf}}\n\\caption{{{caption}}}\n\\label{{fig:{name}}}\n\\end{{{env}}}\n")
        with tempfile.TemporaryDirectory() as tmp:
            if on_paper(meta) and meta["tables"]:
                with opened(b, page(meta), width=WEB) as (tab, _):
                    for file, source in tables(tab, meta, name, column, Path(tmp))[0].items():
                        files.append(folder / file)
                        files[-1].write_text(source)
            files.append(folder / f"{name}-sheet.png")
            sheet(b, meta, column, files[-1], Path(tmp), ground)
    print("\n".join(map(str, files)))
    print(f"{len(problems)} problem(s): fix them and run make again" if problems else f"ok. Now look at {files[-1].name}: does it make its point, and is any label unclear about what it names?")
    return 1 if problems else 0


BLANK = {
    "figure.json": """{
  "says": "",
  "caption": "",
  "marks": {"main": ""},
  "text": {},
  "data": {}
}
""",
    "figure.js": """function draw(k) {
  const h = k.paper ? 150 : 300;
  k.picture("main", 0, 0, k.W, h);
  return h;
}
""",
}


def icons(words: list[str], out: Path | None, most=24) -> int:
    """The names that hold each word, and a sheet of them to choose from by eye."""
    found = {w: icons_named(w)[:most] for w in words}
    for word, names in found.items():
        print(f"{word}: {', '.join(names) or 'none; try another word for the same thing, such as user for a person'}")
    if out and any(found.values()):
        def drawn(name: str) -> str:
            parts = [("path", {"d": p}) if isinstance(p, str) else p for p in icon_set()[name]]
            return "".join(f"<{tag} " + " ".join(f'{k}="{html.escape(str(v))}"' for k, v in {**attrs, "fill": "#222" if attrs.get("fill") else "none", "stroke": "none" if attrs.get("fill") == 1 else "#222"}.items()) + "/>" for tag, attrs in parts)
        cells = "".join(f'<div><svg width="44" height="44" viewBox="0 0 24 24" stroke-width="1.1" stroke-linecap="round" stroke-linejoin="round">{drawn(n)}</svg><p>{n}</p></div>' for n in dict.fromkeys(n for names in found.values() for n in names))
        out.parent.mkdir(parents=True, exist_ok=True)
        with browser() as b:
            tab = b.new_page(viewport={"width": 1000, "height": 100})
            tab.set_content(f"<style>body{{margin:10px;display:flex;flex-wrap:wrap;font:11px/1.4 -apple-system,sans-serif}}div{{width:116px;margin:6px 2px;text-align:center;overflow-wrap:anywhere}}p{{margin:3px 0}}</style>{cells}")
            tab.screenshot(path=out, full_page=True)
        print(out)
    return 0 if all(found.values()) else 1


def start(folder: Path, like: str | None) -> int:
    if folder.exists() and any(folder.iterdir()):
        raise FigureError(f"{folder} already has files in it")
    if like:
        source = SKILL / "examples" / like
        if not source.is_dir():
            raise FigureError(f"no example {like!r}; there are {', '.join(sorted(p.name for p in (SKILL / 'examples').iterdir() if p.is_dir()))}")
        shutil.copytree(source, folder, dirs_exist_ok=True)
    else:
        folder.mkdir(parents=True, exist_ok=True)
        for name, text in BLANK.items():
            (folder / name).write_text(text)
    for file in sorted(folder.iterdir()):
        if file.suffix in (".json", ".js"):
            print(f"--- {file}\n{file.read_text().rstrip()}")
        else:
            print(f"--- {file} ({file.stat().st_size} bytes)")
    return 0


def read_notes(folder: Path) -> dict:
    file = folder / "notes.json"
    if not file.is_file():
        return {"figure": folder.name, "notes": []}
    try:
        saved = json.loads(file.read_text())
        if not isinstance(saved["notes"], list):
            raise TypeError
    except (json.JSONDecodeError, KeyError, TypeError) as e:
        raise FigureError(f"{file} is not a notes file; move it aside to start over") from e
    return saved


def notes(folders: list[Path], args) -> int:
    # Not at the top: it locks files the Unix way, and the other commands run anywhere.
    import desk

    if args.stop:
        print("the page is down; the notes stay in the figures' folders" if desk.close_desk(folders) else "no page of these figures was up")
        return 0
    source = desk_page([load(f) for f in folders])
    for f in folders:
        read_notes(f)
    told, unseen = desk.open_desk(folders, source, private=args.private, stay=args.stay)
    path = f":{told['port']}/{told['secret']}/"
    here = f"http://127.0.0.1{path}"
    link = f"http://{told['host']}{path}" if told["host"] else here
    # On this computer never by the private network's name, which a system proxy may not know.
    shown = not args.no_open and (unseen or not args.wait) and desk.someone_here() and webbrowser.open(here)
    if not args.wait:
        print(link)
        if "job" in told:
            print(f"It stays up after this task or session ends, as the background job {told['job']}.")
        print("Opened on this computer." if shown else "Not opened here: give the owner the link.")
        print(f"It opens on the owner's other devices, through Tailscale; at this computer it is {here}" if told["host"] else "Only this computer can open it" + ("." if args.private else ": Tailscale is not running here."))
        return 0
    print(link, file=sys.stderr, flush=True)
    if not desk.wait(folders, args.timeout):
        print("error: the owner has not pressed send; what they drew so far is in each figure's notes.json", file=sys.stderr)
        return 3
    sent = [json.dumps(read_notes(f), ensure_ascii=False) for f in folders]
    print(sent[0] if len(sent) == 1 else "[" + ",\n".join(sent) + "]")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="figure.py", description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)

    def command(name, help, *, many=False, out=None, paper=False, ground=False):
        c = sub.add_parser(name, help=help)
        c.add_argument("folder", type=Path, nargs="+" if many else None)
        if out:
            c.add_argument("-o", "--out", type=Path, required=out == "required", help=out if " " in out else "where to write")
        if paper:
            c.add_argument("--paper", metavar="WIDTH", default="3.25in", help="column width (default 3.25in)")
        if ground:
            c.add_argument("--ground", metavar="COLOUR", help="the colour of the page the web figure stands on, such as #fafafa (default white)")
        return c

    command("new", "a folder to start from").add_argument("--like", metavar="NAME", help="an example's name; without it, an empty figure")
    command("make", "check, then write the page, the PDF, the LaTeX and one picture of them all", out="optional", paper=True, ground=True)
    command("look", "a picture of each setting you name", out="where to write: a folder, or a name ending in .png", paper=True, ground=True).add_argument("setting", nargs="+", help='such as "value=60 point=time phone", or paper')
    command("check", "report everything that breaks the style, one line each", paper=True, ground=True)
    e = command("embed", "a shared stylesheet and script and one fragment per figure, for a post", many=True, out="required", ground=True)
    e.add_argument("--ink", metavar="COLOUR", help="the page's text colour, with --ground")
    e.add_argument("--muted", metavar="COLOUR", help="the page's quieter text colour, with --ground")
    e.add_argument("--card", action="store_true", help="files an Infinitary card can load, and card.html to show; the ground follows the card unless --ground says otherwise")
    r = command("render", "write only the web page or only the paper PDF", out="optional")
    mode = r.add_mutually_exclusive_group(required=True)
    mode.add_argument("--web", action="store_true")
    mode.add_argument("--paper", metavar="WIDTH", help="column width, such as 3.25in")
    r.add_argument("--notes", action="store_true", help="with the annotation tools, for a web page that hosts the figure and keeps its notes")
    i = sub.add_parser("icons", help="the icons whose names hold a word, for figure.json \"icons\"")
    i.add_argument("word", nargs="+", help="such as user file database")
    i.add_argument("-o", "--out", type=Path, help="also draw them on one sheet, a PNG")
    n = command("notes", "one page of these figures to be marked up; each one's notes land in its DIR/notes.json", many=True)
    act = n.add_mutually_exclusive_group()
    act.add_argument("--wait", action="store_true", help="return when the reader sends the notes, printing them")
    act.add_argument("--stop", action="store_true", help="take the page down; the notes stay")
    n.add_argument("--stay", action="store_true", help="keep the page up after the task or session that made it ends")
    n.add_argument("--timeout", type=float, default=24 * 3600, help="seconds --wait waits (default a day)")
    n.add_argument("--no-open", action="store_true", help="leave this computer's screen alone")
    n.add_argument("--private", action="store_true", help="for this computer only, not the owner's others")
    args = parser.parse_args(argv)
    try:
        if args.command == "new":
            return start(args.folder, args.like)
        if args.command == "icons":
            return icons(args.word, args.out)
        if args.command == "embed":
            metas, out = [load(f.resolve()) for f in args.folder], args.out.resolve()
            files = card(metas, out, args.ground, args.ink, args.muted) if args.card else embed(metas, args.ground, args.ink, args.muted)
            out.mkdir(parents=True, exist_ok=True)
            for name, content in files.items():
                (out / name).write_bytes(content if isinstance(content, bytes) else content.encode())
                print(out / name)
            return 0
        if args.command == "notes":
            return notes([f.resolve() for f in args.folder], args)
        meta = load(args.folder.resolve())
        if args.command == "make":
            return make(meta, args.paper, args.out or Path(f"{meta['folder']}-out"), args.ground)
        if args.command == "look":
            out = args.out or Path(f"{meta['folder']}-out")
            return look(meta, args.setting, out if out.suffix == ".png" else out / f"{meta['folder'].name}-look.png", args.paper, args.ground)
        if args.command == "check":
            problems = check(meta, args.paper, args.ground)
            for p in problems:
                print(p)
            print(f"{len(problems)} problem(s)" if problems else "ok: " + " and ".join(["web, phone, motion"] * on_web(meta) + ["paper"] * on_paper(meta)) + " pass")
            return 1 if problems else 0
        out = args.out or Path(f"{meta['folder'].name}.{'html' if args.web else 'pdf'}")
        out.parent.mkdir(parents=True, exist_ok=True)
        if args.web:
            out.write_text(page(meta, notes={"saved": None} if args.notes else None))
        else:
            with browser() as b:
                print_pdf(b, meta, args.paper, out)
        print(out)
        return 0
    except FigureError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
