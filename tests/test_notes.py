"""Intent: a reader circles a stretch of curve, points an arrow at a table cell
or a point at an axis tick on the real figure and the record names that data; deleting one of ten leaves the other
nine as they were; what is saved reads back the same; the record still points at the same data after the figure is
drawn again; a finger can draw, select and delete. The owner: with several places
circled, they choose which one to delete."""

import json
import os
import re
import signal
import subprocess
import sys
import urllib.request
from contextlib import contextmanager

import pytest
from conftest import SKILL, STEP, dragged, replace

import desk
import figure

CLI = [sys.executable, str(SKILL / "scripts" / "figure.py")]
# The list a page of one figure holds.
NOTES = "desk.pen.figures[0].get().notes"
# Words that would break a page or a file that did not quote them.
WORDS = '把这段标出来 </script> "引号" \\ 🙂'


@pytest.fixture(scope="module")
def chromium():
    with figure.browser() as b:
        yield b


def command(folders, *extra):
    """The real command, its page kept beside the figures instead of in the user's cache."""
    env = {**os.environ, "XDG_CACHE_HOME": str(folders[0].parent / "cache")}
    return subprocess.Popen([*CLI, "notes", *map(str, folders), *extra], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)


def ran(folders, *extra):
    proc = command(folders, *extra)
    out, err = proc.communicate(timeout=30)
    assert proc.returncode == 0, err
    return out


@contextmanager
def notes(*folders):
    """The command waiting, as an agent would run it; yields the process and the address it serves."""
    proc = command(folders, "--wait", "--private", "--no-open", "--timeout", "120")
    try:
        yield proc, proc.stderr.readline().strip()
    finally:
        proc.kill()
        proc.communicate()
        ran(folders, "--stop")


@contextmanager
def reading(chromium, url, *, width=798, touch=False):
    context = chromium.new_context(viewport={"width": width, "height": 1100}, has_touch=touch, reduced_motion="reduce")
    context.set_default_timeout(20_000)
    tab = context.new_page()
    faults = []
    tab.on("pageerror", lambda e: faults.append(e.message))
    tab.on("console", lambda m: m.type == "error" and faults.append(m.text))
    try:
        tab.goto(url)
        tab.evaluate("window.ready")
        yield tab
        assert faults == []
    finally:
        context.close()


def box(tab, selector):
    """Found and measured in one step: the figure replaces its elements on every pointer move."""
    return tab.evaluate("s => document.querySelector(s).getBoundingClientRect().toJSON()", selector)


def centre(tab, key):
    b = box(tab, f'.stage > svg:first-child [data-key="{key}"]')
    return b["x"] + b["width"] / 2, b["y"] + b["height"] / 2


def draw(tab, tool, points, words=""):
    tab.locator(f'button[data-tool="{tool}"]').click()
    tab.mouse.move(*points[0])
    tab.mouse.down()
    for point in points[1:]:
        tab.mouse.move(*point, steps=3)
    tab.mouse.up()
    if words:
        tab.locator(".pop input").fill(words)
    tab.keyboard.press("Enter")


def point(tab, at):
    draw(tab, "point", [at])


def records(tab):
    return tab.evaluate(NOTES)


def saved(folder):
    return json.loads((folder / "notes.json").read_text())


