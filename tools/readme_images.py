# /// script
# requires-python = ">=3.11"
# dependencies = ["playwright>=1.50", "pypdf>=5"]
# ///
"""Draws the README's pictures from the shipped examples: uv run tools/readme_images.py"""

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL, PICTURES = ROOT / "skills" / "figure-style", ROOT / "docs" / "images"
sys.path.insert(0, str(SKILL / "scripts"))

import figure  # noqa: E402
from build import load, page  # noqa: E402


def shot(tab, out: str) -> None:
    """The figure with a margin of its own page round it, so that its words clear the edge on a dark README."""
    box = tab.locator(".fgs").bounding_box()
    clip = {"x": box["x"] - 20, "y": box["y"] - 20, "width": box["width"] + 40, "height": box["height"] + 40}
    tab.screenshot(path=PICTURES / f"{out}.png", clip=clip, full_page=True)


def marked(tab) -> None:
    """A reader circles one bar's value and writes what they want there."""
    tab.get_by_role("button", name="Circle").click()
    value = tab.locator('.stage > svg [data-key="way:xz:value"]').bounding_box()
    x, y = value["x"] + value["width"] / 2, value["y"] + value["height"] / 2
    # A stroke counts only when it begins on the drawing, so this one starts at its left.
    ring = [(x + 34 * math.cos(math.pi + a / 12 * math.tau), y + 15 * math.sin(math.pi + a / 12 * math.tau)) for a in range(13)]
    tab.mouse.move(*ring[0])
    tab.mouse.down()
    for at in ring[1:]:
        tab.mouse.move(*at)
    tab.mouse.up()
    tab.locator(".pop input").fill("make this one blue")
    tab.keyboard.press("Enter")


def main() -> None:
    PICTURES.mkdir(parents=True, exist_ok=True)
    with figure.browser() as b:
        for name, out in (("temperature", "chart"), ("pinhole", "scene"), ("clip-models", "table"), ("compressors", "notes")):
            source = page(load(SKILL / "examples" / name), notes={"saved": None} if out == "notes" else None)
            with figure.opened(b, source, width=figure.WEB, scale=2) as (tab, faults):
                assert faults == [], faults
                if out == "notes":
                    marked(tab)
                shot(tab, out)
    print("\n".join(f"{p.relative_to(ROOT)}  {p.stat().st_size // 1024} KB" for p in sorted(PICTURES.glob("*.png"))))


if __name__ == "__main__":
    main()
