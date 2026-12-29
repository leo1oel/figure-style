"""Intent: the examples pass check in every output, and a broken line width, text size, colour or a missing explanation
makes check report it. The owner set three more rules: one main picture and a caption of three lines at most, words that never point by colour or side, and a check that
really runs the motion."""

import json

import pytest
from conftest import SKILL, edit_json, replace, source

import figure
import rules
from build import FigureError, embed, load, page


@pytest.mark.parametrize("name", sorted(p.name for p in (SKILL / "examples").iterdir() if p.is_dir()))
def test_shipped_examples_pass(name):
    assert figure.check(load(SKILL / "examples" / name), "3.25in") == []


BREAKS = {
    "line width": ('k.line(`${key}:base`, x, y + h, x + w, y + h, { line: "measure" });',
                   'k.line(`${key}:base`, x, y + h, x + w, y + h, { line: "measure" }).style.strokeWidth = "2px";', "plot:base: line width 2.00"),
    "text size": ('k.text("table:ask", tx + pic + 10, (wide ? 2 : ty) + pic / 2 + 4, k.t("ask"), { class: "say", tone: "muted" });',
                  'k.text("table:ask", tx + pic + 10, (wide ? 2 : ty) + pic / 2 + 4, k.t("ask"), { class: "say", tone: "muted" }).style.fontSize = "8px";', "table:ask: text size 8.00"),
    "colour": ('k.text("end:0", ax.px(HI) + 5, ax.py(right[0]) + 4, "t1", { tone: "key" });',
               'k.text("end:0", ax.px(HI) + 5, ax.py(right[0]) + 4, "t1", { tone: "#000000" });', "end:0: fill colour rgb(0, 0, 0)"),
}


@pytest.mark.parametrize("kind", BREAKS)
def test_a_broken_mark_is_reported(example, kind):
    folder = example("temperature")
    old, new, message = BREAKS[kind]
    if kind == "line width":
        # The axes belong to the kit, so the figure reaches its own base line by key.
        old, new = "  const tau = over", '  k.line("plot:extra", 0, 0, 10, 0).style.strokeWidth = "2px";\n  const tau = over'
        message = "plot:extra: line width 2.00"
    replace(folder / "figure.js", old, new)
    problems = figure.check(load(folder), "3.25in")
    assert any(message in p for p in problems), problems


def test_a_missing_explanation_is_reported(example):
    folder = example("temperature")
    edit_json(folder / "figure.json", lambda d: d["marks"].pop("table"))
    problems = figure.check(load(folder), "3.25in")
    assert any('mark "table" is not explained' in p for p in problems), problems


def test_a_missing_sentence_is_reported(example):
    folder = example("temperature")
    edit_json(folder / "figure.json", lambda d: d.pop("says"))
    problems = figure.check(load(folder), "3.25in")
    assert any('"says" needs one sentence' in p for p in problems), problems


def test_a_figure_its_post_explains_needs_no_caption(example):
    """The owner: a figure whose post already explains it needs no caption."""
    folder = example("compressors")
    edit_json(folder / "figure.json", lambda d: d.pop("caption"))
    meta = load(folder)
    assert figure.check(meta, "3.25in") == []
    assert figure.caption_of(meta) == "**zstd is the fastest to compress, xz makes the smallest file.**"


@pytest.mark.parametrize("words, told", [
    ("Redrawn from figure 6 of the report.", "Redrawn from"),
    ("Adapted from the Delphi page.", "Adapted from"),
    ("This chart is redrawn; it is not the original figure.", "chart is redrawn"),
    ("Not from the original paper.", "Not from the original"),
    ("The screen is redrawn each frame, and the output is not the original image.", None),
])
def test_words_that_say_a_figure_was_redrawn_are_reported(words, told):
    """The owner: a redrawn figure never says that it is not the original."""
    found = [p for p in rules.written({"says": "s", "caption": words}) if "drawn after another" in p]
    assert any(f'"{told}"' in p for p in found) if told else not found, found