def stretch(tab, lo, hi):
    """A ring hugging the drawn cat curve between two temperatures, placed by the axis's own tick labels."""
    (x1, _), (x3, _) = centre(tab, "plot:x0.01"), centre(tab, "plot:x0.03")
    per_log = (x3 - x1) / (__import__("math").log(3))
    a, b = (x1 + per_log * __import__("math").log(t / 0.01) for t in (lo, hi))
    path = tab.evaluate("""([a, b]) => { const p = document.querySelector('.stage > svg [data-key="curve:0"]'), m = p.getScreenCTM(), out = [];
      for (let s = 0; s <= p.getTotalLength(); s += 1) { const q = p.getPointAtLength(s).matrixTransform(m); if (q.x >= a && q.x <= b) out.push([q.x, q.y]); }
      return out; }""", [a, b])
    step = max(1, len(path) // 8)
    along = path[::step] + [path[-1]]
    return [(x, y - 9) for x, y in along] + [(x, y + 9) for x, y in reversed(along)] + [(along[0][0], along[0][1] - 9)]


def test_circle_arrow_and_point_name_their_data_and_read_back(example, chromium):
    folder = example("temperature")
    with notes(folder) as (proc, url):
        with reading(chromium, url) as tab:
            ring = stretch(tab, 0.02, 0.04)
            draw(tab, "circle", ring, WORDS)
            cell = centre(tab, "table:r1c3")
            draw(tab, "arrow", [(cell[0] - 70, cell[1] + 90), cell], "这一格加粗")
            draw(tab, "point", [centre(tab, "plot:x0.03")], "刻度")
            # Straight after Enter saved the words, one Escape is back to looking.
            tab.keyboard.press("Escape")
            assert tab.locator('button[data-tool="look"]').get_attribute("aria-pressed") == "true"
            circle, arrow, tick = records(tab)

            assert (circle["n"], circle["mark"], circle["say"]) == (1, "circle", WORDS)
            [curve] = circle["on"]
            assert (curve["kind"], curve["series"]) == ("curve", "a photo of a cat")
            assert curve["x"] == pytest.approx([0.02, 0.04], rel=0.04)
            # By hand from the five measured angles: the cat caption takes 80% at 0.02 and 52% at 0.04.
            assert curve["y"] == pytest.approx([0.52, 0.80], abs=0.02)
            assert arrow["on"] == [{"key": "table:r1c3", "kind": "cell", "row": "t2 a photo of a tiger", "column": "τ 0.01", "value": "1.6%"}]
            assert tick["on"] == [{"key": "plot:x0.03", "kind": "tick", "axis": "x", "of": "temperature τ", "value": 0.03}]
            assert all(0 <= v <= 1 for note in records(tab) for xy in note["at"] for v in xy)

            # Pointing inside the ring still reads the figure, with a tool still picked and again after Escape.
            for press in (None, "Escape"):
                if press:
                    tab.keyboard.press(press)
                    assert tab.locator('button[data-tool="look"]').get_attribute("aria-pressed") == "true"
                tab.mouse.move(*centre(tab, "table:r2c1"))
                tab.wait_for_function("document.querySelector('.live').textContent.includes('a photo of a dog')")
                inside = ring[4][0], ring[4][1] + 9
                tab.mouse.move(*inside)
                tab.wait_for_function("document.querySelector('.live').textContent.includes('a photo of a cat')")

            before = records(tab)
            tab.locator(".tools button.done").click()
            tab.wait_for_selector(".status")
        out, err = proc.communicate(timeout=30)
    assert proc.returncode == 0, err
    assert json.loads(out) == saved(folder)
    assert saved(folder)["notes"] == before
    assert (saved(folder)["figure"], saved(folder)["layout"]) == ("temperature", "wide")

    # Opened again, on a phone, the same records are there and sit on the same data.
    with notes(folder) as (proc, url), reading(chromium, url, width=375) as tab:
        assert records(tab) == before
        cell = box(tab, '.stage > svg:first-child [data-key="table:r1c3"]')
        tip = tab.evaluate("""() => { const p = document.querySelector('svg.ink [data-n="2"] path'), n = p.getAttribute('d').split('L')[1].split('M')[0].trim().split(' ').map(Number);
          const m = p.getScreenCTM(); return [n[0] * m.a + m.e, n[1] * m.d + m.f]; }""")
        assert cell["x"] - 3 <= tip[0] <= cell["x"] + cell["width"] + 3 and cell["y"] - 3 <= tip[1] <= cell["y"] + cell["height"] + 3


def test_on_the_notes_page_a_handle_drags_and_the_rest_of_the_drawing_is_marked(tmp_path, chromium):
    """The owner asked for figures that change under a drag, on the page where they circle what to fix."""
    folder = tmp_path / "pulled"
    folder.mkdir()
    with notes(dragged(folder)) as (proc, url):
        with reading(chromium, url) as tab:
            # The figure's own "width" holds on this page too, in a window with room for more.
            assert box(tab, ".stage > svg:first-child")["width"] == pytest.approx(560, abs=1)
            tab.locator('button[data-tool="circle"]').click()
            x, y = centre(tab, "cut:grip")
            tab.mouse.move(x, y)
            tab.mouse.down()
            tab.mouse.move(x + 3 * STEP, y, steps=4)
            tab.mouse.up()
            assert centre(tab, "cut:grip")[0] == pytest.approx(x + 3 * STEP, abs=2) and records(tab) == []
            draw(tab, "circle", [(x - 40, y - 20), (x, y - 20), (x, y + 20), (x - 40, y + 20), (x - 40, y - 20)], "这一段")
            assert [(n["mark"], n["say"]) for n in records(tab)] == [("circle", "这一段")]


def test_a_note_whose_data_was_removed_is_listed_and_not_drawn(example, chromium):
    folder = example("temperature")
    with notes(folder) as (proc, url), reading(chromium, url) as tab:
        point(tab, centre(tab, "plot:x0.03"))
        before = records(tab)
    replace(folder / "figure.js", "xt: [0.003, 0.01, 0.03, 0.1]", "xt: [0.003, 0.01, 0.07, 0.1]")
    with notes(folder) as (proc, url), reading(chromium, url) as tab:
        assert records(tab) == before
        assert "this data is not on the figure now" in tab.locator('.got [data-n="1"]').inner_text()
        assert tab.locator("svg.ink [data-n]").count() == 0
        tab.locator('.got [data-n="1"] button').click()
        assert records(tab) == []


def test_a_ring_round_a_whole_entry_names_its_row_once(example, chromium):
    folder = example("temperature")
    with notes(folder) as (proc, url), reading(chromium, url) as tab:
        index, name = box(tab, '.stage > svg [data-key="table:r4c0"]'), box(tab, '.stage > svg [data-key="table:r4c1"]')
        left, right, y = index["x"] - 6, name["x"] + name["width"] + 6, name["y"] + name["height"] / 2
        draw(tab, "circle", [(left, y - 10), (right, y - 10), (right, y + 10), (left, y + 10), (left, y - 10)])
        assert [(i["row"], i["column"]) for i in records(tab)[0]["on"]] == [("t5 a cup of coffee", "caption")]


def test_an_arrow_beside_a_short_entry_means_that_row(example, chromium):
    folder = example("temperature")
    with notes(folder) as (proc, url), reading(chromium, url) as tab:
        short, long = box(tab, '.stage > svg [data-key="table:r4c1"]'), box(tab, '.stage > svg [data-key="table:r3c1"]')
        tip = (long["x"] + long["width"] + 30, short["y"] + short["height"] / 2)
        draw(tab, "arrow", [(tip[0] + 70, tip[1] - 10), tip])
        [item] = records(tab)[0]["on"]
        assert (item["row"], item["column"]) == ("t5 a cup of coffee", "caption")


def test_deleting_the_fifth_of_ten_leaves_the_rest_and_no_number_comes_back(example, chromium):
    folder = example("temperature")
    with notes(folder) as (proc, url):
        with reading(chromium, url) as tab:
            for i in range(10):
                row, column = divmod(i, 2)
                point(tab, centre(tab, f"table:r{row}c{2 + column}"))
            ten = records(tab)
            assert [r["n"] for r in ten] == list(range(1, 11))
            tab.locator('.got [data-n="5"] button').click()
            rest = [r for r in ten if r["n"] != 5]
            assert records(tab) == rest
            tab.get_by_role("button", name="Restore").click()
            assert records(tab) == ten
            # From the note itself, on the figure: the same delete, and it is the last number this time.
            tab.locator('svg.ink [data-n="10"] .tagarea').click()
            tab.locator(".pop button").click()
            tab.wait_for_function(f"{NOTES}.length === 9")
        with reading(chromium, url) as tab:
            assert records(tab) == ten[:9]
            point(tab, centre(tab, "table:r4c3"))
            assert [r["n"] for r in records(tab)] == [*range(1, 10), 11]
            tab.locator('.got [data-n="3"]').click()
            tab.locator(".pop input").fill("改过的话")
            tab.keyboard.press("Enter")
            tab.wait_for_function(f"{NOTES}[2].say === '改过的话'")
            now = records(tab)
            assert [r for r in now if r["n"] != 3] == [r for r in [*ten[:9], now[-1]] if r["n"] != 3]


def test_a_note_follows_its_data_when_the_figure_is_drawn_again(example, chromium):
    folder = example("temperature")
    with notes(folder) as (proc, url), reading(chromium, url) as tab:
        point(tab, centre(tab, "table:r1c3"))
        before = records(tab)
    # The agent's edit: the table moves below the plot, and every cell with it.
    replace(folder / "figure.js", "const wide = !k.paper && k.W >= 560;", "const wide = false;")
    with notes(folder) as (proc, url), reading(chromium, url) as tab:
        assert records(tab) == before
        cell = box(tab, '.stage > svg:first-child [data-key="table:r1c3"]')
        dot = box(tab, 'svg.ink [data-n="1"] .dot')
        assert cell["x"] <= dot["x"] + dot["width"] / 2 <= cell["x"] + cell["width"]
        assert cell["y"] <= dot["y"] + dot["height"] / 2 <= cell["y"] + cell["height"]


def test_a_note_on_one_slider_setting_waits_for_that_setting(example, chromium):
    folder = example("tokens")
    with notes(folder) as (proc, url), reading(chromium, url) as tab:
        point(tab, centre(tab, "token:200"))
        [note] = records(tab)
        assert note["on"] == [{"key": "token:200", "kind": "square", "index": 200, "of": 256}]
        assert note["value"] == 448
        tab.locator("input[type=range]").press("ArrowLeft")
        tab.wait_for_function("!document.querySelector('svg.ink [data-n]')")
        assert "drawn at 448 px" in tab.locator(".got").inner_text()
        tab.locator('.got [data-n="1"]').click()
        tab.wait_for_selector('svg.ink [data-n="1"]')
        assert tab.locator(".bar output").inner_text() == "448 px"


def test_a_finger_circles_selects_and_deletes(example, chromium):
    folder = example("temperature")
    with notes(folder) as (proc, url), reading(chromium, url, width=375, touch=True) as tab:
        session = tab.context.new_cdp_session(tab)

        def finger(points):
            session.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [dict(zip("xy", points[0]))]})
            for p in points[1:]:
                session.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [dict(zip("xy", p))]})
            session.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})

        tab.locator('button[data-tool="circle"]').tap()
        for key in ("table:r0c3", "table:r3c3"):
            x, y = centre(tab, key)
            finger([(x - 24, y), (x - 12, y - 10), (x + 12, y - 10), (x + 24, y), (x + 12, y + 10), (x - 12, y + 10), (x - 24, y)])
            tab.wait_for_selector(".pop:not([hidden])")
        # The second ring was drawn with the first one's box still open; a tap only puts the box away.
        tab.touchscreen.tap(*centre(tab, "table:r4c1"))
        assert tab.locator(".pop").is_hidden()
        first, second = records(tab)
        assert [r["on"][0]["value"] for r in (first, second)] == ["98%", "0.2%"]
        tab.locator('button[data-tool="look"]').tap()
        tab.locator('svg.ink [data-n="1"] .tagarea').tap()
        tab.locator(".pop button").tap()
        tab.wait_for_function(f"{NOTES}.length === 1")
        assert records(tab) == [second]


