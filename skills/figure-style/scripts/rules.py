"""What check holds a figure to. Works on records read off the rendered page, so it sees what a reader sees."""

import itertools
import json
import re

from colour import alike

STROKES = (1.25, 0.9, 0.75, 0.6)
WEB_SIZES = (11, 12.5, 14, 16, 24)
PAPER_SIZES = (9.4, 10.67, 12)
PAPER_MIN_STROKE = 2 / 3  # 0.5 pt
FONTS = ("Fgs Mono", "Fgs Serif")
SHAPES = {"path", "line", "rect", "circle", "ellipse", "polygon", "polyline", "image", "text", "tspan"}
CONTAINERS = {"svg", "g", "defs", "clippath", "lineargradient", "radialgradient", "stop"}
CAPTION_LINES = 3
INSET_SHARE = 1 / 6
WIDE = 1.2  # width over height, at least
LONG = 3  # width over height, at most
PITCH = 1.5  # from one line of a list to the next, over the size of its type
ICONS = 3  # in one figure, at most
BLANK_SHARE, BLANK_SIDE = 0.1, 40  # of the drawing; a thinner strip is only spacing
FRAME_SHARE, FRAME_SIDE = 1 / 3, 24  # of a box with words in it
CONTRAST = 4.5

# A reader who cannot tell the colours, or reads on a phone where things move, cannot follow these.
COLOUR_WORDS = r"\b(?:red|orange|yellow|green|teal|cyan|blue|indigo|purple|violet|pink|gr[ae]y|black|white|brown)\b|\b(?:dark|light|pale)(?:er|est)? (?:line|curve|bar|part|shade|one|dot|region|area|segment)s?\b|\bcolou?red\b"
# "Right" also means correct, so "the right ones" or "to the right answer" points at no side.
SIDE_WORDS = r"\b(?:left|right)[- ]hand\b|\b(?:on|to|at) the (?:left|right)\b(?! (?:answer|one|tool|time|place|way)s?\b)|\b(?:left|right|top|bottom|upper|lower)(?:most)? (?:panel|plot|figure|side|half|column|row|curve|bar)s?\b|\b(?:left(?:most)?|rightmost|top(?:most)?|bottom(?:most)?|upper(?:most)?|lower(?:most)?) ones?\b"

# The owner publishes a redrawn figure as their own drawing; the text around it cites the source. "Redrawn" alone may be the subject, a screen that is redrawn.
DISOWNING = r"\b(?:re-?drawn|re-?plotted|re-?created|reproduced|adapted) (?:from|after|by)\b|\b(?:figure|chart|plot|table|diagram),? (?:is |was )?(?:re-?drawn|re-?plotted)\b|\bnot from the original\b|\bnot (?:the )?original (?:figure|chart|plot|table|diagram)\b"

CHINESE = r"[\u2e80-\u9fff\u3000-\u303f\uff00-\uffef]+"

# What figure.json may hold, by where it stands; the first row is the top. A name nothing reads is a slip that would pass in silence, such as "source" for "credits".
NAMES = {where: names.split() for where, names in {
    "": "says caption credits marks text data images icons alt means slider tabs turn play paper web table width point use",
    "slider": "label values start marks unit digits scale names paper handle",
    "turn": "yaw pitch min max",
    "play": "seconds rest loop sweep",
    "paper": "layout tab columns",
    "tabs": "id label",
    "table": "cols rows note across best tabs",
    "table.cols": "label unit group digits best ranked signed",
}.items()}


def slips(meta: dict) -> list[str]:
    """Names in figure.json that nothing reads."""
    table = meta.get("table") or {}
    places = [("", {k: v for k, v in meta.items() if k not in ("js", "folder", "draws", "tables")})] + [(p, meta[p]) for p in ("slider", "turn", "play", "paper") if isinstance(meta.get(p), dict)]
    places += [("tabs", t) for t in meta.get("tabs") or []]
    for t in [table, *(table.get("tabs") or {}).values()]:
        places += [("table", t)] + [("table.cols", c) for c in t.get("cols") or [] if isinstance(c, dict)]
    return [f'{where + ": " if where else ""}nothing reads "{name}"; it may hold {", ".join(NAMES[where])}' for where, held in places for name in held if name not in NAMES[where]]