def test_a_drawing_that_says_it_was_redrawn_is_reported(example):
    """The owner: a redrawn figure never says that it is not the original; the words drawn in it count too."""
    folder = example("pinhole")
    replace(folder / "figure.js", 'k.t("hole")', '"redrawn from Hecht"')
    assert any('"redrawn from" says the figure was drawn after another one' in p for p in problems_of(folder)), problems_of(folder)


def test_a_print_layout_written_inside_the_slider_is_told_where_it_goes(example):
    """A figure set up this way stopped in print with "panels.forEach is not a function"."""
    folder = example("pinhole")
    edit_json(folder / "figure.json", lambda d: d["slider"].update({"paper": {"layout": "single"}}))
    with pytest.raises(FigureError, match='"slider": "paper" is .* is "paper" at the top of figure.json'):
        load(folder)


def problems_of(folder):
    return figure.check(load(folder), "3.25in")


@pytest.mark.parametrize("place", ["caption", "slider", "drawing"])
def test_chinese_words_are_reported_wherever_they_stand(example, place):
    """The owner: every word in a figure is English, none Chinese."""
    folder = example("pinhole")
    if place == "caption":
        edit_json(folder / "figure.json", lambda d: d.update({"caption": "A pinhole 小孔 in a box."}))
    elif place == "slider":
        edit_json(folder / "figure.json", lambda d: d["slider"].update({"label": "小孔"}))
    else:
        replace(folder / "figure.js", 'k.t("hole")', '"小孔"')
    assert any('"小孔" is Chinese' in p for p in problems_of(folder)), problems_of(folder)


def test_a_string_for_each_language_is_refused_with_what_to_do(example):
    """Figures drawn before the owner asked for English alone hold two, and the page would have shown neither."""
    folder = example("pinhole")
    edit_json(folder / "figure.json", lambda d: d.update({"says": {"zh": "像是反的", "en": "The image is upside down"}}))
    with pytest.raises(FigureError, match='"says" holds a string for each language; .* write the English one alone'):
        load(folder)


@pytest.mark.parametrize("words, pointer", [("The orange line is the dear one.", "orange"), ("The panel on the left is the photo.", "on the left")])
def test_words_that_point_by_colour_or_side_are_reported(example, words, pointer):
    folder = example("clip-flow")
    edit_json(folder / "figure.json", lambda d: d.update({"caption": words}))
    assert any(f'"{pointer}" points by colour or side' in p for p in problems_of(folder)), problems_of(folder)


def test_the_right_ones_are_the_correct_ones_and_point_at_no_side(example):
    """The owner: check stops reporting the word right where it names no side. The sentence is one a figure was refused for."""
    folder = example("clip-flow")
    edit_json(folder / "figure.json", lambda d: d.update({"caption": "SFT copies given labels, or the right ones closest to what the network says."}))
    assert not [p for p in problems_of(folder) if "points by" in p]


def test_a_colour_that_is_the_subject_may_be_named(example):
    folder = example("clip-flow")
    edit_json(folder / "figure.json", lambda d: d.update({"caption": "Red light bends less than blue light.", "means": ["red", "blue"]}))
    assert not [p for p in problems_of(folder) if "points by" in p]


def test_a_second_main_picture_is_reported(example):
    folder = example("compressors")
    replace(folder / "figure.js", "function draw(k) {", """function draw(k) {
  const extra = k.axes("plot", { x: 34, y: 620, w: k.W - 50, h: 160, xd: [0, 1], yd: [0, 1], xt: [0, 1], yt: [0, 1] });""")
    assert any("2 main pictures" in p for p in problems_of(folder)), problems_of(folder)


def test_a_caption_of_more_than_three_lines_is_reported(example):
    folder = example("clip-flow")
    edit_json(folder / "figure.json", lambda d: d.update({"caption": "One sentence that says what a word here is. " * 8}))
    assert any("the caption takes 4 lines in a narrow column" in p for p in problems_of(folder)), problems_of(folder)