def test_without_wait_the_command_returns_and_nothing_sent_is_lost(example, chromium):
    """Intent: an agent is never stuck waiting for notes: the page takes notes while no command runs, and a later --wait has them at once."""
    folder = example("temperature")
    url = ran([folder], "--private", "--no-open").splitlines()[0]
    try:
        with reading(chromium, url) as tab:
            point(tab, centre(tab, "table:r0c2"))
            before = records(tab)
            tab.locator(".tools button.done").click()
            tab.wait_for_function("document.querySelector('.status').textContent.includes('tell it you are done')")
        assert saved(folder)["notes"] == before
        assert json.loads(ran([folder], "--wait", "--private", "--no-open", "--timeout", "0")) == saved(folder)
    finally:
        ran([folder], "--stop")


def on_figure(tab, i, key):
    b = tab.evaluate("([i, k]) => { const n = document.querySelectorAll('figure.fgs')[i].querySelector(`.stage > svg.draw [data-key=\"${k}\"]`); n.scrollIntoView({ block: 'center' }); return n.getBoundingClientRect().toJSON(); }", [i, key])
    return b["x"] + b["width"] / 2, b["y"] + b["height"] / 2


def ring(at, rx=30, ry=9):
    x, y = at
    return [(x + rx * a, y + ry * b) for a, b in ((-1, 0), (-0.7, -0.7), (0, -1), (0.7, -0.7), (1, 0), (0.7, 0.7), (0, 1), (-0.7, 0.7), (-1, 0))]


