"""Intent: a schematic of real things and of a process in time is drawn with the kit's parts, without writing them anew.

The ask: ready parts (an arm that works out its own joints, code, a strip of stretches to scale whose words are written
only where they fit), script files several figures share, a clear reason where a figure's function takes a part's name,
a slider over time that plays on from where a hand left it, straight arrows that are level, with check saying so where
they nearly are, and a blank check that knows room left empty on purpose."""

import json
import math
import random

import pytest
from hypothesis import given, seed, settings
from hypothesis import strategies as st

import figure
from build import FigureError, load, page, run_of


def folder_of(tmp_path, js: str, **meta):
    (tmp_path / "figure.json").write_text(json.dumps({"says": "s", "caption": "c"} | meta))
    (tmp_path / "figure.js").write_text(js)
    return tmp_path


def faults_of(tab) -> list[str]:
    return tab.evaluate("() => fig.faults()")


# ---- shared files and names


def test_figures_draw_with_the_functions_of_a_shared_file(tmp_path):
    (tmp_path / "shared.js").write_text('function crate(k, x) { k.parcel(`crate:${x}`, x, 100); }\n')
    (tmp_path / "one").mkdir()
    folder = folder_of(tmp_path / "one", "function draw(k) { crate(k, 40); crate(k, 90); return 130; }", use=["../shared.js"])
    with figure.browser() as b, figure.opened(b, page(load(folder)), width=798) as (tab, faults):
        assert tab.evaluate("() => document.querySelectorAll('[data-key$=\":box\"]').length") == 2 and faults == []


@pytest.mark.parametrize("own, shared, use, says", [
    ("function draw(k) { return 100; }", "", ["gone.js"], "gone.js cannot be read"),
    ("function draw(k) { return 100; }", "", "shared.js", "it lists script files"),
    ("function draw(k) { return 100; }\nfunction lane(k) {}", "function lane(k) {}", ["shared.js"], "function lane is declared in shared.js and again in figure.js"),
    ("function draw(k) { return 100; }\nfunction table(k, x, y) {}", "", [], "a function named table is taken for the real table"),
    ("function draw(k) { return 100; }\nconst table = (k, x) => x;", "", [], "a function named table is taken for the real table"),
    ("function draw(k) { return 100; }\nfunction mount(k) {}", "", [], "the page has a mount of its own"),
])
def test_a_name_or_file_that_would_fail_later_is_refused_with_its_reason(tmp_path, own, shared, use, says):
    (tmp_path / "shared.js").write_text(shared)
    with pytest.raises(FigureError, match=says):
        load(folder_of(tmp_path, own, use=use))


def test_the_real_table_function_keeps_its_name(tmp_path):
    folder = folder_of(tmp_path, "function table({ data, tab, t }) { return { cols: [{ label: 'Model' }], rows: [['A']] }; }")
    assert load(folder)["tables"]


# ---- a slider over time


@seed(20261229)
@settings(max_examples=300, deadline=None, database=None)
@given(start=st.integers(-5000, 5000), step=st.integers(1, 500), count=st.integers(1, 1000))
def test_from_to_step_is_every_step_from_the_first_to_the_last_without_float_dirt(start, step, count):
    # Typed in hundredths, each value is one division, which gives the float nearest the decimal a person would write.
    values = run_of({"from": start / 100, "to": (start + count * step) / 100, "step": step / 100})
    assert values == [(start + i * step) / 100 for i in range(count + 1)]


@pytest.mark.parametrize("run", [{"from": 0, "to": 1, "step": 0.3}, {"from": 1, "to": 0, "step": 0.1}, {"from": 0, "to": 1}, {"from": 0, "to": 1, "step": 0}, {"from": 0, "to": 5000, "step": 1}])
def test_a_run_of_values_that_does_not_end_on_its_end_is_refused(run):
    with pytest.raises(FigureError, match="a whole number of steps"):
        run_of(run)


SWEEP = {"slider": {"label": "time", "unit": " s", "digits": 1, "values": {"from": 0, "to": 10, "step": 1}}, "play": {"seconds": 110, "sweep": True}}
TELLS = "function draw(k) { k.text('v', 10, 20, `${k.value}`); k.text('n', 10, 40, k.now.toFixed(2)); return 100; }"


