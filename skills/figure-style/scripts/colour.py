"""The palette, from style.json's OKLCH numbers to the CSS a page carries and the hex a LaTeX file can read."""

import math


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
    light = lambda lch: sum(w * min(1, max(0, v)) for w, v in zip((0.2126, 0.7152, 0.0722), linear(shown(lch)))) + 0.05
    x, y = sorted((light(a), light(b)), reverse=True)
    return x / y


def warm(hue: float) -> bool:
    return 60 < hue < 110


def darker(lch, least: float, *grounds) -> list[float]:
    """The same colour, darker only as far as it needs to stand off these grounds."""
    lightness, chroma, hue = lch
    while min(contrast((lightness, chroma, hue), g) for g in grounds) < least:
        lightness -= 0.01
        # Yellow darkened along one hue turns olive; going toward orange on the way keeps it a yellow.
        hue -= 0.6 if warm(hue) else 0
    return [round(lightness, 3), chroma, round(hue, 1)]


def palette(style: dict) -> dict[str, list[float]]:
    """Every colour variable. The ground is white, on the web and in print, so there is one set.
    A category has four strengths: itself for fills, -line for thin lines and dots (3:1), -text for words (4.5:1), both with a little for rounding, and -pale."""
    out = {name: list(v) for name, v in style["ground"].items()}
    out |= {f"s{i}": list(v) for i, v in enumerate(style["ramp"], 1)}
    for i, (lightness, chroma, hue) in enumerate(style["categories"], 1):
        out[f"c{i}"] = [lightness, chroma, hue]
        # A yellow needs twice the chroma of the others to be seen as one when it is pale.
        out[f"c{i}-pale"] = [0.95, 0.072, hue] if warm(hue) else [0.93, min(chroma, 0.12) * 0.3, hue]
        out[f"c{i}-line"] = darker((lightness, chroma, hue), 3.05, out["paper"])
        out[f"c{i}-text"] = darker((lightness, chroma, hue), 4.6, out["paper"], out[f"c{i}-pale"])
    # The one colour of a drawing made of greys.
    for part in ("", "-line", "-text", "-pale"):
        out["accent" + part] = out[f"c{style['accent']}{part}"]
    # Words lying on the accent: white on a deep one, dark on a pale one.
    out["on-accent"] = max(out["paper"], out["shade"], key=lambda words: contrast(words, out["accent"]))
    return {k: shown(v) for k, v in out.items()}


def css(style: dict, scope: str = ".fgs") -> str:
    """Hex first, for a browser without oklch(); then the numbers style.json is written in."""
    block = lambda write: scope + "{" + "".join(f"--{k}:{write(v)};" for k, v in palette(style).items()) + "}"
    return block(hexed) + "@supports (color:oklch(0 0 0)){" + block(lambda v: f"oklch({v[0]:g} {v[1]:g} {v[2]:g})") + "}"
