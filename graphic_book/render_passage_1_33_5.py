#!/usr/bin/env python3
"""Render Pausanias 1.33.5 over an interpretive Atlantic Atlas landscape."""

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

PASSAGE = "1.33.5"
ART = ROOT / "graphic_book/assets/generated/1_33_5/atlas.png"
OUTPUT = ROOT / "graphic_book/images/1/33/5.png"
CANVAS = (4200, 3000)
PAPER = (646, 100, 3554, 1040)
READING = (750, 372, 3450, 884)
INK = "#252a29"
ACCENT = "#535d58"


def render(output: Path, preflight: bool) -> None:
    """Verify the complete exported reading before opening the landscape plate."""
    english = load_translation(PASSAGE)
    page = Image.new("RGB", CANVAS)
    surface = ImageDraw.Draw(page)
    identifier = measure(surface, "passage ID", (750, 145, 3450, 209),
                         f"PAUSANIAS  {PASSAGE}", TITLE_FONT, (45, 45), ACCENT)
    title = measure(surface, "title", (743, 227, 3450, 356),
                    "Where the Atlas streams vanish", DISPLAY_FONT, (118, 118), INK)
    reading = measure(surface, "English", READING, english,
                      BODY_FONT, (56, 56), INK)
    caption = measure(
        surface, "caption", (750, 930, 3450, 1008),
        "Interpretive landscape at the Atlantic edge of the Atlas.",
        BODY_FONT, (41, 41), ACCENT,
    )
    if reading.fit.text.replace("\n", " ") != english:
        raise RuntimeError("The wrapped reading differs from the complete exported English")

    fields = (identifier, title, reading, caption)
    if not preflight:
        if output.exists():
            raise FileExistsError(output)
        with crop_to_fill(ART, CANVAS) as landscape:
            page.paste(landscape)
        surface.rectangle(PAPER, fill="#f1ebdf", outline="#a19986", width=3)
        surface.line((762, 910, 3437, 910), fill="#a19986", width=2)
        for field in fields:
            field.draw(surface)
        output.parent.mkdir(parents=True, exist_ok=True)
        page.save(output, dpi=(300, 300))

    print(f"{PASSAGE}: {len(english)} characters, {len(english.split())} words, "
          f"SHA-256 {hashlib.sha256(english.encode()).hexdigest()}")
    for field in fields:
        fit = field.fit
        print(f"{fit.name}: {fit.font_size} px, {len(fit.text.splitlines())} lines, "
              f"ink {fit.text_bbox}, target {fit.rect}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight", action="store_true")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    render(args.output, args.preflight)