@pytest.mark.parametrize("before", ["before any play", "in mid play", "after a whole play"])
def test_play_goes_on_from_where_a_hand_left_the_slider(tmp_path, before):
    """Every step of the slider, each taken by hand from each of the three states a play can be in."""
    source = page(load(folder_of(tmp_path, TELLS, **SWEEP)))
    with figure.browser() as b, figure.opened(b, source, width=798, moving=True) as (tab, faults):
        button = tab.locator("button.play")
        state = lambda: tab.evaluate("() => { const s = fig.state(); return [s.value, s.playing]; }")
        for hand in range(11):
            if before != "before any play":
                if not state()[1]:
                    button.click()
                tab.clock.run_for(115_000 if before == "after a whole play" else 45_000)
            tab.evaluate("t => { const i = document.querySelector('input[type=range]'); i.value = t; i.dispatchEvent(new Event('input')); }", hand / 10)
            assert state() == [hand, False]
            button.click()
            assert state() == [hand, True]
            # A step lasts ten seconds, so the next one follows and the play has not fallen back.
            tab.clock.run_for(10_100)
            # From the last step play starts over.
            assert state()[0] == (hand + 1 if hand < 10 else 1)
            if state()[1]:
                button.click()
        assert faults == []


def test_a_drawing_moves_between_the_steps_of_a_sweep_and_writes_the_step(tmp_path):
    meta = {"slider": {"label": "time", "values": [0, 10, 20, 30]}, "play": {"seconds": 40, "sweep": True}}
    source = page(load(folder_of(tmp_path, TELLS, **meta)))
    with figure.browser() as b, figure.opened(b, source, width=798, moving=True) as (tab, faults):
        tab.clock.run_for(12_500)
        said = lambda: tab.evaluate("() => ['v', 'n'].map(key => document.querySelector(`[data-key=${key}]`).textContent)")
        value, now = said()
        # 12.5 s of 40 over four steps is a quarter of the way from the second to the third.
        assert value == "10" and float(now) == pytest.approx(12.5, abs=0.1)
        tab.locator("button.play").click()
        # A pause holds the picture where it is; a hand puts it on a step.
        assert float(said()[1]) == pytest.approx(12.5, abs=0.1)
        tab.locator("input[type=range]").press("ArrowRight")
        tab.clock.run_for(100)
        assert said() == ["20", "20.00"] and faults == []


def test_digits_keep_the_number_beside_the_slider_one_width(tmp_path):
    source = page(load(folder_of(tmp_path, TELLS, **SWEEP)))
    with figure.browser() as b, figure.opened(b, source, width=798) as (tab, _):
        tab.evaluate("() => fig.set(2)")
        assert tab.locator("output").text_content() == "2.0 s"


# ---- the parts


VOCABULARY = [["look again", "look"], ["think", "…"], ["grab"], ["load batch 3", "load", "3"], ["waits for the result", "waits", "idle"], ["run the tests", "tests"]]


def test_a_stretch_says_the_longest_of_its_words_that_fits_inside_it_or_none(drawn):
    rng, strips = random.Random(20261229), []
    for _ in range(120):
        ends = [0, *sorted(rng.sample(range(1, 100), rng.randint(1, 5))), 100]
        strips.append({"w": rng.randint(300, 700), "parts": [{"id": f"p{i}", "from": a, "to": z, "words": rng.choice(VOCABULARY)} for i, (a, z) in enumerate(zip(ends, ends[1:]))]})
    tab = drawn(f"const S = {json.dumps(strips)}; S.forEach((s, i) => k.strip(`s${{i}}`, 0, 8 + 24 * i, s.w, s.parts, {{ gap: 2 }})); return 24 * S.length + 8;")
    seen = tab.evaluate("""S => S.map((s, i) => s.parts.map(p => {
        const box = document.querySelector(`[data-key="s${i}:${p.id}"]`).getBBox(), said = document.querySelector(`[data-key="s${i}:${p.id}:said"]`);
        const probe = document.createElementNS('http://www.w3.org/2000/svg', 'text');
        probe.setAttribute('class', 'say'); document.querySelector('.fgs svg.draw').append(probe);
        const widths = p.words.map(w => { probe.textContent = w; return probe.getComputedTextLength(); });
        probe.remove();
        return { words: p.words, widths, room: box.width, said: said?.textContent ?? null, left: said && said.getBBox().x - box.x, right: said && box.x + box.width - said.getBBox().x - said.getBBox().width };
    }))""", strips)
    kinds = set()
    for stretch in (s for strip in seen for s in strip):
        written = None if stretch["said"] is None else stretch["words"].index(stretch["said"])
        kinds.add("none" if written is None else "first" if written == 0 else "shorter")
        if written is not None:
            assert stretch["left"] >= 4 and stretch["right"] >= 4, stretch
        # Every word passed over is too long to stand inside with a margin on both sides.
        for width in stretch["widths"][:written]:
            assert width + 12 > stretch["room"], stretch
    assert kinds == {"none", "first", "shorter"}