def test_a_batch_is_one_page_and_each_figure_keeps_its_own_notes(example, chromium):
    """Intent: one link is enough to mark up every figure made. One tool picked once draws on every figure, one press sends
    them all, and each figure's file holds what was drawn on it."""
    # The first has a photo to load and the second has none, so they are not ready in the order they stand in.
    folders = [example("temperature"), example("compressors")]
    with notes(*folders) as (proc, url):
        with reading(chromium, url) as tab:
            tab.locator('button[data-tool="circle"]').click()
            for i, key, words in ((0, "table:r1c3", "第一张图"), (1, "way:gzip:value", "第二张图")):
                around = ring(on_figure(tab, i, key))
                tab.mouse.move(*around[0])
                tab.mouse.down()
                for at in around[1:]:
                    tab.mouse.move(*at, steps=3)
                tab.mouse.up()
                tab.locator(".pop:not([hidden]) input").fill(words)
                tab.keyboard.press("Enter")
            tab.locator(".tools button.done").click()
            tab.wait_for_function("document.querySelector('.status').textContent === 'Sent'")
        out, err = proc.communicate(timeout=30)
        assert proc.returncode == 0, err
        first, second = json.loads(out)
        assert [first, second] == [saved(f) for f in folders]
        assert [(s["figure"], [(n["say"], [o["key"] for o in n["on"]]) for n in s["notes"]]) for s in (first, second)] == [
            ("temperature", [("第一张图", ["table:r1c3"])]), ("compressors", [("第二张图", ["way:gzip:value"])])]
        # Opened again, each note is back on its own figure.
        with reading(chromium, url) as tab:
            assert [f.locator(".got q").all_inner_texts() for f in tab.locator("figure.fgs").all()] == [["第一张图"], ["第二张图"]]