def family(key: str) -> str:
    return key.split(":")[0].split("@")[0]


def near(value: float, allowed) -> bool:
    return any(abs(value - a) <= 0.03 for a in allowed)


def pointing(text: str, means=()) -> list[str]:
    """The words in a text that name a thing by its colour or its side. `means` lists those that are the subject itself."""
    plain = re.sub(r"<[^>]+>", "", text)
    return [m[0] for words in (COLOUR_WORDS, SIDE_WORDS) for m in re.finditer(words, plain, re.I) if not any(w.lower() in m[0].lower() for w in means)]


def foreign(text: str) -> list[str]:
    """Words a reader of an English figure cannot read."""
    return [f'"{run}" is Chinese; every word of a figure is English' for run in dict.fromkeys(re.findall(CHINESE, text))]


def disowned(text: str, means=()) -> list[str]:
    """Words that tell the reader a figure was drawn after another one."""
    plain = re.sub(r"<[^>]+>|\*\*", "", text)
    return [f'"{m[0]}" says the figure was drawn after another one; say neither that nor where it is from, the text around it cites' for m in re.finditer(DISOWNING, plain, re.I) if not any(w.lower() in m[0].lower() for w in means)]


def written(meta: dict) -> list[str]:
    """The names in figure.json, the sentence, the caption and every mark's explanation, before anything is drawn."""
    out = slips(meta)
    texts = {name: meta.get(name) or "" for name in ("says", "caption", "credits", "alt")}
    if not texts["says"].strip() or "\n" in texts["says"]:
        out.append('figure.json "says" needs one sentence: what the figure is for')
    for name, mark in meta.get("marks", {}).items():
        texts[f"marks.{name}"] = text = (mark.get("says") if isinstance(mark, dict) else mark) or ""
        if not text.strip():
            out.append(f'mark "{name}" has no explanation: say what it shows, or stop drawing it')
    texts |= {f"text.{k}": v for k, v in (meta.get("text") or {}).items()}
    for where, text in texts.items():
        out += foreign(text) + disowned(text, meta.get("means", ()))
        for word in pointing(text, meta.get("means", ())):
            out.append(f'{where}: "{word}" points by colour or side; call the thing by its name (or list the word in "means" when it is the subject)')
    return out


def one_picture(pictures: list[dict], canvas) -> list[str]:
    """One main picture. Drawings laid over each other are one; anything else is a small inset."""
    if not pictures or not canvas:
        return []
    area = lambda b: max(0, b[2] - b[0]) * max(0, b[3] - b[1])
    whole, out, main = canvas[0] * canvas[1], [], []
    for p in pictures:
        if p["inset"]:
            if area(p["box"]) > whole * INSET_SHARE:
                out.append(f'inset "{p["name"]}" takes {area(p["box"]) / whole:.0%} of the figure; keep it under {INSET_SHARE:.0%}, or say it in the text instead')
            continue
        a = p["box"]
        if not any(area([max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])]) > 0.6 * min(area(a), area(b)) for b in (m["box"] for m in main)):
            main.append(p)
    if len(main) > 1:
        out.append(f"{len(main)} main pictures ({', '.join(p['name'] for p in main)}): keep the one that carries the sentence; put the rest in the text, in a second figure, or in a small inset")
    return out


