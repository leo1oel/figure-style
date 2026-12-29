"""What the finished PDF has to be: one page at column width, fonts inside it, pictures only where the figure has pictures."""

from pathlib import Path

from pypdf import PdfReader


def walk(resources, fonts: dict, images: set, seen: set) -> None:
    resources = resources.get_object()
    for font in resources.get("/Font", {}).values():
        font = font.get_object()
        if font.get("/Subtype") == "/Type3":
            fonts[str(font.get("/Name") or font.indirect_reference.idnum)] = "type3"
            continue
        descendant = font["/DescendantFonts"][0].get_object() if "/DescendantFonts" in font else font
        descriptor = descendant.get("/FontDescriptor")
        fonts[str(font.get("/BaseFont"))] = bool(descriptor) and any(k in descriptor.get_object() for k in ("/FontFile", "/FontFile2", "/FontFile3"))
    for ref in resources.get("/XObject", {}).values():
        ident = getattr(ref, "idnum", id(ref))
        if ident in seen:
            continue
        seen.add(ident)
        obj = ref.get_object()
        if obj.get("/Subtype") == "/Image":
            images.add(ident)
        elif "/Resources" in obj:
            walk(obj["/Resources"], fonts, images, seen)
    for pattern in resources.get("/Pattern", {}).values():
        if "/Resources" in pattern.get_object():
            walk(pattern.get_object()["/Resources"], fonts, images, seen)


def problems(file: Path, units: float, pictures: int) -> list[str]:
    reader = PdfReader(file)
    out = []
    if len(reader.pages) != 1:
        out.append(f"the PDF has {len(reader.pages)} pages")
    width = float(reader.pages[0].mediabox.width)
    if abs(width - units * 0.75) > 1:
        out.append(f"the PDF is {width:.1f} pt wide, the column is {units * 0.75:.1f} pt")
    fonts, images = {}, set()
    for p in reader.pages:
        walk(p["/Resources"], fonts, images, set())
    out += [f"font {name} is not embedded" for name, embedded in fonts.items() if not embedded]
    if "type3" in fonts.values():
        out.append("the PDF has a Type 3 font, which many venues reject: a character the fonts lack, or a weight or style they were asked to fake")
    if len(images) > pictures:
        out.append(f"the PDF holds {len(images)} bitmaps for {pictures} picture(s): something that should be vector was rasterised")
    return out
