"""The palette, from style.json's OKLCH numbers to the CSS a page carries and the hex a LaTeX file can read."""

import math
import re


def linear(lch) -> tuple[float, float, float]:
    lightness, chroma, hue = lch
    a, b = chroma * math.cos(math.radians(hue)), chroma * math.sin(math.radians(hue))
    l_, m, s = (lightness + 0.3963377774 * a + 0.2158037573 * b) ** 3, (lightness - 0.1055613458 * a - 0.0638541728 * b) ** 3, (lightness - 0.0894841775 * a - 1.291485548 * b) ** 3
    return (4.0767416621 * l_ - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l_ + 2.6097574011 * m - 0.3413193965 * s,
            -0.0041960863 * l_ - 0.7034186147 * m + 1.707614701 * s)


def shown(lch) -> list[float]:
    """The same lightness and hue at the most chroma an sRGB screen can show, so no browser clips it its own way."""
    lightness, chroma, hue = lch
    inside = lambda c: all(-5e-4 <= v <= 1.0005 for v in linear((lightness, c, hue)))
    if inside(chroma):
        return [lightness, chroma, hue]
    low, high = 0.0, chroma
    for _ in range(20):
        mid = (low + high) / 2
        low, high = (mid, high) if inside(mid) else (low, mid)
    return [lightness, math.floor(low * 1000) / 1000, hue]


def hexed(lch) -> str:
    gamma = lambda v: 12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055
    return "#" + "".join(f"{round(255 * gamma(min(1, max(0, v)))):02x}" for v in linear(lch))


def contrast(a, b) -> float:
    """WCAG's ratio between two colours."""
    x, y = sorted((luminance(a) + 0.05, luminance(b) + 0.05), reverse=True)
    return x / y


# Machado, Oliveira and Fernandes 2009, severity 1, on linear RGB: no red cones, no green cones.
BLIND = (((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216), (-0.003882, -0.048116, 1.051998)),
         ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413), (-0.011820, 0.042940, 0.968881)))
# Distance in OKLab, times 100, below which two thin lines or small words are taken for each other.
APART = 10


def alike(a: str, b: str) -> bool:
    """Whether a reader, ordinary or red-green blind, takes these two hex colours for one."""
    def seen(hexed_: str, sight) -> tuple:
        lightness, chroma, hue = lch_of(hexed_)
        rgb = linear((lightness, chroma, hue))
        if sight:
            lightness, chroma, hue = lch_of_linear([min(1, max(0, sum(w * v for w, v in zip(row, rgb)))) for row in sight])
        return lightness, chroma * math.cos(math.radians(hue)), chroma * math.sin(math.radians(hue))

    return any(100 * math.dist(seen(a, sight), seen(b, sight)) < APART for sight in (None, *BLIND))


def warm(hue: float) -> bool:
    return 60 < hue < 110


def luminance(lch) -> float:
    return sum(w * min(1, max(0, v)) for w, v in zip((0.2126, 0.7152, 0.0722), linear(shown(lch))))


def is_dark(ground) -> bool:
    """Whether white words stand out on it better than black ones do."""
    return luminance(ground) < 0.179


def apart(lch, least: float, *grounds) -> list[float]:
    """The same colour, darker on a pale ground and lighter on a dark one, only as far as it needs to stand off these.
    A ground near the middle may be out of reach, and then it ends at black or white."""
    lightness, chroma, hue = lch
    step = 0.01 if is_dark(grounds[0]) else -0.01
    while min(contrast((lightness, chroma, hue), g) for g in grounds) < least and 0 < lightness + step < 1.001:
        lightness += step
        # Yellow darkened along one hue turns olive; going toward orange on the way keeps it a yellow.
        hue -= 0.6 if step < 0 and warm(hue) else 0
    return [round(lightness, 3), chroma, round(hue, 1)]


def mixed(a, b, part: float) -> list[float]:
    """What color-mix(in oklab, a part, b) shows."""
    lab = lambda v: (v[0], v[1] * math.cos(math.radians(v[2])), v[1] * math.sin(math.radians(v[2])))
    lightness, x, y = (part * i + (1 - part) * j for i, j in zip(lab(a), lab(b)))
    return [lightness, math.hypot(x, y), math.degrees(math.atan2(y, x)) % 360]