def crowded(texts: list[tuple[str, list[float], float]]) -> list[str]:
    """Names or numbers of separate things in one column, too close under each other. The lines of one sentence may be closer."""
    columns: dict[tuple, list[float]] = {}
    for key, box, size in texts:
        if not re.search(r":l\d+$|:(?:title|body)\d*$|:.+:\d+$", key):
            columns.setdefault((family(key), round(box[0]), size), []).append(box[1])
    tight: dict[str, tuple[float, float]] = {}
    for (name, _, size), tops in columns.items():
        steps = [b - a for a, b in itertools.pairwise(sorted(tops)) if b - a > size / 2]
        if len(steps) > 1 and (least := min(steps)) < size * PITCH - 0.05:
            tight[name] = min(tight.get(name, (least, size)), (least, size))
    return [f"{name}: its lines of text stand {step:.0f} apart, {step / size:.2f} times the size of the type; give each at least {PITCH}, as k.rows does by itself" for name, (step, size) in tight.items()]


def joined(blocks: list[tuple[str, list[float]]]) -> list[str]:
    """Blocks with round corners that meet: at the join the corners let the page through."""
    out = []
    for (name, a), (other, b) in itertools.combinations(blocks, 2):
        for side, along in ((0, 1), (1, 0)):
            meet = min(abs(a[side + 2] - b[side]), abs(b[side + 2] - a[side])) < 1.2
            if meet and abs(a[along] - b[along]) < 0.6 and abs(a[along + 2] - b[along + 2]) < 0.6:
                out.append(f'{name} and {other} meet with round corners, and the page shows through at the join; give each round: "left", "right", "top", "bottom" or "none", so only the free ends are round')
    return out[:3]


def shaped(shape: dict | None, charts: list[dict], *, paper: bool) -> list[str]:
    """Wider than tall, and no large place where nothing stands. A phone is left out: its page is taller than wide."""
    if not shape:
        return []
    out, area = [], lambda b: (b[2] - b[0]) * (b[3] - b[1])
    width, height = shape["drawing"] if paper else shape["whole"]
    if width < height * WIDE:
        out.append(f"{'the drawing' if paper else 'the figure, from its sentence to its last control,'} is {width:.0f} wide and {height:.0f} tall, {width / height:.2f} to 1; it needs at least {WIDE}: set parts side by side, make the plots lower, or say less in it")
    wide, tall = shape["drawing"]
    if wide > tall * LONG:
        out.append(f"the drawing is {wide:.0f} wide and {tall:.0f} tall, {wide / tall:.2f} to 1; at most {LONG} to 1: {'print it in one column, set parts in rows' if paper else 'give the figure a smaller \"width\" in figure.json, set parts in rows'} or make it taller where that shows more")
    b, whole = shape["blank"], shape["drawing"][0] * shape["drawing"][1]
    if area(b) > whole * BLANK_SHARE and min(b[2] - b[0], b[3] - b[1]) >= BLANK_SIDE:
        out.append(f"{b[2] - b[0]:.0f} by {b[3] - b[1]:.0f} at {b[0]:.0f},{b[1]:.0f} is blank, {area(b) / whole:.0%} of the drawing ({BLANK_SHARE:.0%} at most): close it up, or let the parts beside it take the room")
    for c in charts:
        if c["w"] < c["h"] * WIDE:
            out.append(f"{c['name']}: this chart is {c['w']:.0f} wide and {c['h']:.0f} tall; each chart in a figure is at least {WIDE} times as wide as tall, a small one too: make it lower, or put fewer in a row")
    for c in charts:
        if c["w"] > c["h"] * LONG:
            out.append(f"{c['name']}: this chart is {c['w']:.0f} wide and {c['h']:.0f} tall, {c['w'] / c['h']:.2f} to 1; at most {LONG} to 1: make it narrower or taller")
    equals = [c for c in charts if not c.get("inset")]
    if equals and not paper:
        big, small = max(equals, key=lambda c: c["w"] * c["h"]), min(equals, key=lambda c: c["w"] * c["h"])
        if small["w"] < big["w"] * 0.8 or small["h"] < big["h"] * 0.8:
            out.append(f"{big['name']} is {big['w']:.0f} by {big['h']:.0f} and {small['name']} {small['w']:.0f} by {small['h']:.0f}: charts beside each other have one size, or a reader takes the small one for less; give both the same, or mark one that is only an extra with inset: true")
    for frame in shape["frames"]:
        b, box = frame["blank"], frame["box"]
        if area(b) > area(box) * FRAME_SHARE and min(b[2] - b[0], b[3] - b[1]) >= FRAME_SIDE:
            out.append(f"{frame['key']}: {area(b) / area(box):.0%} of this box is one blank place, {b[2] - b[0]:.0f} by {b[3] - b[1]:.0f}; fit the box to what it holds")
    return out


