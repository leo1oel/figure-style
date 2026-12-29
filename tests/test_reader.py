"""Intent: the owner on what a figure in a post must do: a scene turns with the mouse, a web page may move, and check really
runs the motion."""

import json
import re

import pytest
from conftest import SKILL, STEP, box_of, dragged, source

import figure
from build import FigureError, embed, load, page


@pytest.fixture(scope="module")
def chromium():
    with figure.browser() as b:
        yield b


def turn(tab):
    return tab.evaluate("() => fig.state().turn")


def shape(tab, key):
    return tab.locator(f'svg.draw [data-key="{key}"] path').first.get_attribute("d")


def test_the_mouse_and_the_arrow_keys_turn_a_scene_and_a_button_turns_it_back(chromium):
    with figure.opened(chromium, page(load(source("solids"))), width=798) as (tab, faults):
        home, before = turn(tab), shape(tab, "bracket")
        frame = tab.locator("svg.draw").bounding_box()
        x, y = frame["x"] + frame["width"] / 2, frame["y"] + frame["height"] / 2
        tab.mouse.move(x, y)
        tab.mouse.down()
        tab.mouse.move(x + 120, y + 20, steps=4)
        tab.mouse.up()
        dragged = turn(tab)
        assert dragged["yaw"] - home["yaw"] > 30 and dragged["pitch"] > home["pitch"]
        tab.wait_for_function("d => document.querySelector('svg.draw [data-key=bracket] path').getAttribute('d') !== d", arg=before)
        tab.locator("svg.draw").press("ArrowRight")
        assert turn(tab)["yaw"] == pytest.approx(dragged["yaw"] + 30)
        tab.get_by_role("button", name="Turn back").click()
        assert (turn(tab)["yaw"], turn(tab)["pitch"]) == pytest.approx((home["yaw"], home["pitch"]))
        tab.wait_for_function("d => document.querySelector('svg.draw [data-key=bracket] path').getAttribute('d') === d", arg=before)
        assert faults == []


def playing():
    meta = load(source("solids"))
    meta["play"] = {"seconds": 4}
    return page(meta)


def test_a_figure_that_plays_starts_when_seen_and_a_button_holds_it(chromium):
    with figure.opened(chromium, playing(), width=798, moving=True) as (tab, faults):
        tab.clock.run_for(1000)
        first = tab.evaluate("() => fig.state()")
        tab.clock.run_for(1000)
        second = tab.evaluate("() => fig.state()")
        assert first["playing"] and second["time"] - first["time"] == pytest.approx(1, abs=0.02)
        tab.get_by_role("button", name="Pause").click()
        held = tab.evaluate("() => fig.state().time")
        tab.clock.run_for(1000)
        assert tab.evaluate("() => fig.state().time") == held
        assert faults == []


def test_a_reader_who_asked_for_less_motion_gets_a_still_figure(chromium):
    with figure.opened(chromium, playing(), width=798) as (tab, _):
        tab.wait_for_timeout(300)
        assert tab.evaluate("() => fig.state().playing") is False


def test_a_table_sorts_by_a_column_and_says_how_far_a_cell_is_from_the_best(chromium):
    with figure.opened(chromium, page(load(SKILL / "examples/clip-models") | {"point": "Point at a number"}), width=798) as (tab, faults):
        head = tab.locator("thead tr:last-child th").filter(has_text="ImageNet")
        column = int(head.get_attribute("data-c"))
        # Under each section, as sorting must not carry a model into another group.
        read = lambda: [[float(row.locator(f'[data-c="{column}"] span').first.inner_text()) for row in body.locator("tr[data-r]").all()] for body in tab.locator("tbody").all()]
        given = read()
        assert any(rows != sorted(rows, reverse=True) for rows in given)
        head.get_by_role("button").click()
        assert read() == [sorted(rows, reverse=True) for rows in given]
        best = max(v for rows in given for v in rows)
        worst = tab.locator(f'tbody td[data-c="{column}"]').filter(has_text=re.compile(rf"^{min(v for rows in given for v in rows)}$"))
        worst.hover()
        assert f"{best - min(v for rows in given for v in rows):.1f} behind the best" in tab.locator(".live").inner_text()
        assert faults == []


