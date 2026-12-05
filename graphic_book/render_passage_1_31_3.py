#!/usr/bin/env python3
"""Render the two Attic burial places described in Pausanias 1.31.3."""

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

PASSAGE = "1.31.3"
ASSETS = ROOT / "graphic_book/assets/generated/1_31_3"
OUTPUT = ROOT / "graphic_book/images/1/31/3.png"
CANVAS = (3840, 3240)
LAMPTRAE = (118, 236, 3722, 1486)
POTAMOI = (1292, 2043, 3722, 3120)
READING = (118, 1614, 3440, 2023)
PAPER, INK, ACCENT, RULE = "#f0ede4", "#25302d", "#65504e", "#b6aba1"


def render(output: Path, preflight: bool) -> None:
    """Verify every text field before loading the paintings or saving the page."""
    english = load_translation(PASSAGE)
    page = Image.new("RGB", CANVAS, PAPER)
    surface = ImageDraw.Draw(page)
    reading = measure(surface, "complete English", READING, english, BODY_FONT, (59, 59), INK)
    if reading.fit.text.replace("\n", " ") != english:
        raise ValueError("The wrapped reading differs from the exported English")
    fields = (
        measure(surface, "title", (118, 71, 2420, 205), "Two graves in Attica",
                DISPLAY_FONT, (107, 107), INK),
        measure(surface, "passage ID", (2844, 114, 3722, 182), f"PAUSANIAS  {PASSAGE}",
                TITLE_FONT, (41, 41), ACCENT),
        measure(surface, "Lamptrae label", (118, 1503, 821, 1575), "Cranaus at Lamptrae",
                TITLE_FONT, (44, 44), ACCENT),
        measure(surface, "Lamptrae caption", (849, 1503, 3722, 1575),
                "An imagined grave in the southern foothills of Hymettus.",
                BODY_FONT, (44, 44), INK),
        reading,
        measure(surface, "Potamoi label", (118, 2269, 1170, 2355), "Ion at Potamoi",
                DISPLAY_FONT, (64, 64), ACCENT),
        measure(surface, "Potamoi caption", (118, 2371, 1170, 2615),
                "The coastal hills north of Thorikos. Both tomb forms and their precise sites are conjectural.",
                BODY_FONT, (45, 45), INK),
    )

    if not preflight:
        if output.exists():
            raise FileExistsError(output)
        for name, box in (("lamptrae", LAMPTRAE), ("potamoi", POTAMOI)):
            left, top, right, bottom = box
            with crop_to_fill(ASSETS / f"{name}.png", (right - left, bottom - top)) as plate:
                page.paste(plate, (left, top))
        surface.line((130, 1593, 3710, 1593), fill=RULE, width=2)
        surface.line((130, 2240, 350, 2240), fill=ACCENT, width=3)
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
    args = parser.parse_args()
    render(args.output, args.preflight)