@pytest.mark.parametrize("name, old, new, said", [
    ("clip-flow", "gapY: k.paper ? 14 : 18,", "gapY: 170,", ("[web", "it needs at least 1.2")),
    ("pinhole", "if (k.paper || k.W >= 560) facing(k, m);", "", ("[web", "is blank")),
    ("clip-flow", 'n("photo", [0, 0])', 'n("photo", [0, 0], { h: 210 })', ("[web", "clip:photo:", "of this box is one blank place")),
], ids=["taller than wide", "an empty corner", "a box far larger than its words"])
def test_a_figure_too_tall_or_with_empty_room_is_reported(example, name, old, new, said):
    """The owner: a figure is wider than tall, by 1.2 times at least, and has no large part left blank."""
    folder = example(name)
    replace(folder / "figure.js", old, new)
    assert any(all(s in p for s in said) for p in problems_of(folder)), problems_of(folder)


@pytest.mark.parametrize("shape, said", [
    ("h: 190", ["[web] small: this chart is 150 wide and 190 tall"]),
    ("h: 120", []),
    # A plan keeps the shape of what it shows, so nobody can make it wide.
    ("xd: [0, 3], yd: [0, 4]", []),
], ids=["tall", "wide", "a plan"])
def test_a_small_chart_taller_than_wide_is_reported(example, shape, said):
    """The owner: each small chart inside a large figure is wider than tall as well."""
    folder = example("clip-models")
    edit_json(folder / "figure.json", lambda d: (d.pop("table"), d.update({"marks": {"small": "axes", "big": "axes"}, "paper": False})))
    (folder / "figure.js").write_text("""function draw(k) {
  k.axes("big", { x: 34, y: 24, w: k.W - 260, h: 190, xd: [0, 1], yd: [0, 1], xt: [0, 1], yt: [0, 1] });
  k.axes("small", { x: k.W - 160, y: 24, w: 150, xd: [0, 1], yd: [0, 1], xt: [0, 1], yt: [0, 1], inset: true, %s });
  return 250;
}""" % shape)
    assert [p.split(";")[0] for p in problems_of(folder) if "this chart is" in p] == said


@pytest.mark.parametrize("first, second, told", [(0.6, "", True), (0.5, "", False), (0.6, ", inset: true", False)], ids=["one larger", "one size", "one only an extra"])
def test_charts_beside_each_other_that_differ_in_size_are_reported(example, first, second, told):
    """The owner, of three benchmarks drawn as one above two: things of equal standing stand side by side."""
    folder = example("clip-models")
    edit_json(folder / "figure.json", lambda d: (d.pop("table"), d.update({"marks": {"a": "axes", "b": "axes"}, "paper": False})))
    (folder / "figure.js").write_text("""function draw(k) {
  const o = { y: 24, h: 130, xd: [0, 1], yd: [0, 1], xt: [0, 1], yt: [0, 1] }, room = k.W - 80, w = room * %s;
  k.axes("a", { ...o, x: 34, w });
  k.axes("b", { ...o, x: 34 + w + 40, w: room - w%s });
  return 190;
}""" % (first, second))
    assert any("charts beside each other have one size" in p and p.startswith("[web]") for p in problems_of(folder)) is told, problems_of(folder)


def test_blocks_that_meet_with_round_corners_are_reported(example):
    """The owner: where two blocks with round corners meet, white shows through at the corners."""
    folder = example("compressors")
    blocks = """k.rect("way:a", 0, 0, 60, 12, { rx: 2, fill: "s4"%s }); k.rect("way:b", 60, 0, 60, 12, { rx: 2, fill: "s2"%s });"""
    text = (folder / "figure.js").read_text()
    said = []
    for ends in [("", ""), (', round: "left"', ', round: "right"')]:
        (folder / "figure.js").write_text(text.replace("function draw(k) {", "function draw(k) {\n  " + blocks % ends, 1))
        said.append(any("way:a and way:b meet with round corners" in p for p in problems_of(folder)))
    assert said == [True, False]


@pytest.mark.parametrize("room, told", [(1, True), (6, False)], ids=["its tails cut off", "enough"])
def test_words_that_the_lower_edge_cuts_are_reported(example, room, told):
    """The owner: care shows in every small part; the numbers under an axis lost their lower edge in print."""
    folder = example("compressors")
    replace(folder / "figure.js", "return 26 + r.h + 8;", f"""k.text("way:low", 0, r.h + 60, "gap", {{ class: "say" }}); return r.h + 60 + {room};""")
    assert any("way:low: text runs" in p and "past the bottom edge" in p for p in problems_of(folder)) is told, problems_of(folder)


