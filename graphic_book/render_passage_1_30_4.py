#!/usr/bin/env python3
"""Render the description of Hippios Kolonos in Pausanias 1.30.4."""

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

PASSAGE = "1.30.4"
ART = ROOT / "graphic_book/assets/generated/1_30_4/hippios_kolonos.png"
OUTPUT = ROOT / "graphic_book/images/1/30/4.png"
CANVAS = (3840, 2840)
PLATE = (144, 522, 3696, 2218)
PAPER = "#f3eee2"
INK = "#262923"
ACCENT = "#424f4b"
RULE = "#ab9f8c"
BODY_SIZE = (58, 58)


def render(output: Path, preflight: bool) -> None:
    """Preflight every measured text rectangle before reading the painting."""
    english = load_translation(PASSAGE)
    opening, separator, ending = english.partition(" There is also shown")
    if not separator:
        raise ValueError("The planned break after Timon's tower is absent from the export")

    page = Image.new("RGB", CANVAS, PAPER)
    draw = ImageDraw.Draw(page)
    reading = (
        measure(draw, "translation-before-plate", (223, 316, 3617, 502),
                opening, BODY_FONT, BODY_SIZE, INK),
        measure(draw, "translation-after-plate", (223, 2318, 3617, 2764),
                separator[1:] + ending, BODY_FONT, BODY_SIZE, INK),
    )
    restored = " ".join(field.fit.text.replace("\n", " ") for field in reading)
    if restored != english:
        raise ValueError("Measured passage text differs from the exported English")

    fields = (
        measure(draw, "passage-and-place", (223, 93, 3617, 156),
                f"PAUSANIAS {PASSAGE}   ·   HIPPIOS KOLONOS, OUTSIDE ATHENS",
                TITLE_FONT, (33, 33), ACCENT),
        measure(draw, "title", (215, 170, 3617, 301),
                "The Hill of Horses", DISPLAY_FONT, (112, 112), INK),
        *reading,
        measure(draw, "reconstruction-caption", (223, 2231, 3617, 2293),
                "Reconstruction of Hippios Kolonos before the burning of Poseidon’s grove and temple. "
                "The buildings and their positions are conjectural.",
                BODY_FONT, (35, 35), ACCENT),
    )

    if not preflight:
        if output.exists():
            raise FileExistsError(output)
        left, top, right, bottom = PLATE
        with crop_to_fill(ART, (right - left, bottom - top)) as art:
            page.paste(art, (left, top))
        draw.rectangle((left - 2, top - 2, right + 1, bottom + 1), outline=RULE, width=2)
        draw.line((235, 2307, 3605, 2307), fill=RULE, width=2)
        for field in fields:
            field.draw(draw)
        output.parent.mkdir(parents=True, exist_ok=True)
        page.save(output, dpi=(300, 300))

    print(f"{PASSAGE}: {len(english)} characters, {len(english.split())} words, "
          f"SHA-256 {hashlib.sha256(english.encode()).hexdigest()}")
    for field in fields:
        fit = field.fit
        print(f"{fit.name}: {fit.font_size} px, {len(fit.text.splitlines())} lines, "
              f"ink bounds {fit.text_bbox}, target {fit.rect}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight", action="store_true")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    render(args.output, args.preflight)