def pressed(found: list[list], *, turned: bool) -> list[str]:
    """What clash.js found, in words. From another side one label may pass another, so a turned scene only has to keep them on the figure."""
    out = []
    for kind, who, what, *by in found:
        if kind == "edge":
            out.append(f"{who}: text runs {by[0]} units past the {what} edge of the figure")
        elif turned:
            continue
        elif kind == "text":
            out.append(f"{who} and {what}: text overlaps")
        elif kind == "cover":
            out.append(f"{who}: {what} is drawn over it")
        elif kind == "across":
            out.append(f"{who}: it lies across the edge of {what}; move one clear of the other, or give the shape room round the words")
        else:
            grid = ", or draw the axes with grid: false" if re.search(r":g[xy]?-?[0-9.]+$", what) else ""
            out.append(f"{who}: a line of {what} runs through it; move one, or give the text halo: true{grid}")
    return list(dict.fromkeys(out))


def around(seen: dict, meta: dict) -> list[str]:
    """What stands against the text, and the words of the page."""
    out = [f"{b}: a coordinate could not be computed" for b in seen["broken"][:3]] + foreign(seen["text"]) + disowned(seen["text"], meta.get("means", ()))
    out += [f"{text}: contrast {ratio} against what is behind it; needs {CONTRAST if size < 24 else 3}" for text, ratio, size in seen["contrast"] if ratio < (CONTRAST if size < 24 else 3) - 0.05]
    if seen["icons"] > ICONS:
        out.append(f"{seen['icons']} icons: keep the {ICONS} at most that say what no word or drawing beside them says, and let the other things go by their names")
    for w in seen["words"]:
        if w["where"] == "cap" and w["lines"] > CAPTION_LINES and seen.get("narrow"):
            out.append(f"the caption takes {w['lines']} lines in a narrow column; keep {CAPTION_LINES}, and move the rest to the text around the figure")
        if w["where"] == "live":
            out += [f'the sentence under the figure: "{word}" points by colour or side' for word in pointing(w["text"], meta.get("means", ()))]
    return out