@pytest.mark.parametrize("change, said", [
    ("rowH: 16", ["way: its lines of text stand 16 apart, 1.45 times the size of the type"]),
    ("rowH: 20", []),
    ("rowH: k.paper ? 22 : 30", []),
], ids=["crowded", "close", "as they come"])
def test_a_list_whose_lines_stand_too_close_is_reported(example, change, said):
    """The owner, of names 16 units apart: these lines stand too close. The lines of the caption and of one sentence may be closer."""
    folder = example("compressors")
    replace(folder / "figure.js", "rowH: k.paper ? 22 : 30", change)
    replace(folder / "figure.js", "return 26 + r.h + 8;", """k.wrap("way:note", 0, r.h + 44, k.W, "One sentence that goes on for more than a line. ".repeat(6), { class: "say", leading: 16 }); return r.h + 100;""")
    assert [p.split("] ")[1].split(";")[0] for p in problems_of(folder) if "lines of text stand" in p and p.startswith("[web]")] == said


@pytest.mark.parametrize("count, told", [(3, False), (4, True)])
def test_an_icon_for_every_step_is_reported(example, count, told):
    """The owner: a figure may use icons, but not one for every step."""
    folder = example("clip-flow")
    edit_json(folder / "figure.json", lambda d: d.update({"icons": {"db": "Database"}}))
    replace(folder / "figure.js", "function draw(k) {", "function draw(k) {\n  for (let i = 0; i < %d; i++) k.icon(`step:${i}`, 'db', 20 + 30 * i, 12);" % count)
    assert any(f"{count} icons" in p for p in problems_of(folder)) is told


def test_motion_that_never_rests_or_never_moves_is_reported(example, tmp_path):
    restless, still = example("temperature"), tmp_path / "still"
    still.mkdir()
    (still / "figure.json").write_text('{"says": "s", "caption": "c", "play": {"seconds": 4}}')
    (still / "figure.js").write_text('function draw(k) { k.rect("box", 40, 40, 200, 80, { fill: "s4" }); return 280; }')
    replace(restless / "figure.js", "function draw(k) {", "let turnsOfDraw = 0;\nfunction draw(k) {\n  k.ease(\"restless\", ++turnsOfDraw * 50);")
    assert any("goes on redrawing with nothing left to move" in p for p in problems_of(restless))
    assert any("hardly changes with k.time" in p for p in problems_of(still))


def test_a_string_with_a_variable_left_out_is_named(example):
    """It was printed on the figure as "undefined"."""
    folder = example("temperature")
    edit_json(folder / "figure.json", lambda d: d["text"].update({"tau": "temperature {name}"}))
    assert any("{name}" in p and "tau" in p for p in problems_of(folder)), problems_of(folder)


def test_a_string_missing_only_where_the_pointer_goes_is_named_in_one_line(example):
    """Forty lines of Python came out instead, and none said which word was missing where."""
    folder = example("solids")
    replace(folder / "figure.js", "function draw(k) {", "function draw(k) {\n  if (k.pointer) k.t('forgotten');")
    problems = [p for p in problems_of(folder) if "forgotten" in p]
    assert problems and all("pointing at" in p and "\n" not in p and len(p) < 200 for p in problems), problems


def test_a_label_that_only_a_narrow_column_cuts_off_is_reported(example):
    """The owner: the skill is for articles and blog posts. Two of eighteen figures passed at the wide and the phone size and ran into each other in a post's column of 640."""
    folder = example("solids")
    replace(folder / "figure.js", "function draw(k) {", "function draw(k) {\n  k.text('gap:far', k.W < 400 ? 0 : 560, 12, 'set for the wide page', { class: 'say' });")
    cut = [p for p in problems_of(folder) if "gap:far" in p and "past the right edge" in p]
    # The narrow column and the widths around it, never the wide page.
    assert cut and cut[0].startswith("[narrow]") and not any(p.startswith(("[web", "[phone")) for p in cut), cut