def test_code_keeps_its_spaces_and_writes_no_further_than_typed(drawn):
    tab = drawn("k.code('c', 10, 30, ['for p in parcels:', '    grab(p)'], { typed: 0.5, run: 1 }); return 100;")
    lines = tab.evaluate("""() => [0, 1].map(i => { const n = document.querySelector(`[data-key="c:${i}"]`), rest = n.querySelector('tspan');
        return [n.textContent.replaceAll('\\u00a0', ' '), rest ? rest.textContent.replaceAll('\\u00a0', ' ') : '', n.getComputedTextLength()]; })""")
    # 28 letters in the two lines, 14 written: all but the last three of the first line.
    assert [line[:2] for line in lines] == [["for p in parcels:", "ls:"], ["    grab(p)", "    grab(p)"]]
    # In the mono the width is that of the letters, spaces included.
    assert lines[1][2] / lines[0][2] == pytest.approx(11 / 17, rel=0.02)
    assert tab.locator('[data-key="c:run"]').count() == 1


def test_an_arm_says_when_its_hand_is_past_its_reach(drawn):
    # The shoulder stands 17 above the foot and the wrist 22 above the tips, so these tips put the wrist level with the shoulder, 83 and 90 units out.
    tab = drawn("k.arm('near', 100, 200, [183, 205]); k.arm('far', 300, 200, [390, 205]); return 230;")
    assert faults_of(tab) == ["arm far: the hand is 6 units past what the arm reaches; move the arm nearer or give it a larger scale"]


def test_room_left_empty_on_purpose_is_not_asked_to_be_filled(tmp_path):
    bare = "function draw(k) { k.rect('a', 0, 0, 100, 200, { fill: 's2' }); k.rect('b', 500, 0, 100, 200, { fill: 's2' }); return 200; }"
    meta = {"says": "The middle is where it was taken from", "width": 600, "marks": {"a": "one side", "b": "the other"}, "paper": False}
    blank = lambda js: [p for p in figure.check(load(folder_of(tmp_path, js, **meta)), "3.25in") if "is blank" in p]
    assert blank(bare)
    assert blank(bare.replace("return 200;", "k.empty(100, 0, 400, 200); return 200;")) == []


# ---- level arrows


def test_every_straight_arrow_a_few_degrees_off_level_or_upright_is_reported_and_no_other(drawn):
    """Every angle, length and quarter turn of the lists below, to both sides."""
    cases = [(length, angle, quarter, side) for length in (24, 80, 300) for angle in (0, 0.5, 1, 2, 3, 4, 4.9, 5.1, 6, 12, 30, 45) for quarter in range(4) for side in (1, -1)]
    arrows = []
    for i, (length, angle, quarter, side) in enumerate(cases):
        dx, dy = length, side * length * math.tan(math.radians(angle))
        for _ in range(quarter):
            dx, dy = -dy, dx
        x, y = 400 + 2 * i % 7, 400
        arrows.append([f"a{i}", x, y, round(x + dx, 3), round(y + dy, 3)])
    tab = drawn(f"for (const [key, ...ends] of {json.dumps(arrows)}) k.arrow(key, ...ends, {{ kind: key }}); return 800;")
    reported = {f.split(":")[0].removeprefix("arrow ") for f in faults_of(tab)}
    # Under 0.3 units the two ends read as level whatever the angle.
    assert reported == {f"a{i}" for i, (length, angle, _, _) in enumerate(cases) if angle < 5 and length * math.tan(math.radians(angle)) > 0.3}


@pytest.mark.parametrize("ends, nearly", [([60, 103, 140], True), ([60, 100, 140], False), ([62, 140], True), ([60, 140], False), ([100, 140], False), ([40, 75, 180], False)])
def test_arrows_from_one_place_that_nearly_mirror_each_other_are_reported(drawn, ends, nearly):
    """Three routes from one thing whose source stood a little off the middle one: none of them looked straight."""
    tab = drawn(f"{json.dumps(ends)}.forEach((y, i) => k.arrow(`to:${{i}}`, 40, 100, 340, y, {{ kind: 'to' }})); return 250;")
    assert any("mirroring each other" in f for f in faults_of(tab)) is nearly
