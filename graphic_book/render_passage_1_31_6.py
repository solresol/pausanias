#!/usr/bin/env python3
"""Render Pausanias 1.31.6 from the export and an Acharnai theatre plate."""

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

PASSAGE = "1.31.6"
ART_SOURCE = ROOT / "graphic_book/assets/generated/1_31_6/acharnai_theatre.png"
OUTPUT = ROOT / "graphic_book/images/1/31/6.png"
CANVAS = (3840, 2780)
ART = (630, 330, 2600, 2630)
READING = (2740, 1040, 3720, 2190)
PAPER = "#f2eee3"
INK = "#262d27"
ACCENT = "#3e5545"
RULE = "#a2a591"


def render(output: Path, preflight: bool) -> None:
    """Fit all lettering before opening the illustration or writing the page."""
    english = load_translation(PASSAGE)
    page = Image.new("RGB", CANVAS, PAPER)
    surface = ImageDraw.Draw(page)
    reading = measure(surface, "English translation", READING, english,
                      BODY_FONT, (62, 60), INK)
    if reading.fit.text.replace("\n", " ") != english:
        raise RuntimeError("The measured translation differs from the exact export")

    fields = [
        measure(surface, "passage identifier", (618, 83, 2600, 149),
                f"PAUSANIAS  {PASSAGE}  ·  NORTHERN ATTICA", TITLE_FONT, (41, 41), ACCENT),
        measure(surface, "title", (618, 147, 2600, 308),
                "Ivy at Acharnai", DISPLAY_FONT, (128, 128), INK),
        measure(surface, "orientation", (2740, 920, 3720, 980),
                "AT THE FOOT OF PARNES", TITLE_FONT, (38, 38), ACCENT),
        reading,
        measure(surface, "illustration credit", (104, 2150, 591, 2209),
                "RECONSTRUCTION", TITLE_FONT, (32, 32), ACCENT),
        measure(surface, "illustration caption", (104, 2215, 591, 2625),
                "The ancient theatre at Acharnai. Ivy evokes the local tradition about Dionysus.",
                BODY_FONT, (39, 39), INK),
    ]

    if not preflight:
        if output.exists():
            raise FileExistsError(output)
        size = (ART[2] - ART[0], ART[3] - ART[1])
        with crop_to_fill(ART_SOURCE, size) as plate:
            page.paste(plate, ART[:2])
        surface.line((2752, 1007, 3072, 1007), fill=RULE, width=3)
        for field in fields:
            field.draw(surface)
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
    arguments = parser.parse_args()
    render(arguments.output, arguments.preflight)