def test_after_a_redraw_the_open_page_shows_it_at_the_same_address(example, chromium):
    """Intent: the owner marks up, the agent redraws, the owner looks again: no new link to open, no old figure to mark by mistake."""
    folder = example("temperature")
    with notes(folder) as (_, url), reading(chromium, url) as tab:
        point(tab, centre(tab, "table:r1c3"))
        tab.wait_for_function("document.querySelectorAll('.got [data-n]').length === 1")
        replace(folder / "figure.json", "A lower temperature makes CLIP commit to one caption", "Redrawn")
        assert ran([folder], "--private", "--no-open").splitlines()[0] == url
        with tab.expect_navigation():
            tab.evaluate("dispatchEvent(new Event('focus'))")
        tab.evaluate("window.ready")
        assert tab.locator(".says").inner_text() == "Redrawn"
        assert [n["on"][0]["key"] for n in records(tab)] == ["table:r1c3"]
        # The round is over: the agent clears the notes, and an open page does not bring them back.
        (folder / "notes.json").unlink()
        tab.evaluate("dispatchEvent(new Event('focus'))")
        tab.wait_for_function(f"{NOTES}.length === 0")


def test_a_computer_slow_to_look_up_its_own_name_still_gets_its_page(example, tmp_path, monkeypatch):
    # Every Python started with this folder on its path waits longer for the name of an address than the command may take, as
    # where the reverse lookup of 127.0.0.1 goes unanswered.
    (tmp_path / "sitecustomize.py").write_text(
        "import socket, time\nreal = socket.gethostbyaddr\nsocket.gethostbyaddr = lambda ip: time.sleep(40) or real(ip)\n")
    monkeypatch.setenv("PYTHONPATH", str(tmp_path))
    folder = example("temperature")
    link = ran([folder], "--private", "--no-open").splitlines()[0]
    try:
        with urllib.request.urlopen(link, timeout=10) as reply:
            assert reply.status == 200
    finally:
        ran([folder], "--stop")


