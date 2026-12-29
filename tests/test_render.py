"""Intent: render --web gives one offline page that answers hover and slider, white whatever the system's mode is, as the
owner asked; render --paper gives a column-wide vector PDF with fonts embedded and only the photo as bitmaps."""

from pypdf import PdfReader

import figure
import pdf
from conftest import SKILL, replace


def test_web_page_works_offline_and_white_in_dark_mode_with_slider_and_hover(tmp_path):
    out = tmp_path / "tokens.html"
    assert figure.main(["render", "--web", str(SKILL / "examples/tokens"), "-o", str(out)]) == 0
    with figure.browser() as b, figure.opened(b, out.read_text(), width=798) as (tab, faults):
        tab.emulate_media(color_scheme="dark")
        blank = b.new_page()
        blank.set_content("<body style='background:#ffffff'>")
        # The page's margin, the space beside the title, and a corner of the drawing.
        for x, y in ((4, 4), (760, 34), (770, 80)):
            assert tab.screenshot(clip={"x": x, "y": y, "width": 1, "height": 1}) == blank.screenshot(clip={"x": 0, "y": 0, "width": 1, "height": 1}), (x, y)
        live = tab.locator(".live")
        # 448 px is 16 by 16 cells; one step down is 420 px, 15 by 15.
        tab.locator("input[type=range]").press("ArrowLeft")
        tab.wait_for_function("document.querySelector('.live').textContent.includes('420 px')")
        assert "225 tokens" in live.inner_text()
        first = tab.locator('[data-key="token:0"]')
        first.hover()
        tab.wait_for_function("document.querySelector('.fgs svg').textContent.includes('framed: token 1')")
        assert faults == []


def test_paper_pdf_is_column_wide_vector_with_embedded_fonts(tmp_path):
    out = tmp_path / "tokens.pdf"
    assert figure.main(["render", "--paper", "3.25in", str(SKILL / "examples/tokens"), "-o", str(out)]) == 0
    reader = PdfReader(out)
    assert len(reader.pages) == 1
    assert abs(float(reader.pages[0].mediabox.width) - 234) < 1
    fonts, images = {}, set()
    pdf.walk(reader.pages[0]["/Resources"], fonts, images, set())
    assert fonts and set(fonts.values()) == {True}, fonts
    # Three sizes side by side, each with the photo and its enlarged clock.
    assert len(images) == 6
    assert "448 px" in reader.pages[0].extract_text()


def test_a_line_that_fades_is_still_a_line_in_print(example, tmp_path):
    """A paper needs vectors, and a PDF kept each fading line as a small bitmap."""
    folder, out = example("clip-flow"), tmp_path / "fade.pdf"
    replace(folder / "figure.js", "function draw(k) {", 'function draw(k) {\n  k.line("clip:ray", 0, 2, 200, 2, { fade: "start" });')
    assert figure.main(["render", "--paper", "3.25in", str(folder), "-o", str(out)]) == 0
    images = set()
    pdf.walk(PdfReader(out).pages[0]["/Resources"], {}, images, set())
    assert images == set()


def test_a_figure_across_both_columns_prints_at_their_width(tmp_path):
    """The owner: papers have one column or two. Two columns of 3.25 in with 0.25 in between are 486 pt, and two of IEEE's 3.5 in 522 pt; a page of one 5.5 in column stays at its own width."""
    wide = {}
    for column in ("3.25in", "3.5in", "5.5in"):
        out = tmp_path / f"{column}.pdf"
        assert figure.main(["render", "--paper", column, str(SKILL / "examples/six-ways"), "-o", str(out)]) == 0
        wide[column] = round(float(PdfReader(out).pages[0].mediabox.width))
    assert wide == {"3.25in": 486, "3.5in": 522, "5.5in": 396}
