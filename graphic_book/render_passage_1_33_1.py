#!/usr/bin/env python3
"""Render Pausanias's account of Iphigenia's landfall at Brauron."""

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

PASSAGE = "1.33.1"
ART = ROOT / "graphic_book/assets/generated/1_33_1/brauron_landfall.png"
OUTPUT = ROOT / "graphic_book/images/1/33/1.png"
CANVAS = (4000, 3000)
PLATE_TOP = 850
PAPER = "#f3ede4"
INK = "#262326"
MUTED = "#634845"
RULE = "#b39789"


def render(output: Path, preflight: bool) -> None:
    """Measure every label and both reading blocks before compositing the plate."""
    english = load_translation(PASSAGE)
    opening, continuation = english.split(". They say that she left", 1)
    opening += "."
    continuation = "They say that she left" + continuation

    page = Image.new("RGB", CANVAS, PAPER)
    draw = ImageDraw.Draw(page)
    first = measure(draw, "English opening", (103, 323, 1303, 710),
                    opening, BODY_FONT, (59, 59), INK)
    second = measure(draw, "English continuation", (1460, 323, 3650, 710),
                     continuation, BODY_FONT, (59, 59), INK)
    composed_english = " ".join(field.fit.text.replace("\n", " ") for field in (first, second))
    if composed_english != english:
        raise RuntimeError("Measured text does not reproduce the exact corpus translation")

    fields = (
        measure(draw, "Passage ID", (103, 61, 1400, 125), f"PAUSANIAS {PASSAGE}",
                TITLE_FONT, (40, 40), MUTED),
        measure(draw, "Title", (103, 128, 2850, 298), "Iphigenia at Brauron",
                DISPLAY_FONT, (115, 115), INK),
        measure(draw, "Place", (2990, 205, 3897, 275), "BRAURON / EASTERN ATTICA",
                TITLE_FONT, (42, 42), MUTED),
        first,
        second,
        measure(draw, "Caption", (103, 747, 3897, 824),
                "Imagined landfall at Brauron Bay. The cult image’s appearance is conjectural.",
                BODY_FONT, (43, 43), MUTED),
    )

    if not preflight:
        if output.exists():
            raise FileExistsError(output)
        with crop_to_fill(ART, (CANVAS[0], CANVAS[1] - PLATE_TOP)) as painting:
            page.paste(painting, (0, PLATE_TOP))
        draw.line((115, 301, 3885, 301), fill=RULE, width=2)
        for field in fields:
            field.draw(draw)
        output.parent.mkdir(parents=True, exist_ok=True)
        page.save(output, dpi=(300, 300))

    digest = hashlib.sha256(english.encode()).hexdigest()
    print(f"{PASSAGE} · {len(english)} characters · {len(english.split())} words · SHA-256 {digest}")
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