def test_the_link_stays_the_same_when_its_server_has_died(example):
    """Intent: the owner keeps the link; after the computer restarts, running notes again brings the page back at it."""
    folder = example("temperature")
    url = ran([folder], "--private", "--no-open").splitlines()[0]
    try:
        told = next((folder.parent / "cache").rglob("desk.json"))
        os.kill(json.loads(told.read_text())["pid"], signal.SIGKILL)
        assert ran([folder], "--private", "--no-open").splitlines()[0] == url
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(url) as page:
            assert "openDesk" in page.read().decode()
    finally:
        ran([folder], "--stop")


@pytest.mark.parametrize("someone", [True, False])
def test_the_page_opens_by_itself_only_where_someone_would_see_it(example, monkeypatch, capsys, someone):
    """Intent: the link is opened for the owner; on a computer nobody is at, a window only gets in the way of what runs there."""
    folder, opened = example("temperature"), []
    monkeypatch.setenv("XDG_CACHE_HOME", str(folder.parent / "cache"))
    monkeypatch.setattr(desk, "someone_here", lambda: someone)
    monkeypatch.setattr(figure.webbrowser, "open", lambda url: opened.append(url) or True)
    try:
        assert figure.main(["notes", str(folder), "--private"]) == 0
        link = capsys.readouterr().out.splitlines()[0]
        assert re.fullmatch(r"http://127\.0\.0\.1:\d+/[\w-]{22}/", link)
        assert opened == ([link] if someone else [])
    finally:
        figure.main(["notes", str(folder), "--stop"])


def test_a_host_page_hears_each_note_and_can_put_them_back(example, chromium, tmp_path):
    """Intent: the blog's draft preview frames a figure and keeps its notes itself, through the messages notes.md gives."""
    folder = example("temperature")
    assert figure.main(["render", "--web", "--notes", str(folder), "-o", str(tmp_path / "framed.html")]) == 0
    (tmp_path / "host.html").write_text("""<iframe src="framed.html" style="width:798px;height:700px;border:0"></iframe>
<script>const heard = []; addEventListener("message", (e) => heard.push(e.data)); const put = (value) => frames[0].postMessage({ type: "figure-notes-load", value }, "*");</script>""")
    tab = chromium.new_page(viewport={"width": 900, "height": 800})
    try:
        tab.goto((tmp_path / "host.html").as_uri())
        inside = tab.frame_locator("iframe")
        inside.locator(".tools button[data-tool=point]").click()
        inside.locator('.stage > svg.draw [data-key="table:r1c3"]').click(force=True)
        inside.locator(".pop input").fill("这一格")
        tab.wait_for_function("heard.at(-1)?.value.notes[0].say === '这一格'")
        last = tab.evaluate("heard.at(-1)")
        assert (last["type"], last["value"]["figure"], last["value"]["notes"][0]["on"][0]["key"]) == ("figure-notes", "temperature", "table:r1c3")
        tab.evaluate("put(null)")
        inside.locator(".got .none").wait_for()
        tab.evaluate("v => put(v)", last["value"])
        assert inside.locator(".got q").inner_text() == "这一格"
        # A host sends the notes its own way.
        assert inside.locator(".done").count() == 0
    finally:
        tab.close()