def test_pointing_at_a_cell_names_its_column_by_the_group_over_it(chromium, tmp_path):
    """Under "Inkling 2 Small" the page said only "score: 29.0", so the reader could not tell whose score it was."""
    columns = [{"label": "Test"}, {"label": "A", "group": "Checkpoint"}, {"label": "score", "group": "Inkling 2 Small", "unit": "%"}]
    (tmp_path / "figure.json").write_text(json.dumps({"says": "s", "caption": "c", "point": "Point at a score", "table": {"cols": columns, "rows": [["CheatBench", 38.8, 29.0]]}}))
    with figure.opened(chromium, page(load(tmp_path)), width=798) as (tab, _):
        tab.locator("tbody td", has_text="29").hover()
        assert tab.locator(".live").inner_text() == "CheatBench, Inkling 2 Small score: 29%."
        tab.locator("tbody th").hover()
        assert tab.locator(".live").inner_text() == "Checkpoint A 38.8, Inkling 2 Small score 29"


@pytest.mark.parametrize("words", [None, "Point at a way to see its steps"], ids=["by default", "where the figure asks"])
def test_words_pop_up_only_where_the_figure_says_what_pointing_brings_up(chromium, words):
    """The owner: a figure that is clear by itself has no words popping up, and no line under it asking to point."""
    meta = load(SKILL / "examples/six-ways") | ({"point": words} if words else {})
    with figure.opened(chromium, page(meta), width=798) as (tab, faults):
        live, height = tab.locator(".live"), lambda: tab.locator(".fgs").bounding_box()["height"]
        shown = lambda: live.inner_text() if live.is_visible() else None
        before = height()
        assert shown() == words
        tab.locator('svg.draw [data-key="mask:word:0"]').hover()
        tab.wait_for_timeout(100)
        assert (shown() != words) == bool(words) and height() == before
        tab.mouse.move(0, 0)
        tab.wait_for_timeout(100)
        assert shown() == words and faults == []


def test_a_slider_writes_a_value_below_nought_with_a_minus_sign(chromium):
    """The slider said "-180" under a drawing that said "−180"."""
    meta = load(source("solids"))
    meta["slider"] = {"label": "gap", "values": [-2, 3], "start": -2, "unit": " cm"}
    with figure.opened(chromium, page(meta), width=798) as (tab, _):
        assert (tab.locator(".bar output").inner_text(), tab.locator(".rail em").all_inner_texts()) == ("−2 cm", ["−2", "3"])


def test_a_handle_in_the_drawing_is_dragged_and_its_slider_stays_for_the_keyboard(chromium, tmp_path):
    """The owner: dragging changes the drawing, or brings up something new."""
    with figure.opened(chromium, page(load(dragged(tmp_path))), width=798) as (tab, faults):
        value = lambda: tab.evaluate("fig.state().value")
        bar, grip = tab.locator(".bar").bounding_box(), tab.locator('svg.draw [data-key="cut:grip"]').bounding_box()
        assert value() == 2 and bar["height"] <= 1
        x, y = grip["x"] + grip["width"] / 2, grip["y"] + grip["height"] / 2
        tab.mouse.move(x, y)
        tab.mouse.down()
        tab.mouse.move(x + 3 * STEP, y, steps=4)
        tab.mouse.up()
        assert value() == 5
        tab.locator("input[type=range]").press("ArrowLeft")
        assert value() == 4 and faults == []


