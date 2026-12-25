"""Draw the Oropian landscapes and the complete reading for 1.34.1."""

import argparse
import hashlib
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from graphic_book.render_passage_1_3_2 import crop_to_fill
from graphic_book.render_passage_1_29_15 import measure
from graphic_book_corpus import load_translation
from graphic_book_fonts import BODY_FONT, DISPLAY_FONT, TITLE_FONT

ASSETS = ROOT / "graphic_book/assets/generated/1_34_1"
OUTPUT = ROOT / "graphic_book/images/1/34/1.png"


def render(output: Path, preflight: bool) -> None:
    """Fit both readings and verify their join before opening any artwork."""
    english = load_translation("1.34.1")
    pivot = english.index(" The city")
    page = Image.new("RGB", (4200, 3000), "#f6f0e2")
    draw = ImageDraw.Draw(page)
    teal = "#19494a"
    ink = "#20292b"
    fields = [
        measure(draw, "id", (120, 100, 1900, 210),
                "PAUSANIAS   /   1.34.1", TITLE_FONT, (48, 44), teal),
        measure(draw, "title", (115, 235, 1920, 475),
                "Oropus", DISPLAY_FONT, (176, 150), ink),
        measure(draw, "coast", (120, 1280, 1960, 1450),
                "Coastal Oropus on the Euboean Gulf  ·  Reconstruction",
                BODY_FONT, (46, 42), teal),
        measure(draw, "valley", (2240, 1640, 4080, 1860),
                "The sanctuary of Amphiaraus in the valley of the Charadra  ·  Reconstruction",
                BODY_FONT, (48, 44), teal),
        measure(draw, "first", (120, 520, 1970, 1190),
                english[:pivot], BODY_FONT, (76, 70), ink),
        measure(draw, "second", (2240, 2010, 4050, 2820),
                english[pivot + 1:], BODY_FONT, (76, 70), ink),
    ]
    if " ".join(f.fit.text.replace("\n", " ") for f in fields[-2:]) != english:
        raise ValueError("Translation mismatch")
    print(len(english), len(english.split()), hashlib.sha256(english.encode()).hexdigest())
    for field in fields:
        fit = field.fit
        print(fit.name, fit.font_size, len(fit.text.splitlines()), fit.text_bbox)
    if preflight:
        return
    for name, origin in (("coast", (2100, 0)), ("valley", (0, 1500))):
        with crop_to_fill(ASSETS / f"{name}.png", (2100, 1500)) as art:
            page.paste(art, origin)
    for x, y in ((132, 1240), (2252, 1900)):
        draw.line((x, y, x + 1760, y), fill="#a8885c", width=4)
    for field in fields:
        field.draw(draw)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("xb") as handle:
        page.save(handle, format="PNG", dpi=(300, 300))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight", action="store_true")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    render(args.output, args.preflight)
