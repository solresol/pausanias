#!/usr/bin/env python3
"""Render the Marathon landscape with the two readings from the corpus export."""

from __future__ import annotations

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

PASSAGE = "1.32.3"
ART = ROOT / "graphic_book/assets/generated/1_32_3/marathon_plain.png"
OUTPUT = ROOT / "graphic_book/images/1/32/3.png"
CANVAS = (3840, 2900)
PLATE_SIZE = (3840, 1740)
PLATE_TOP = 580
PAPER = "#f0ebdf"
INK = "#242822"
ACCENT = "#4d5142"
RULE = "#a49c83"


def render(output: Path, preflight: bool) -> None:
    """Fit the entire translation and all editorial fields before painting."""
    english = load_translation(PASSAGE)
    memorial_start = english.index(" In the plain there is a tomb")
    page = Image.new("RGB", CANVAS, PAPER)
    draw = ImageDraw.Draw(page)
    opening = measure(draw, "opening English", (1398, 80, 3732, 537),
                      english[:memorial_start], BODY_FONT, (60, 60), INK)
    memorial = measure(draw, "closing English", (96, 2412, 2525, 2816),
                       english[memorial_start + 1:], BODY_FONT, (60, 60), INK)
    wrapped = " ".join(field.fit.text.replace("\n", " ") for field in (opening, memorial))
    if wrapped != english:
        raise RuntimeError("The measured English differs from the corpus export")

    fields = [
        measure(draw, "passage ID", (96, 83, 1280, 152),
                f"PAUSANIAS  {PASSAGE}", TITLE_FONT, (42, 42), ACCENT),
        measure(draw, "title", (92, 175, 1320, 451),
                "The plain\nof Marathon", DISPLAY_FONT, (110, 110), INK),
        measure(draw, "location", (96, 466, 1320, 536),
                "EASTERN ATTICA", TITLE_FONT, (38, 38), ACCENT),
        opening,
        memorial,
        measure(draw, "reconstruction caption", (2698, 2412, 3732, 2777),
                "Reconstruction of the plain and the Athenian tumulus. "
                "The site of the other grave is uncertain.", BODY_FONT, (44, 44), ACCENT),
    ]

    if not preflight:
        if output.exists():
            raise FileExistsError(output)
        with crop_to_fill(ART, PLATE_SIZE) as plate:
            page.paste(plate, (0, PLATE_TOP))
        draw.line((108, 161, 428, 161), fill=RULE, width=3)
        draw.line((2710, 2400, 2980, 2400), fill=RULE, width=3)
        for field in fields:
            field.draw(draw)
        output.parent.mkdir(parents=True, exist_ok=True)
        page.save(output, dpi=(300, 300))

    print(f"{PASSAGE}: {len(english)} characters, {len(english.split())} words, "
          f"SHA-256 {hashlib.sha256(english.encode()).hexdigest()}")
    for field in fields:
        fit = field.fit
        print(f"{fit.name}: {fit.font_size} px, {len(fit.text.splitlines())} line(s), "
              f"ink {fit.text_bbox}, target {fit.rect}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight", action="store_true")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    render(args.output, args.preflight)
