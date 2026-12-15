#!/usr/bin/env python3
"""Render the Great Marsh and Pan's cave around the verified English reading."""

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

PASSAGE = "1.32.7"
ART = ROOT / "graphic_book/assets/generated/1_32_7"
OUTPUT = ROOT / "graphic_book/images/1/32/7.png"
CANVAS = (4200, 3000)
MARSH_PLATE = (88, 350, 1548, 2750)
CAVE_PLATE = (2664, 350, 4112, 2750)
READING = (1586, 648, 2626, 2522)
PAPER = "#f3eee2"
INK = "#222c29"
ACCENT = "#455a52"
RULE = "#a39b87"


def render(output: Path, preflight: bool) -> None:
    """Verify all type before opening the two separately composed paintings."""
    english = load_translation(PASSAGE)
    page = Image.new("RGB", CANVAS, PAPER)
    draw = ImageDraw.Draw(page)
    reading = measure(draw, "English", READING, english, BODY_FONT, (60, 57), INK)
    if reading.fit.text.replace("\n", " ") != english:
        raise RuntimeError("The typeset text differs from the complete corpus translation")

    fields = (
        measure(draw, "passage", (76, 74, 1536, 143), f"PAUSANIAS {PASSAGE}",
                TITLE_FONT, (42, 39), ACCENT),
        measure(draw, "title", (76, 150, 2626, 301), "The marsh and the cave",
                DISPLAY_FONT, (116, 110), INK),
        measure(draw, "location", (2652, 221, 4112, 300), "MARATHON  /  EASTERN ATTICA",
                TITLE_FONT, (41, 37), ACCENT),
        reading,
        measure(draw, "marsh location", (76, 2775, 1548, 2836), "The Great Marsh at Schinias",
                TITLE_FONT, (45, 42), INK),
        measure(draw, "marsh caption", (76, 2842, 1548, 2948),
                "Interpretive view of the outflow to Marathon Bay.", BODY_FONT, (42, 40), ACCENT),
        measure(draw, "cave location", (2652, 2775, 4130, 2836), "Pan’s cave at Oinoe",
                TITLE_FONT, (45, 42), INK),
        measure(draw, "cave caption", (2652, 2842, 4130, 2948),
                "Interpretive view with natural pools and dripstone.", BODY_FONT, (42, 40), ACCENT),
    )

    if not preflight:
        if output.exists():
            raise FileExistsError(output)
        for name, box in (("great_marsh.png", MARSH_PLATE), ("pan_cave.png", CAVE_PLATE)):
            left, top, right, bottom = box
            with crop_to_fill(ART / name, (right - left, bottom - top)) as painting:
                page.paste(painting, (left, top))
            draw.rectangle((left - 2, top - 2, right + 1, bottom + 1), outline=RULE, width=2)
        draw.line((88, 315, 4112, 315), fill=RULE, width=2)
        draw.line((1598, 624, 1770, 624), fill=RULE, width=3)
        for field in fields:
            field.draw(draw)
        output.parent.mkdir(parents=True, exist_ok=True)
        page.save(output, dpi=(300, 300))

    digest = hashlib.sha256(english.encode()).hexdigest()
    print(f"{PASSAGE}: {len(english)} characters, {len(english.split())} words, SHA-256 {digest}")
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
