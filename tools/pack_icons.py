"""Packs Hugeicons' free set for the skill: uv run tools/pack_icons.py core-free-icons-X.Y.Z.tgz

The package comes from https://registry.npmjs.org/@hugeicons/core-free-icons. Its files are read as text and never run."""

import gzip
import json
import re
import sys
import tarfile
from pathlib import Path

ICONS = Path(__file__).resolve().parent.parent / "skills" / "figure-style" / "icons"
KEPT = {"d", "cx", "cy", "r", "rx", "ry", "x", "y", "width", "height", "transform", "fillRule", "opacity"}


def shape(tag: str, attrs: dict):
    # The drawing is 24 wide, so a thousandth is finer than any print; a path that is only drawn as a line is its "d" alone.
    held = {{"fillRule": "fill-rule"}.get(k, k): re.sub(r"-?\d*\.\d{4,}", lambda n: f"{float(n[0]):.3f}".rstrip("0").rstrip("."), v) for k, v in attrs.items() if k in KEPT}
    if attrs.get("fill", "none") != "none":
        held["fill"] = 1 if "stroke" not in attrs else 2
    return held["d"] if tag == "path" and held.keys() == {"d"} else [tag, held]


def main(package: str) -> None:
    icons = {}
    with tarfile.open(package) as tar:
        for member in tar:
            if name := re.fullmatch(r"package/dist/esm/(\w+)Icon\.js", member.name):
                text = tar.extractfile(member).read().decode()
                parts = [shape(tag, dict(re.findall(r'(\w+): "([^"]*)"', body))) for tag, body in re.findall(r'\["(\w+)", \{(.*?)\}\]', text)]
                assert parts and len(parts) == len(re.findall(r'^\s*\["', text, re.M)), f"{member.name} is written in a way this does not read"
                icons[name[1]] = parts
        version = json.load(tar.extractfile("package/package.json"))["version"]
        licence = tar.extractfile("package/LICENSE.md").read().decode()
    packed = json.dumps(dict(sorted(icons.items())), separators=(",", ":")).encode()
    (ICONS / "hugeicons.json.gz").write_bytes(gzip.compress(packed, 9, mtime=0))
    (ICONS / "LICENSE-Hugeicons.txt").write_text(f"{len(icons)} icons of Hugeicons' free set, Stroke Rounded, from @hugeicons/core-free-icons {version}.\nTheir numbers are rounded to a thousandth of a unit.\n\n{licence}")
    print(len(icons), "icons,", (ICONS / "hugeicons.json.gz").stat().st_size, "bytes")


if __name__ == "__main__":
    main(sys.argv[1])
