#!/usr/bin/env python3
"""Render Pausanias 1.30.3 over a painting of Socrates' dream."""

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

PASSAGE = "1.30.3"
ART = ROOT / "graphic_book/assets/generated/1_30_3/socrates_dream.png"
OUTPUT = ROOT / "graphic_book/images/1/30/3.png"
CANVAS = (3840, 2560)
READING_PAPER = (288, 1614, 3552, 2492)
PAPER = "#f3eee2"
RULE = "#b2a68f"
INK = "#232d2b"
ACCENT = "#46605b"
BODY_SIZE = 54


def render(output: Path, preflight: bool) -> None:
    """Measure all fields and check the exact reading before opening the art."""
    english = load_translation(PASSAGE)
    opening, separator, continuation = english.partition(" Now, the swan among birds")
    if not separator:
        raise ValueError("The exported English lacks the planned break after the dream")
    continuation = separator[1:] + continuation

    page = Image.new("RGB", CANVAS)
    draw = ImageDraw.Draw(page)
    body_sizes = (BODY_SIZE, BODY_SIZE)
    reading = (
        measure(draw, "translation-opening", (372, 1881, 1690, 2438),
                opening, BODY_FONT, body_sizes, INK),
        measure(draw, "translation-continuation", (1788, 1881, 3468, 2438),
                continuation, BODY_FONT, body_sizes, INK),
    )
    restored = " ".join(field.fit.text.replace("\n", " ") for field in reading)
    if restored != english:
        raise ValueError("The measured lines differ from the complete exported English")

    fields = (
        measure(draw, "passage-and-place", (372, 1678, 3468, 1746),
                f"PAUSANIAS {PASSAGE}   ·   PLATO’S TOMB NEAR THE ACADEMY, ATHENS",
                TITLE_FONT, (37, 37), ACCENT),
        measure(draw, "title", (363, 1747, 3468, 1854),
                "The swan in Socrates’ dream", DISPLAY_FONT, (94, 94), INK),
        *reading,
    )

    if not preflight:
        if output.exists():
            raise FileExistsError(output)
        with crop_to_fill(ART, CANVAS) as art:
            page.paste(art)
        draw.rectangle(READING_PAPER, fill=PAPER, outline=RULE, width=2)
        draw.line((384, 1865, 3456, 1865), fill=RULE, width=2)
        for field in fields:
            field.draw(draw)
        output.parent.mkdir(parents=True, exist_ok=True)
        page.save(output, dpi=(300, 300))

    print(f"{PASSAGE}: {len(english)} characters, {len(english.split())} words, "
          f"SHA-256 {hashlib.sha256(english.encode()).hexdigest()}")
    for field in fields:
        fit = field.fit
        print(f"{fit.name}: {fit.font_size} px, {len(fit.text.splitlines())} lines, "
              f"ink bounds {fit.text_bbox}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight", action="store_true")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    render(args.output, args.preflight)
