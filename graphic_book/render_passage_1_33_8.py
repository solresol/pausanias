"""Draw the Rhamnus relief detail and the complete reading for 1.33.8."""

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

ASSETS = ROOT / "graphic_book/assets/generated/1_33_8"
OUTPUT = ROOT / "graphic_book/images/1/33/8.png"


def render(output: Path, preflight: bool) -> None:
    """Fit both columns and verify their join before opening any artwork."""
    english = load_translation("1.33.8")
    pivot = english.index(" As for Orestes")
    page = Image.new("RGB", (4200, 3000), "#f5efe2")
    draw = ImageDraw.Draw(page)
    ink, accent = "#292321", "#814226"
    fields = [
        measure(draw, "passage", (118, 2020, 1190, 2105),
                "PAUSANIAS  1.33.8", TITLE_FONT, (45, 42), accent),
        measure(draw, "title", (118, 2140, 1190, 2470),
                "Helen before Nemesis", DISPLAY_FONT, (128, 110), ink),
        measure(draw, "place", (118, 2530, 1190, 2620),
                "RHAMNUS  ·  ATTICA", TITLE_FONT, (42, 40), accent),
        measure(draw, "caption", (118, 2630, 1170, 2910),
                "Reconstruction of the central group on the fragmentary base of the statue of Nemesis.",
                BODY_FONT, (48, 44), ink),
        measure(draw, "first", (1280, 2020, 2655, 2910),
                english[:pivot], BODY_FONT, (66, 66), ink),
        measure(draw, "second", (2730, 2020, 4100, 2910),
                english[pivot + 1:], BODY_FONT, (66, 66), ink),
    ]
    if " ".join(f.fit.text.replace("\n", " ") for f in fields[-2:]) != english:
        raise ValueError("Translation mismatch")
    print(len(english), len(english.split()), hashlib.sha256(english.encode()).hexdigest())
    for field in fields:
        fit = field.fit
        print(fit.name, fit.font_size, len(fit.text.splitlines()), fit.text_bbox)
    if preflight:
        return
    with crop_to_fill(ASSETS / "relief.png", (4200, 1900)) as art:
        page.paste(art, (0, 0))
    draw.line((0, 1900, 4200, 1900), fill=accent, width=10)
    draw.line((130, 2490, 1080, 2490), fill="#b6906a", width=3)
    for field in fields:
        field.draw(draw)
    with output.open("xb") as handle:
        page.save(handle, format="PNG", dpi=(300, 300))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight", action="store_true")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    render(args.output, args.preflight)
