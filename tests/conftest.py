import json
import shutil
import sys
from contextlib import ExitStack
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parent.parent / "skills" / "figure-style"
sys.path.insert(0, str(SKILL / "scripts"))

import figure
from build import load, page

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def source(name: str) -> Path:
    """A figure of the tests' own, whose drawing stays put while the shipped examples improve, or a shipped example."""
    own = FIXTURES / name
    return own if own.is_dir() else SKILL / "examples" / name


@pytest.fixture
def example(tmp_path):
    """A copy of a figure that a test may break."""

    def copy(name: str) -> Path:
        return Path(shutil.copytree(source(name), tmp_path / name))

    return copy


def replace(path: Path, old: str, new: str) -> None:
    text = path.read_text()
    assert old in text, f"{path.name} no longer has {old!r}"
    path.write_text(text.replace(old, new, 1))


def edit_json(path: Path, change) -> None:
    data = json.loads(path.read_text())
    change(data)
    path.write_text(json.dumps(data, ensure_ascii=False))


@pytest.fixture
def drawn(tmp_path):
    """The page of one figure.js at a width, for as long as the test needs it."""
    with figure.browser() as b, ExitStack() as pages:
        def draw(js, width=798, paper=None, point=None):
            (tmp_path / "figure.json").write_text(json.dumps({"says": "s", "caption": "c"} | ({"point": point} if point else {})))
            (tmp_path / "figure.js").write_text("function draw(k) {" + js + "}")
            tab, faults = pages.enter_context(figure.opened(b, page(load(tmp_path), paper_width=paper), width=width))
            assert faults == []
            return tab

        yield draw


def box_of(tab, selector: str) -> dict:
    """Where an element of the page is, found and measured in one step: a figure replaces its elements on every redraw, and one
    held from before it has no box."""
    return tab.evaluate("s => document.querySelector(s).getBoundingClientRect().toJSON()", selector)


# The width of the drawing that one step of the handle's slider takes.
STEP = 50


def dragged(folder: Path) -> Path:
    """A figure whose reader pulls a line along the drawing, from 0 to 8 kept; it opens at 2."""
    meta = {"says": "Pull the line to keep more", "caption": "A line dragged along eight places.", "width": 560,
            "slider": {"label": "kept", "values": list(range(9)), "start": 2, "handle": True}}
    (folder / "figure.json").write_text(json.dumps(meta))
    (folder / "figure.js").write_text(f"""function draw(k) {{ const x = 40 + k.value * {STEP};
      k.line("rail", 40, 60, {40 + 8 * STEP}, 60); k.grip("cut", x, 60, (px) => (px - 40) / {STEP}, "ew-resize"); return 100; }}""")
    return folder
