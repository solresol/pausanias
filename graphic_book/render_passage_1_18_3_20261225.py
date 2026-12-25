"""Draw the Athenian civic hall and the complete reading for 1.18.3."""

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

ASSETS = ROOT / "graphic_book/assets/generated/1_18_3/revisions/20261225"
OUTPUT = ASSETS / "candidate.png"


def render(output: Path, preflight: bool) -> None:
    """Fit the complete reading and verify their join before opening any artwork."""
    english = load_translation("1.18.3")
    page = Image.new("RGB", (4200, 3000))
    draw = ImageDraw.Draw(page)
    ink = "#232624"
    panel = (680, 1920, 3520, 2880)
    fields = [
        measure(draw, "passage", (810, 2010, 1550, 2130),
                "PAUSANIAS   1.18.3", TITLE_FONT, (46, 42), "#70492f"),
        measure(draw, "title", (1580, 1980, 3390, 2140),
                "The Prytaneion of Athens", DISPLAY_FONT, (95, 85), ink),
        measure(draw, "text", (810, 2210, 3390, 2660),
                english, BODY_FONT, (73, 66), ink),
        measure(draw, "caption", (810, 2710, 3390, 2830),
                "Reconstruction of the civic hall with Solon’s laws and the statues of Peace and Hestia.",
                BODY_FONT, (46, 42), "#455952"),
    ]
    if fields[2].fit.text.replace("\n", " ") != english:
        raise ValueError("Translation mismatch")
    print(len(english), len(english.split()), hashlib.sha256(english.encode()).hexdigest())
    for field in fields:
        fit = field.fit
        print(fit.name, fit.font_size, len(fit.text.splitlines()), fit.text_bbox)
    if preflight:
        return
    with crop_to_fill(ASSETS / "hall.png", page.size) as art:
        page.paste(art)
    draw.rectangle(panel, fill="#f8f1e1", outline="#ab8652", width=6)
    draw.line((822, 2164, 3378, 2164), fill="#ab8652", width=4)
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
