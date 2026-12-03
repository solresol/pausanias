#!/usr/bin/env python3
"""Render an alternate 1.22.1 page without writing to the canonical image tree."""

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

PASSAGE = "1.22.1"
ASSETS = ROOT / "graphic_book/assets/generated/1_22_1/revisions/2026-12-03"
OUTPUT = ROOT / "graphic_book/workflow/review_replacement_1_22_1/candidate.png"
CANONICAL_IMAGES = ROOT / "graphic_book/images"
CANVAS = (3840, 2450)
ATHENS = (120, 328, 2536, 1690)
TROEZEN = (2620, 328, 3720, 1690)
READING = (120, 1892, 3720, 2380)
PAPER, INK, ACCENT, RULE = "#f4f0e9", "#292a2f", "#595464", "#b4a8a4"


def render(output: Path, preflight: bool) -> None:
    """Measure the complete English and all labels before drawing the plates."""
    if output.resolve().is_relative_to(CANONICAL_IMAGES.resolve()):
        raise ValueError("Write the replacement candidate outside the canonical image tree")

    english = load_translation(PASSAGE)
    page = Image.new("RGB", CANVAS, PAPER)
    draw = ImageDraw.Draw(page)
    reading = measure(draw, "complete English", READING, english, BODY_FONT, (65, 65), INK)
    if reading.fit.text.replace("\n", " ") != english:
        raise ValueError("Wrapped English differs from the exported passage")

    fields = (
        measure(draw, "passage and region", (120, 75, 3720, 144),
                f"PAUSANIAS {PASSAGE}   ·   ATHENS AND THE ARGOLID", TITLE_FONT, (38, 38), ACCENT),
        measure(draw, "title", (114, 149, 3720, 302),
                "Hippolytus in Athens and Troezen", DISPLAY_FONT, (113, 113), INK),
        measure(draw, "Athens label", (120, 1702, 2536, 1772),
                "Athens · South Slope of the Acropolis", TITLE_FONT, (40, 40), INK),
        measure(draw, "Athens caption", (120, 1778, 2536, 1868),
                "Reconstruction of the ascent. The forms of Themis’s temple and the tomb are conjectural.",
                BODY_FONT, (36, 36), ACCENT),
        measure(draw, "Troezen label", (2620, 1702, 3720, 1772),
                "Troezen · Northeastern Peloponnese", TITLE_FONT, (40, 40), INK),
        measure(draw, "Troezen caption", (2620, 1778, 3720, 1868),
                "Reconstruction of Hippolytus’s cult precinct.", BODY_FONT, (36, 36), ACCENT),
        reading,
    )

    if not preflight:
        if output.exists():
            raise FileExistsError(output)
        for path, rect in ((ASSETS / "athens.png", ATHENS), (ASSETS / "troezen.png", TROEZEN)):
            left, top, right, bottom = rect
            with crop_to_fill(path, (right - left, bottom - top)) as plate:
                page.paste(plate, (left, top))
            draw.rectangle((left - 1, top - 1, right, bottom), outline=RULE, width=2)

        draw.line((132, 1874, 3708, 1874), fill=RULE, width=2)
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