def test_figures_put_in_one_post_share_one_script_and_do_not_disturb_each_other(chromium, tmp_path):
    names = ["clip-models", "pinhole", "compressors", "temperature"]
    for name, text in embed([load(SKILL / "examples" / n) for n in names]).items():
        (tmp_path / name).write_text(text)
    body = "".join(f"<p>words</p>{(tmp_path / f'{n}.html').read_text()}" for n in names)
    post = f'<!doctype html><meta charset="utf-8"><style>{(tmp_path / "figure-style.css").read_text()}</style><script>{(tmp_path / "figure-style.js").read_text()}</script><h1>post</h1>{body}<script>window.ready = Promise.resolve()</script>'
    with figure.opened(chromium, post, width=798) as (tab, faults):
        tab.wait_for_function("() => document.querySelectorAll('.fgs svg.draw path').length > 10 && document.querySelector('#fig-clip-models table')")
        rows = tab.locator("#fig-compressors svg.draw").inner_html()
        slider = tab.locator("#fig-pinhole input[type=range]")
        was = slider.get_attribute("aria-valuetext")
        slider.press("ArrowRight")
        assert slider.get_attribute("aria-valuetext") != was
        assert tab.locator("#fig-compressors svg.draw").inner_html() == rows
        ids = tab.evaluate("() => [...document.querySelectorAll('[id]')].map(n => n.id)")
        assert len(ids) == len(set(ids))
        # In a post too the figure answers the pointer and its words can be selected, as on the page itself.
        name = tab.locator('#fig-compressors [data-key="way:xz:name"]')
        name.hover()
        name.dblclick()
        assert tab.evaluate("getSelection().toString()") == "xz"
        chart = tab.locator("#fig-temperature svg.draw .plot").first
        chart.scroll_into_view_if_needed()
        chart.hover(force=True)
        assert tab.locator("#fig-temperature line.reading").get_attribute("visibility") == "visible" and faults == []


def test_a_figures_words_keep_their_width_on_a_page_that_narrows_its_own_paragraphs(chromium):
    """Eighteen figures put on one page had titles and captions broken at half the drawing's width by the page's rule for paragraphs."""
    parts = embed([load(SKILL / "examples/compressors")])
    widths = []
    for rule in ("", "p{max-width:30ch}"):
        post = f'<!doctype html><meta charset="utf-8"><style>{rule}{parts["figure-style.css"]}</style><script>{parts["figure-style.js"]}</script>{parts["compressors.html"]}<script>window.ready = Promise.resolve()</script>'
        with figure.opened(chromium, post, width=798) as (tab, _):
            tab.locator(".cap").wait_for()
            widths.append([tab.locator(f"#fig-compressors {part}").bounding_box()["width"] for part in (".says", ".cap")])
    assert widths[0] == widths[1]


def test_two_figures_of_one_name_are_refused_for_a_post(tmp_path):
    """Two versions of one figure went into a page, and the second silently took the first one's place."""
    (tmp_path / "pinhole").symlink_to(SKILL / "examples/pinhole")
    with pytest.raises(FigureError, match="two of these folders are called pinhole"):
        embed([load(SKILL / "examples/pinhole"), load(tmp_path / "pinhole")])


def test_a_slider_that_plays_opens_on_its_first_value_and_a_hand_on_it_ends_the_play(chromium):
    """People who drew with the kit saw the play go on under the reader's hand, and a figure open half way."""
    meta = load(source("solids"))
    meta["play"] = {"seconds": 4, "sweep": True}
    with figure.opened(chromium, page(meta), width=798, moving=True) as (tab, faults):
        state = lambda: tab.evaluate("() => { const s = fig.state(); return [s.value, s.playing]; }")
        assert state() == [2, True]
        tab.clock.run_for(3500)
        assert state() == [5, True]
        tab.locator("input[type=range]").press("ArrowLeft")
        assert state() == [4, False]
        tab.clock.run_for(3000)
        assert state() == [4, False] and faults == []


