"""Intent: the owner dragged a figure's handle and words of the figure got selected on the way, and asked for that to stop: for a
handle in the drawing, a scene that turns and the slider under a figure, with the arrow keys and the selecting of words kept.
WebKit, since Chromium already heeds the `user-select: none` that a press puts on the drawing."""

import pytest
from conftest import SKILL, box_of, dragged, replace
from playwright.sync_api import sync_playwright

import figure
from build import load, page

# Every selection the page had since this ran: the drawing drops one at each new value, so the end alone does not show it.
WATCH = """() => { getSelection().removeAllRanges(); window.picked = "";
  document.onselectionchange = () => { window.picked ||= String(getSelection()).trim(); }; }"""


@pytest.fixture(scope="module")
def webkit():
    with sync_playwright() as p:
        browser = p.webkit.launch()
        yield browser
        browser.close()


@pytest.fixture
def shown(webkit):
    pages = []

    def show(folder):
        context = figure.opened(webkit, page(load(folder)), width=800)
        tab, faults = context.__enter__()
        pages.append(context)
        assert faults == []
        return tab

    yield show
    for context in pages:
        context.__exit__(None, None, None)


def settled(tab):
    """Waits for the frame after the hand's last event, in which the figure redraws."""
    tab.evaluate("() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)))")


def pull(tab, x, y, dx, dy) -> str:
    """Presses at a point, takes the hand by `dx, dy` and lets go; returns what got selected on the way."""
    tab.evaluate(WATCH)
    tab.mouse.move(x, y)
    tab.mouse.down()
    for step in range(1, 21):
        tab.mouse.move(x + dx * step / 20, y + dy * step / 20)
    tab.mouse.up()
    # selectionchange is told after the hand's own events.
    settled(tab)
    return tab.evaluate("() => window.picked")


def state(tab, name):
    return tab.evaluate("name => window.fig.state()[name]", name)


def test_pulling_a_handle_across_words_selects_none_and_words_can_still_be_selected(tmp_path, shown):
    folder = dragged(tmp_path)
    replace(folder / "figure.js", "return 100;", 'k.text("under", 40, 85, "words under the rail of the handle"); return 100;')
    tab = shown(folder)
    grip = box_of(tab, "rect.grip.hit")
    assert pull(tab, grip["x"] + grip["width"] / 2, grip["y"] + grip["height"] / 2, 250, 30) == ""
    assert state(tab, "value") > 2
    words = box_of(tab, '.fgs svg.draw [data-key="under"]')
    pull(tab, words["x"] + 1, words["y"] + words["height"] / 2, words["width"] - 2, 0)
    assert tab.evaluate("() => String(getSelection())").startswith("words under")


def test_turning_a_scene_selects_none_and_the_arrow_keys_still_turn_it(shown):
    tab = shown(SKILL / "examples" / "pinhole")
    drawing = box_of(tab, ".fgs svg.draw")
    before = state(tab, "turn")["yaw"]
    # A place of the scene with no word under it.
    assert pull(tab, drawing["x"] + drawing["width"] * 0.7, drawing["y"] + drawing["height"] * 0.72, -640, -250) == ""
    turned = state(tab, "turn")["yaw"]
    assert turned != before
    tab.keyboard.press("ArrowRight")
    tab.wait_for_function("yaw => window.fig.state().turn.yaw !== yaw", arg=turned)


@pytest.mark.parametrize("end, out, way", [(1, 3, -200), (0, -3, 200)], ids=["right end", "left end"])
def test_the_outer_half_of_the_dot_at_an_end_of_the_slider_takes_the_slider(shown, end, out, way):
    tab = shown(SKILL / "examples" / "tokens")
    rail = box_of(tab, ".fgs .rail")
    tab.mouse.click(rail["x"] + 1 + (rail["width"] - 2) * end, rail["y"] + 14)
    at_end = state(tab, "value")
    # Found again: a figure that grew with its value has moved the slider down.
    settled(tab)
    rail = box_of(tab, ".fgs .rail")
    assert pull(tab, rail["x"] + rail["width"] * end + out, rail["y"] + 14, way, -30) == ""
    assert state(tab, "value") != at_end
