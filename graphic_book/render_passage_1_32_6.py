#!/usr/bin/env python3
"""Render the Macaria spring and its complete reading from the corpus export."""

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

PASSAGE = "1.32.6"
ART = ROOT / "graphic_book/assets/generated/1_32_6/macaria_spring.png"
OUTPUT = ROOT / "graphic_book/images/1/32/6.png"
CANVAS = (3840, 3072)
OPENING = (112, 100, 1720, 1118)
ENDING = (1740, 2040, 3728, 2958)
PAPER = "#f0ecde"
INK = "#252e29"
ACCENT = "#4e6157"
RULE = "#a19a83"


def render(output: Path, preflight: bool) -> None:
    """Measure the two reading blocks and all labels before loading the art."""
    english = load_translation(PASSAGE)
    split = english.index(" Upon their arrival as suppliants")
    page = Image.new("RGB", CANVAS)
    draw = ImageDraw.Draw(page)
    opening = measure(
        draw, "opening English", (176, 410, 1656, 1076), english[:split],
        BODY_FONT, (55, 55), INK,
    )
    ending = measure(
        draw, "closing English", (1804, 2163, 3664, 2752), english[split + 1:],
        BODY_FONT, (55, 55), INK,
    )
    joined = " ".join(field.fit.text.replace("\n", " ") for field in (opening, ending))
    if joined != english:
        raise RuntimeError("Wrapped reading differs from the complete corpus text")

    fields = (
        measure(draw, "passage and place", (176, 148, 1656, 220),
                f"PAUSANIAS {PASSAGE}   /   MARATHON, EASTERN ATTICA",
                TITLE_FONT, (35, 32), ACCENT),
        measure(draw, "title", (171, 232, 1656, 358), "The spring of Macaria",
                DISPLAY_FONT, (112, 100), INK),
        measure(draw, "opening order", (176, 357, 1656, 408), "I",
                TITLE_FONT, (31, 30), ACCENT),
        opening,
        measure(draw, "continuation order", (1804, 2091, 3664, 2155), "II",
                TITLE_FONT, (31, 30), ACCENT),
        ending,
        measure(draw, "spring caption", (1804, 2790, 3664, 2912),
                "An interpretive view of Megalo Mati and the Schinias wetland. "
                "The spring is commonly identified with Pausanias’s Macaria.",
                BODY_FONT, (40, 38), ACCENT),
    )

    if not preflight:
        if output.exists():
            raise FileExistsError(output)
        with crop_to_fill(ART, CANVAS) as art:
            page.paste(art)
        for panel in (OPENING, ENDING):
            draw.rectangle(panel, fill=PAPER, outline=RULE, width=2)
        draw.line((1818, 2768, 2098, 2768), fill=RULE, width=2)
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
    options = parser.parse_args()
    render(options.output, options.preflight)
