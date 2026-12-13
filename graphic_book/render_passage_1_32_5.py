#!/usr/bin/env python3
"""Render the Marathon ploughman and the complete reading of Pausanias 1.32.5."""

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

PASSAGE = "1.32.5"
ASSETS = ROOT / "graphic_book/assets/generated/1_32_5"
OUTPUT = ROOT / "graphic_book/images/1/32/5.png"
CANVAS = (3840, 3120)
ART_SIZE = (3840, 2250)
READING = (1420, 2316, 3704, 3050)
PAPER = "#29312b"
INK = "#f5edda"
ACCENT = "#e3c999"
RULE = "#9b8969"


def render(output: Path, preflight: bool) -> None:
    """Fit every field before loading the painting or writing a PNG."""
    english = load_translation(PASSAGE)
    page = Image.new("RGB", CANVAS, PAPER)
    draw = ImageDraw.Draw(page)
    reading = measure(draw, "complete English", READING, english,
                      BODY_FONT, (59, 55), INK)
    if reading.fit.text.replace("\n", " ") != english:
        raise RuntimeError("Measured English differs from the corpus export")

    fields = (
        measure(draw, "passage ID and region", (122, 2322, 1295, 2393),
                f"PAUSANIAS {PASSAGE}  /  EASTERN ATTICA", TITLE_FONT, (38, 36), ACCENT),
        measure(draw, "title", (118, 2435, 1290, 2730),
                "Echetlaeus\nat Marathon", DISPLAY_FONT, (117, 108), INK),
        measure(draw, "painting caption", (122, 2802, 1215, 3014),
                "The ploughman’s appearance at the battle of Marathon, 490 BCE. "
                "An imagined view of the local story.", BODY_FONT, (44, 42), ACCENT),
        reading,
    )

    if not preflight:
        if output.exists():
            raise FileExistsError(output)
        with crop_to_fill(ASSETS / "echetlaeus.png", ART_SIZE) as art:
            page.paste(art, (0, 0))
        draw.line((0, ART_SIZE[1], CANVAS[0], ART_SIZE[1]), fill=RULE, width=4)
        draw.line((1355, 2330, 1355, 3050), fill=RULE, width=2)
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
