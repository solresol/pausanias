#!/usr/bin/env python3
"""Render Pausanias 1.32.4 with the Marathon nocturne and a museum photograph."""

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

PASSAGE = "1.32.4"
ASSETS = ROOT / "graphic_book/assets/generated/1_32_4"
OUTPUT = ROOT / "graphic_book/images/1/32/4.png"
CANVAS = (3840, 2900)
NIGHT_SIZE = (2240, 2900)
HELMET_ORIGIN = (2340, 348)
HELMET_SIZE = (1376, 950)
READING = (2340, 1582, 3716, 2830)
PAPER = "#eee8db"
INK = "#252521"
ACCENT = "#50554d"
RULE = "#a6a294"
MOONLIGHT = "#eee9d9"


def render(output: Path, preflight: bool) -> None:
    """Measure and verify all text before loading either art layer."""
    english = load_translation(PASSAGE)
    page = Image.new("RGB", CANVAS, PAPER)
    draw = ImageDraw.Draw(page)
    reading = measure(draw, "complete English", READING, english,
                      BODY_FONT, (59, 57), INK)
    if reading.fit.text.replace("\n", " ") != english:
        raise RuntimeError("The measured English differs from the corpus export")

    fields = [
        measure(draw, "passage ID and location", (2340, 96, 3716, 162),
                f"PAUSANIAS {PASSAGE}  /  EASTERN ATTICA", TITLE_FONT, (38, 38), ACCENT),
        measure(draw, "title", (2339, 186, 3716, 320),
                "Marathon after dark", DISPLAY_FONT, (105, 102), INK),
        measure(draw, "object caption", (2340, 1313, 3716, 1381),
                "Miltiades’ bronze helmet, dedicated at Olympia", TITLE_FONT, (41, 38), INK),
        measure(draw, "monument note", (2340, 1381, 3716, 1443),
                "His Marathon monument has no secure identification.", BODY_FONT, (36, 36), ACCENT),
        measure(draw, "photograph attribution", (2340, 1444, 3716, 1541),
                "Ken Russell Salvador · cropped · CC BY 2.0\n"
                "creativecommons.org/licenses/by/2.0", BODY_FONT, (29, 29), ACCENT),
        reading,
        measure(draw, "night scene caption", (95, 2670, 2040, 2780),
                "Marathon plain. An imagined view of the sounds Pausanias reports.",
                BODY_FONT, (40, 40), MOONLIGHT),
    ]

    if not preflight:
        if output.exists():
            raise FileExistsError(output)
        with crop_to_fill(ASSETS / "marathon_night.png", NIGHT_SIZE) as night:
            page.paste(night, (0, 0))
        with crop_to_fill(ASSETS / "miltiades_helmet.jpg", HELMET_SIZE) as helmet:
            page.paste(helmet, HELMET_ORIGIN)
        draw.line((2352, 1555, 3704, 1555), fill=RULE, width=2)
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
