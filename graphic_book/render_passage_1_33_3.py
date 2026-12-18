#!/usr/bin/env python3
"""Render a study of Pausanias's cult statue of Nemesis."""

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

PASSAGE = "1.33.3"
ASSETS = ROOT / "graphic_book/assets/generated/1_33_3"
OUTPUT = ROOT / "graphic_book/images/1/33/3.png"
CANVAS = (4200, 3000)
PORTRAIT = (1008, 100, 2900, 2900)
READING = (3052, 557, 4016, 2726)
PAPER = "#eee8dc"
INK = "#292523"
MUTED = "#55433c"
RULE = "#9c7b63"


def render(output: Path, preflight: bool) -> None:
    """Fit all local type before opening or drawing the artwork."""
    english = load_translation(PASSAGE)
    page = Image.new("RGB", CANVAS, PAPER)
    surface = ImageDraw.Draw(page)

    reading = measure(surface, "English", READING, english, BODY_FONT, (63, 63), INK)
    if reading.fit.text.replace("\n", " ") != english:
        raise RuntimeError("Wrapped text differs from the full exported translation")

    fields = (
        measure(surface, "Passage ID", (130, 531, 894, 615), f"PAUSANIAS  {PASSAGE}",
                TITLE_FONT, (44, 44), MUTED),
        measure(surface, "Title", (130, 696, 894, 1003), "The image\nof Nemesis",
                DISPLAY_FONT, (117, 117), INK),
        measure(surface, "Location", (130, 1860, 894, 2010),
                "RHAMNUS\nNORTHEASTERN ATTICA", TITLE_FONT, (37, 37), MUTED),
        measure(surface, "Reconstruction caption", (130, 2057, 894, 2694),
                "Reconstruction of the cult statue, c. 430–420 BCE. Its crown and bowl "
                "follow Pausanias’s description. The sculpture is generally attributed "
                "to Agoracritus.", BODY_FONT, (46, 46), INK),
        reading,
    )

    if not preflight:
        if output.exists():
            raise FileExistsError(output)
        x0, y0, x1, y1 = PORTRAIT
        surface.rectangle((x0 - 3, y0 - 3, x1 + 2, y1 + 2), fill=RULE)
        with crop_to_fill(ASSETS / "nemesis.png", (x1 - x0, y1 - y0)) as plate:
            page.paste(plate, (x0, y0))
        surface.line((142, 654, 340, 654), fill=RULE, width=3)
        surface.line((3064, 507, 3262, 507), fill=RULE, width=3)
        for field in fields:
            field.draw(surface)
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