def test_a_published_page_has_no_annotation_tools(tmp_path, chromium):
    """Intent: a page rendered to publish stays as it was before the notes tools existed (notes.md, last line)."""
    out = tmp_path / "published.html"
    assert figure.main(["render", "--web", str(SKILL / "examples/temperature"), "-o", str(out)]) == 0
    with figure.opened(chromium, out.read_text(), width=798) as (tab, faults):
        assert tab.locator(".tools, .got, svg.ink").count() == 0
        assert faults == []


def test_a_point_on_a_table_head_is_listed_by_the_column_name(example, chromium):
    """Intent: the reader sees which column they pointed at, not the mark's internal key; the record stays as it was."""
    folder = example("temperature")
    with notes(folder) as (proc, url), reading(chromium, url) as tab:
        point(tab, centre(tab, "table:rhc3"))
        # The index column has no name, so its head is a blank cell left of the next one.
        head = box(tab, '.stage > svg [data-key="table:rhc1"]')
        point(tab, (head["x"] - 12, head["y"] + head["height"] / 2))
        named, unnamed = (tab.locator(f'.got [data-n="{n}"] > span').inner_text() for n in (1, 2))
        assert named == "Point τ 0.01"
        assert unnamed == "Point column head"
        assert [r["on"] for r in records(tab)] == [
            [{"key": "table:rhc3", "kind": "header", "column": "τ 0.01"}],
            [{"key": "table:rhc0", "kind": "header", "column": ""}],
        ]


def test_a_formula_in_an_axis_name_is_listed_as_its_symbols(example, chromium):
    """Intent: the list reads "temperature τ" as the figure's axis does, not the formula's source."""
    folder = example("temperature")
    replace(folder / "figure.json", "temperature τ", r"temperature $\\tau$")
    with notes(folder) as (proc, url), reading(chromium, url) as tab:
        draw(tab, "circle", stretch(tab, 0.02, 0.04))
        point(tab, centre(tab, "plot:x0.03"))
        circle, tick = (tab.locator(f'.got [data-n="{n}"] > span').inner_text() for n in (1, 2))
        assert circle.startswith("Circle a photo of a cat temperature τ 0.02")
        assert tick == "Point temperature τ 0.03"


def test_a_figure_being_marked_up_neither_answers_the_pointer_nor_selects_words(chromium, example):
    """The owner: while a marking tool is chosen, no words are selected. A circle drawn over words must stay a circle on a figure that holds still."""
    folder = example("compressors")
    with notes(folder) as (_, url), reading(chromium, url) as tab:
        hushed = lambda: tab.locator(".stage > svg:first-child [data-hushed]").count()
        row, other = centre(tab, "way:xz:name"), centre(tab, "way:gzip:name")
        tab.mouse.move(*row)
        tab.wait_for_function("() => document.querySelector('[data-hushed]')")
        tab.mouse.move(0, 0)
        tab.wait_for_function("() => !document.querySelector('[data-hushed]')")
        tab.mouse.dblclick(*row)
        assert tab.evaluate("getSelection().toString()") == "xz"
        tab.evaluate("getSelection().removeAllRanges()")
        tab.locator('button[data-tool="circle"]').click()
        tab.mouse.move(*row)
        tab.wait_for_timeout(100)
        assert hushed() == 0
        tab.mouse.down()
        tab.mouse.move(*other, steps=6)
        # Read while the button is down: letting go opens the note's box, which takes any selection with it.
        assert hushed() == 0 and tab.evaluate("getSelection().toString()") == ""
        tab.mouse.up()