def lch_of(hexed_: str) -> list[float]:
    r, g, b = (v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in (int(hexed_[i : i + 2], 16) / 255 for i in (1, 3, 5)))
    return lch_of_linear((r, g, b))


def lch_of_linear(rgb) -> list[float]:
    r, g, b = rgb
    l, m, s = (math.copysign(abs(v) ** (1 / 3), v) for v in (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b,
               0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b, 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b))
    a, b_ = 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s, 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s
    return [0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s, math.hypot(a, b_), math.degrees(math.atan2(b_, a)) % 360]


def categories(style: dict, ground, dark: bool) -> dict[str, list[float]]:
    """A category has four strengths: itself for fills, -line for thin lines and dots (3:1), -text for words (4.5:1), both with a little for rounding, and -pale."""
    out = {}
    # Off white, the yellow line has to go deeper to be seen, toward the red and green ones, which to a reader without
    # red or green cones are the same hue. Those two go down with it, green a little further so it stays apart from red.
    yellow = next(v for v in style["categories"] if warm(v[2]))
    drop = 0 if dark else apart(yellow, 3.05, [1, 0, 0])[0] - apart(yellow, 3.05, ground)[0]
    for i, lch in enumerate(style["dark"]["categories"] if dark else style["categories"], 1):
        lightness, chroma, hue = lch
        # A dark ground swallows the deep colours and the black one, so there a fill is held to what a line needs.
        out[f"c{i}"] = apart(lch, 3.05, ground) if dark else [lightness, chroma, hue]
        # A yellow needs twice the chroma of the others to be seen as one when it is pale.
        pale = mixed(lch, ground, 0.22) if dark else [0.95, 0.072, hue] if warm(hue) else [0.93, min(chroma, 0.12) * 0.3, hue]
        if dark:
            # On a ground near the middle the tint of a light colour would be too light for the white words on it.
            white = [1, 0, 0]
            while contrast(white, pale) < min(4.6, contrast(white, ground)):
                pale = [pale[0] - 0.01, *pale[1:]]
        elif abs(pale[0] - ground[0]) < 0.035:
            # Still a shade off a ground that is itself nearly as pale.
            pale = [ground[0] - 0.035, *pale[1:]]
        out[f"c{i}-pale"] = pale
        line = apart(lch, 3.05, ground)
        if drop and not warm(hue) and hue % 360 < 200:
            line = [round(min(line[0], lightness - drop * (1 if hue < 90 else 1.2)), 3), *line[1:]]
        out[f"c{i}-line"] = line
        out[f"c{i}-text"] = apart(lch, 4.6, ground, pale)
    # The one colour of a drawing made of greys.
    for part in ("", "-line", "-text", "-pale"):
        out["accent" + part] = out[f"c{style['accent']}{part}"]
    return out


def palette(style: dict) -> dict[str, list[float]]:
    """Every colour variable on white, which is what print and any page not told its ground stand on."""
    out = {name: list(v) for name, v in style["ground"].items()}
    out |= {f"s{i}": list(v) for i, v in enumerate(style["ramp"], 1)}
    out |= categories(style, out["paper"], False)
    # Words lying on the accent: white on a deep one, dark on a pale one.
    out["on-accent"] = max(out["paper"], out["shade"], key=lambda words: contrast(words, out["accent"]))
    return {k: shown(v) for k, v in out.items()}


def css(style: dict, scope: str = ".fgs") -> str:
    """Hex first, for a browser without oklch(); then the numbers style.json is written in."""
    block = lambda write: scope + "{" + "".join(f"--{k}:{write(v)};" for k, v in palette(style).items()) + "}"
    return block(hexed) + "@supports (color:oklch(0 0 0)){" + block(lambda v: f"oklch({v[0]:g} {v[1]:g} {v[2]:g})") + "}"


# A given ground: a colour, or a CSS variable of the page the figure is put into.
GIVEN = re.compile(r"#[0-9a-fA-F]{6}|var\(\s*--[\w-]+\s*(?:,\s*#[0-9a-fA-F]{3,8}\s*)?\)")
# How much of the ink goes into the ground for the greys, faint and muted words. On white they come close to style.json's own.
MIXES = {False: {"s1": 6, "s2": 17, "s3": 35, "s4": 59, "s5": 85, "faint": 13, "muted": 68},
         True: {"s1": 9, "s2": 22, "s3": 42, "s4": 64, "s5": 86, "faint": 14, "muted": 72}}