def test_a_figure_only_for_print_reads_its_numbers_from_a_file_and_makes_no_page(example, tmp_path):
    folder, out = example("compressors"), tmp_path / "out"
    edit_json(folder / "figure.json", lambda d: ((folder / "runs.json").write_text(json.dumps(d["data"])), d.update({"data": "runs.json", "web": False})))
    assert figure.make(load(folder), "3.25in", out) == 0
    assert {f.name for f in out.iterdir()} == {"compressors.pdf", "compressors-figure.tex", "compressors-sheet.png"}


def test_a_label_cut_off_by_the_patch_under_another_is_reported(example):
    """Someone drawing with the skill for the first time lost the end of a number this way, and the check said nothing."""
    folder = example("compressors")
    axis = 'k.text("way:axis", 0, 13, k.t(k.tab), { class: "say", tone: "muted" });'
    replace(folder / "figure.js", axis, axis + ' k.text("way:next", k.measure(k.t(k.tab), "say"), 13, "9.2", { halo: true });')
    assert any("way:axis: way:next:halo is drawn over it" in p for p in problems_of(folder)), problems_of(folder)


def test_look_shows_a_figure_as_it_is_printed(tmp_path):
    """Whoever draws only for print could not look at anything but the sheet. The picture goes where -o names it: two agents got a folder called look.png."""
    assert figure.main(["look", str(source("compressors")), "paper", "-o", str(tmp_path / "look.png")]) == 0
    # A column of 3.25 in is 312 units of 1/96 in, pictured twice as large.
    assert int.from_bytes((tmp_path / "look.png").read_bytes()[16:20], "big") == 624


def test_look_names_the_marks_and_tabs_there_are(tmp_path):
    with pytest.raises(figure.FigureError, match="nothing is called nobody; the pointer finds .*bracket"):
        figure.look(load(source("solids")), ["value=3 point=nobody"], tmp_path / "look.png")
    with pytest.raises(figure.FigureError, match="no tab is called Size; the tabs are size, pack, open"):
        figure.look(load(source("compressors")), ["tab=Size"], tmp_path / "look.png")
    assert figure.look(load(source("solids")), ["value=3 point=bracket", "phone"], tmp_path / "look.png") == 0 and (tmp_path / "look.png").stat().st_size > 20_000


def test_look_points_at_a_cell_of_a_table_and_at_a_name_with_spaces(example, tmp_path):
    """Both ended in an error, and an agent went round them with a script of its own. A cell that is not found raises."""
    look = lambda folder, *asked: figure.look(load(folder), list(asked), tmp_path / "look.png") or (tmp_path / "look.png").read_bytes()
    models = source("clip-models")
    assert look(models, "point=table:r1c1")
    named = example("solids")
    (named / "figure.js").write_text((named / "figure.js").read_text().replace('"bracket"', '"bracket:Inkling 2 Mini"'))
    assert look(named, "point=bracket:Inkling 2 Mini phone") != look(named, "phone")


def test_one_fault_on_every_piece_of_a_curved_sheet_is_counted(example):
    """One word on a curved sheet was reported 405 times, more than an agent can read."""
    folder = example("solids")
    replace(folder / "figure.js", "function draw(k) {", """function draw(k) {
  k.scene("bent", { box: [[-1, 1], [-1, 1], [0, 1]], h: 200 }, (s) => { s.surface("sheet", (u, v) => [2 * u - 1, 2 * v - 1, u * v], { n: 12, mesh: 2 }); });
  k.text("word", k.W / 2, 100, "word", { class: "say" });""")
    problems = problems_of(folder)
    told = [p for p in problems if p.startswith("[web] word: a line of sheet")]
    assert 0 < len(told) <= 4 and any("more like it" in p for p in problems), problems


@pytest.mark.parametrize("name, old, new, said", [
    ("solids", "note: k.t(\"turns\")", "remark: k.t(\"turns\")", 's.label: "remark" changes nothing'),
    ("compressors", "tone: i === 0", "colour: i === 0", 'k.rows: "colour" changes nothing'),
    ("temperature", "name: captions[i],", "title: captions[i],", 'k.curve: "title" changes nothing'),
])
def test_an_option_the_kit_does_not_know_is_named(example, name, old, new, said):
    """The owner: keep what the skill costs an agent low. A slip that passes in silence sends an agent to read the kit's source."""
    folder = example(name)
    replace(folder / "figure.js", old, new)
    assert any(said in p for p in problems_of(folder)), problems_of(folder)