def test_the_mouse_drags_a_slider_that_plays(chromium):
    """The owner asked that figures still change under a drag; on a slider that also plays, the value sprang back under the mouse."""
    meta = load(source("solids"))
    meta["play"] = {"seconds": 4}
    with figure.opened(chromium, page(meta), width=798) as (tab, faults):
        tab.locator(".rail").scroll_into_view_if_needed()
        rail = tab.locator(".rail input").bounding_box()
        y = rail["y"] + rail["height"] / 2
        tab.mouse.move(rail["x"] + rail["width"] * 0.5, y)
        tab.mouse.down()
        tab.mouse.move(rail["x"] + rail["width"] - 1, y, steps=4)
        tab.mouse.up()
        assert tab.evaluate("fig.state().value") == meta["slider"]["values"][-1] and faults == []


def test_pointing_at_a_mark_explains_it_until_the_pointer_leaves(chromium):
    """The owner: a figure has many details. A mark the drawing says nothing about still answers, with its line in "marks"."""
    with figure.opened(chromium, page(load(source("solids"))), width=798) as (tab, _):
        said = lambda: tab.locator(".live").inner_text()
        resting, mark = said(), box_of(tab, 'svg.draw [data-key="bracket"]')
        tab.mouse.move(mark["x"] + mark["width"] / 2, mark["y"] + mark["height"] - 6)
        assert said() == json.loads((source("solids") / "figure.json").read_text())["marks"]["bracket"] != resting
        tab.mouse.move(2, 2)
        assert said() == resting


def test_what_the_drawing_says_of_the_pointer_comes_before_the_explanation(chromium):
    with figure.opened(chromium, page(load(source("temperature"))), width=798) as (tab, _):
        said = lambda: tab.locator(".live").inner_text()
        resting = said()
        x, y = tab.evaluate("""() => { const n = document.querySelector('svg.draw path[data-key^="curve"]'), p = n.getPointAtLength(n.getTotalLength() / 3), m = n.getScreenCTM(); return [p.x + m.e, p.y + m.f]; }""")
        tab.mouse.move(x, y)
        assert re.match(r"At temperature 0\.\d+,", said()) and said() != resting


def test_the_source_of_the_numbers_stands_on_the_page_and_in_the_paper(chromium):
    """People who drew with the kit wrote "credits" and it was shown nowhere."""
    meta = load(source("temperature"))
    with figure.opened(chromium, page(meta), width=798) as (tab, _):
        assert tab.locator(".credits").inner_text() == meta["credits"]
    assert figure.caption_of(meta).endswith(meta["credits"])


@pytest.mark.parametrize("says, title", [("A lower temperature commits", "**A lower temperature commits.**"), ("Does it **really** work?", "**Does it really work?**")])
def test_the_title_of_a_caption_in_print_is_bold_as_a_whole_and_ends_once(says, title):
    assert figure.caption_of({"says": says}) == title


def test_standing_bars_stand_at_their_height_when_first_seen(tmp_path, chromium):
    """The owner: motion is for understanding, not for its own sake, so nothing grows in on arrival."""
    (tmp_path / "figure.json").write_text(json.dumps({"says": "s", "caption": "c"}))
    (tmp_path / "figure.js").write_text("""function draw(k) { return k.bars("b", 0, 0, k.W, { max: 10, h: 100, groups: [{ id: "g", name: "g", bars: [{ id: "a", marks: [{ bar: 8 }] }] }] }).h + 10; }""")
    with figure.opened(chromium, page(load(tmp_path)), width=798, moving=True) as (tab, _):
        assert tab.evaluate("""() => document.querySelector('[data-key="b:g:a:0"]').getBBox().height""") == pytest.approx(80, abs=0.5)


def test_one_table_beside_a_drawing_with_tabs_is_written_once(tmp_path, chromium):
    (tmp_path / "figure.json").write_text(json.dumps({"says": "s", "caption": "c", "tabs": [{"id": "a"}, {"id": "b"}], "table": {"cols": [{"label": "Model"}, {"label": "Score"}], "rows": [["A", 1], ["B", 2]]}}))
    (tmp_path / "figure.js").write_text("function draw(k) { return 20; }")
    meta = load(tmp_path)
    with figure.opened(chromium, page(meta), width=798) as (tab, _):
        assert list(figure.tables(tab, meta, "scores", "3.25in")[0]) == ["scores.tex"]