def drawn(records: list[dict], meta: dict, *, paper: bool, style: dict, palette: dict) -> list[str]:
    out, keys, sized, blocks = [], set(), [], []
    # "panel" is the heading the kit writes over each size in print.
    marks = {**meta.get("marks", {}), **({"panel": {}} if paper else {})}
    multiplier = style["line_multiplier"]
    strokes = [max(s * multiplier, PAPER_MIN_STROKE) if paper else s * multiplier for s in STROKES]
    sizes = PAPER_SIZES if paper else WEB_SIZES
    fonts = FONTS if paper else (*FONTS, "-apple-system")
    colours = set(palette.values())
    for r in records:
        tag = r["tag"]
        if tag in CONTAINERS or r["clip"]:
            continue
        if tag not in SHAPES:
            out.append(f"<{tag}> is not something a figure draws with; use the kit")
            continue
        if r["hit"]:
            if r["fill"] or r["stroke"]:
                out.append(f"hit area {r['hitId']} shows paint; a hit area is not a mark")
            continue
        key = r["key"]
        name = f"{key}" if key else f"<{tag}> {r['text'] or ''}".strip()
        if not key:
            out.append(f"{name} has no data-key, so nothing says what it shows")
            continue
        mark = marks.get(family(key))
        if mark is None:
            out.append(f'{name}: mark "{family(key)}" is not explained in figure.json marks')
        if not isinstance(mark, dict):
            mark = {}
        if r.get("owner", True) and tag != "tspan":
            if key in keys:
                out.append(f"{name} is used twice; an annotation could not tell the two apart")
            keys.add(key)
        is_text = tag in ("text", "tspan")
        if r.get("corner") and r["fill"]:
            blocks.append((name, r["box"]))
        if r["stretched"] and tag != "image" and (r["stroke"] or is_text):
            out.append(f"{name}: is stretched more one way than the other")
        if r["stroke"] and r["strokeWidth"] > 0 and not near(r["strokeWidth"], strokes):
            out.append(f"{name}: line width {r['strokeWidth']:.2f} is not one of {', '.join(f'{s:.2f}' for s in strokes)}")
        if tag != "image":
            for part, values in (("fill", r.get("fills") or [r["fill"]]), ("stroke", [r["stroke"]])):
                for colour in dict.fromkeys(v for v in values if v):
                    # k.hush pales a palette colour while something else is pointed at.
                    if colour not in colours and not mark.get("data") and not r.get("hushed"):
                        out.append(f'{name}: {part} colour {colour} is not in the palette (a measured colour needs "data": true)')
        if is_text and r["text"]:
            if not near(r["fontSize"], sizes):
                out.append(f"{name}: text size {r['fontSize']:.2f} is not one of {', '.join(map(str, sizes))}")
            if r["font"] not in fonts:
                out.append(f"{name}: font {r['font']} is not one of {', '.join(fonts)}")
            if tag == "text":
                sized.append((name, r["box"], r["fontSize"]))
    return out + crowded(sized) + joined(blocks) + lookalikes(records, palette)


def lookalikes(records: list[dict], palette: dict) -> list[str]:
    """Category colours that a red-green blind reader takes for one another on this ground, where only the colour tells.
    Lightness alone cannot keep all five apart for words, nor for lines on a deep ground, so a dash or a name has to."""
    out, words, lines = [], {}, {}
    hexed = lambda css: "#" + "".join(f"{int(v):02x}" for v in re.findall(r"\d+", css)[:3])
    named = {name for r in records if r.get("names") for name in json.loads(r["names"])}
    for r in records:
        if r["hit"] or r["clip"] or r.get("hushed") or not r["key"]:
            continue
        for n in range(1, 6):
            if r["tag"] in ("text", "tspan") and r["text"] and r["fill"] == palette.get(f"c{n}-text"):
                words.setdefault(n, r["key"])
            # A line or a dot; an arrow's head goes with the line behind it.
            paint = r["fill"] if r["tag"] == "circle" else r["stroke"] if r["tag"] in ("path", "line", "polyline") and not r["fill"] else None
            if paint and paint == palette.get(f"c{n}-line") and not r["key"].split("@")[0].endswith(":head"):
                told = named & {r.get("series"), *r["key"].split("@")[0].split(":")[1:]}
                # One dashed and the other solid already tells them apart, so each look is held on its own.
                if not told:
                    lines.setdefault((r["dashed"], n), r["key"])
    for (a, one), (b, two) in itertools.combinations(sorted(words.items()), 2):
        # Red and green words are left to the rule that a name, a place or a shape says it too: they are words.
        if (a, b) != (2, 3) and alike(hexed(palette[f"c{a}-text"]), hexed(palette[f"c{b}-text"])):
            out.append(f"{one} and {two}: words in c{a} and c{b} look alike to a red-green blind reader; keep one of them in ink (tone \"key\") and let a dot or a line beside it carry the colour")
    for ((dash, a), one), ((other, b), two) in itertools.combinations(sorted(lines.items()), 2):
        if dash == other and a != b and alike(hexed(palette[f"c{a}-line"]), hexed(palette[f"c{b}-line"])):
            out.append(f"{one} and {two}: c{a} and c{b} lines look alike to a red-green blind reader on this ground; name each at its end with k.ends, its id being the last part of the line's key, or make one of them dashed where dashes fit its meaning")
    return out