# What a ground that is only a variable is taken to be at its hardest: a light theme's deepest and a dark theme's palest.
UNKNOWN = {False: [0.94, 0.004, 260], True: [0.36, 0.01, 260]}


def follows(ground: str | None) -> bool:
    """Whether the ground is the host page's own variable, which may change under the figure."""
    return bool(ground) and ground.startswith("var")


def _block(style: dict, ground: str, ink: str | None, muted: str | None, dark: bool) -> str:
    fixed = not follows(ground)
    under = lch_of(ground) if fixed else UNKNOWN[dark]
    own_ink = lch_of(ink) if ink and not follows(ink) else style["dark"]["ink"] if dark else style["ground"]["ink"]
    if fixed and ink is None:
        own_ink = apart(own_ink, 4.6, under)
    colours = categories(style, under, dark)
    on_accent = contrast(under, colours["accent"]) >= contrast(style["ground"]["paper"] if not dark else own_ink, colours["accent"])
    colours["shade"] = style["dark"]["shade"] if dark else style["ground"]["shade"]
    parts = dict(MIXES[dark])
    # Words in the ground's colour lie on s4, so on a light ground that is itself deep it takes more ink.
    while fixed and not dark and parts["s4"] < parts["s5"] and contrast(mixed(own_ink, under, parts["s4"] / 100), under) < 4.52:
        parts["s4"] += 1
    mix = lambda name: f"color-mix(in oklab,var(--ink) {parts[name]}%,var(--paper))"
    greys = {name: mix(name) for name in MIXES[dark] if name != "muted"}
    if muted is None:
        # Words, so it is held to what words need on a ground that is known.
        muted = mix("muted")
        if fixed and contrast(mixed(own_ink, under, MIXES[dark]["muted"] / 100), under) < 4.6:
            muted = hexed(shown(apart(mixed(own_ink, under, MIXES[dark]["muted"] / 100), 4.6, under)))
    fallback = hexed(shown(own_ink))
    names = {"paper": ground if fixed or "," in ground else f"{ground[:-1]},#{'14161c' if dark else 'ffffff'})",
             "ink": fallback if ink is None else ink if "," in ink or not follows(ink) else f"{ink[:-1]},{fallback})",
             "key": "var(--ink)", "muted": muted, **greys,
             **{name: hexed(shown(v)) for name, v in colours.items()},
             "on-accent": "var(--paper)" if on_accent else "var(--ink)" if dark else hexed(shown(style["ground"]["paper"])),
             # What a lit face of a solid goes to: the ground where that is the pale side.
             "lit": "var(--ink)" if dark else "var(--paper)"}
    return f"color-scheme:{'dark' if dark else 'light'};" + "".join(f"--{k}:{v};" for k, v in names.items())


def grounded(style: dict, ground: str, ink: str | None = None, muted: str | None = None) -> str:
    """The CSS that puts figures on a given ground, to follow css(). `ink` and `muted` are the host's text colours.
    A variable's colour is only known in the browser, so both sets are written and the page marks a dark one data-dark."""
    for name, value in (("ground", ground), ("ink", ink), ("muted", muted)):
        if value is None:
            continue
        if not GIVEN.fullmatch(value):
            raise ValueError(f'{name} {value!r}: write a colour such as #fafafa, or a variable of the page such as var(--bg-2)')
        if follows(value) and (used := re.match(r"var\(\s*--([\w-]+)", value)[1]) in (*palette(style), "lit", "lw", "grid", "mono", "serif", "sans", "part"):
            raise ValueError(f"{name} {value!r}: a figure has a --{used} of its own, which would hide the page's; give the page's colour under another name")
    # No margin of the ground's colour: the page around it already has that colour, and a shadow would paint over its edges.
    if follows(ground):
        return f".fgs{{box-shadow:none;{_block(style, ground, ink, muted, False)}}}.fgs[data-dark]{{{_block(style, ground, ink, muted, True)}}}"
    return f".fgs{{box-shadow:none;{_block(style, ground, ink, muted, is_dark(lch_of(ground)))}}}"