@pytest.mark.parametrize("given, said", [
    ('line: i ? "measure" : "main"', "curve curve:1: its colour already tells it from curve:0"),
    ('dots: true, shape: i ? "square" : "disc"', 'k.curve: "shape" changes nothing'),
    ('dashed: i === 1', "curve curve:1: its colour already tells it from curve:0"),
    ('line: i ? "ref" : "main"', None),
], ids=["a line of its own", "a dot of its own", "dashes of its own", "a level to compare with"])
def test_curves_told_apart_by_colour_differ_in_nothing_else(example, given, said):
    """The owner: curves that differ in colour need no other difference in line or dot."""
    folder = example("temperature")
    replace(folder / "figure.js", '...(i !== lit && { line: "sub" })', 'stroke: ["s5", "s3"][i] || "muted", %s' % given)
    named = [p for p in problems_of(folder) if "curve" in p]
    assert any(said in p for p in named) if said else not named, named


@pytest.mark.parametrize("change, said", [
    (lambda d: d.update({"source": "CLIP, Table 11"}), 'nothing reads "source"'),
    (lambda d: d["table"]["cols"][1].update({"decimals": 1}), 'table.cols: nothing reads "decimals"'),
])
def test_a_name_in_figure_json_that_nothing_reads_is_named(example, change, said):
    folder = example("clip-models")
    edit_json(folder / "figure.json", change)
    assert any(said in p for p in problems_of(folder)), problems_of(folder)


@pytest.mark.parametrize("js, said", [
    ('k.flow("f", 0, 10, k.W, { nodes: { a: { at: [0, 0], title: "A" }, b: { at: [1, 0], title: "B" } }, links: [{ from: "a", to: "c" }] });', 'flow f: there is no node "c"; the nodes are a, b'),
    ('k.curve("run", k.axes("run", { x: 30, y: 24, w: 300, h: 100, xd: [0, 4], yd: [0, 1] }), [[0, 0.2], [4, 0.6]], { ci: [[0.1, 0.3], null] });', "curve run: ci has nothing for the point at 4"),
], ids=["a link to nowhere", "a point with no interval"])
def test_a_slip_that_stops_the_drawing_is_told_by_its_name(example, js, said):
    """The owner: keep what the skill costs an agent low. The browser alone says "Cannot read properties of undefined"."""
    folder = example("clip-flow")
    replace(folder / "figure.js", "function draw(k) {", "function draw(k) {\n  " + js)
    assert any(said in p for p in problems_of(folder)), problems_of(folder)


@pytest.mark.parametrize("name, given", [("play", {}), ("play", True), ("slider", {"label": "steps"}), ("paper", "3.25in")])
def test_a_setting_without_what_it_needs_is_told_by_its_name(example, name, given):
    folder = example("clip-flow")
    edit_json(folder / "figure.json", lambda d: d.update({name: given}))
    with pytest.raises(FigureError, match=f'"{name}" is '):
        load(folder)


def test_a_cell_the_table_cannot_read_is_not_taken_for_a_missing_value(example):
    """The owner: a table is a real one, with its real values. A dash where a number was given is a wrong table."""
    folder = example("clip-models")
    edit_json(folder / "figure.json", lambda d: d["table"]["rows"][1].__setitem__(1, {"mean": 71.2}))
    assert any('{"mean":71.2} is no cell' in p for p in problems_of(folder)), problems_of(folder)


def test_a_fault_in_the_first_of_the_sizes_side_by_side_in_print_is_reported(example):
    folder = example("temperature")
    edit_json(folder / "figure.json", lambda d: d.pop("paper"))
    replace(folder / "figure.js", "  const tau = over", "  if (k.paper && k.value === 0.07) k.arrow('now:stub', 10, 10, 18, 10, { dashed: true });\n  const tau = over")
    assert any("[paper] arrow now:stub" in p for p in problems_of(folder)), problems_of(folder)


