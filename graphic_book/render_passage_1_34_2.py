"""Pair a vertical painting of Harma with Pausanias's account of the cult."""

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

ART = ROOT / "graphic_book/assets/generated/1_34_2/harma.png"
OUTPUT = ROOT / "graphic_book/images/1/34/2.png"


def render(output: Path, preflight: bool) -> None:
    """Check every field including the intact reading before opening the art."""
    page = Image.new("RGB", (4200, 3000), "#f6efe0")
    draw = ImageDraw.Draw(page)
    oxblood, ink = "#883622", "#24242b"
    english = load_translation("1.34.2")
    fields = [
        measure(draw, "folio", (2420, 142, 4070, 255),
                "PAUSANIAS   /   1.34.2", TITLE_FONT, (49, 42), oxblood),
        measure(draw, "heading", (2412, 287, 4080, 532),
                "Amphiaraus", DISPLAY_FONT, (192, 164), ink),
        measure(draw, "passage", (2420, 635, 4070, 2465),
                english, BODY_FONT, (74, 62), ink),
        measure(draw, "caption", (2420, 2615, 4070, 2890),
                "Harma on the road from Thebes to Chalcis. Pausanias places the legend here and the first worship of the hero at Oropus.",
                BODY_FONT, (49, 43), oxblood),
    ]
    if fields[2].fit.text.replace("\n", " ") != english:
        raise ValueError("English differs from the corpus")
    print(len(english), hashlib.sha256(english.encode()).hexdigest())
    for field in fields:
        fit = field.fit
        print(fit.name, fit.font_size, len(fit.text.splitlines()), fit.text_bbox)
    if preflight:
        return
    with crop_to_fill(ART, (2280, 3000)) as art:
        page.paste(art, (0, 0))
    for y in (560, 2545):
        draw.line((2432, y, 4058, y), fill="#aa8261", width=4)
    for field in fields:
        field.draw(draw)
    output.parent.mkdir(parents=True, exist_ok=True)
    page.save(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight", action="store_true")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    render(args.output, args.preflight)