def test_a_few_numbers_beside_a_drawing_stand_far_enough_apart_in_print(drawn):
    """The owner: the lines of a list stood too close; what the kit draws by itself has to keep the rule it holds a figure to."""
    js = "return k.table('t', 0, 10, { cols: [{ label: 'model', w: 90 }, { label: 'score', w: 50, align: 'end' }], rows: [['A', 71], ['B', 68], ['C', 64]] }) + 20;"
    tops = drawn(js, paper=312).evaluate("() => [...document.querySelectorAll('svg.draw text')].filter((n) => n.dataset.key.endsWith('c0')).map((n) => n.getBoundingClientRect().top)")
    assert len(tops) == 4 and all(b - a >= 9.4 * 1.5 for a, b in zip(tops, tops[1:])), tops


@pytest.mark.parametrize("plot, said", [
    ("w: k.W - 50, h: 70", {"[web] the drawing": True, "[web] plot: this chart": True, "[paper] plot: this chart": True}),
    ("w: k.W - 50, h: k.W / 2", {}),
], ids=["a strip", "half as tall as wide"])
def test_a_drawing_longer_than_three_times_its_height_is_reported(tmp_path, plot, said):
    """The owner: three times as wide as tall is the most, in print as on the web."""
    (tmp_path / "figure.json").write_text(json.dumps({"says": "A score falls with distance", "caption": "Each step is one checkpoint.", "marks": {"plot": "distance and score"}}))
    (tmp_path / "figure.js").write_text('function draw(k) { const ax = k.axes("plot", { x: 40, y: 24, %s, xd: [0, 1], yd: [0, 1], xt: [0, 1], yt: [0, 1] }); return ax.y + ax.h + 24; }' % plot)
    found = [p for p in problems_of(tmp_path) if "at most 3 to 1" in p]
    assert all(any(p.startswith(start) for p in found) for start in said) and bool(found) == bool(said), found


def test_a_figure_is_as_wide_on_the_web_as_it_says_and_no_wider(tmp_path):
    """The owner: each figure has the width its own content needs."""
    (tmp_path / "figure.json").write_text(json.dumps({"says": "s", "caption": "c", "width": 520}))
    (tmp_path / "figure.js").write_text('function draw(k) { k.text("w", 0, 20, String(k.W)); return 200; }')
    meta = load(tmp_path)
    with figure.browser() as b:
        with figure.opened(b, page(meta), width=798) as (tab, faults):
            assert tab.locator('svg.draw [data-key="w"]').text_content() == "520" and faults == []
    assert "max-width:520px" in embed([meta])[f"{tmp_path.name}.html"]


def test_a_word_pressed_at_one_step_of_the_slider_in_a_narrow_column_is_reported(tmp_path):
    """The owner: check looks at every width and every step of the slider. The line stands over the word only at the third step, and only where the figure is narrower than a phone's."""
    meta = {"says": "Pull to move the line", "caption": "A line that reaches a word at one step.", "marks": {"word": "a word", "rule": "a line"},
            "slider": {"label": "step", "values": [0, 1, 2, 3], "start": 0}, "paper": {"layout": "single"}}
    (tmp_path / "figure.json").write_text(json.dumps(meta))
    (tmp_path / "figure.js").write_text("""function draw(k) { k.text("word", 20, 40, "probability", { class: "say" });
      const x = k.W < 320 && k.value === 2 ? 40 : 200; k.line("rule", x, 20, x, 60); return 120; }""")
    problems = problems_of(tmp_path)
    assert not [p for p in problems if "figure.js:" in p], problems
    found = [p for p in problems if "runs through it" in p]
    assert found and all(p.startswith(("[304 wide, value 2]", "[312 wide, value 2]")) for p in found), found


def test_a_playing_scene_that_stands_still_is_told_so():
    """The owner: make can tell that a playing 3D scene has not moved, though its shading is made anew at every draw."""
    meta = load(source("solids"))
    meta["play"] = {"seconds": 4}
    with figure.browser() as b:
        assert any("hardly changes with k.time" in p for p in figure.moves(b, page(meta), meta))
