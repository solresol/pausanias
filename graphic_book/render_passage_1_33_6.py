#!/usr/bin/env python3
"""Render Pausanias 1.33.6 between two views of the Atlas."""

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

PASSAGE = "1.33.6"
ASSETS = ROOT / "graphic_book/assets/generated/1_33_6"
OUTPUT = ROOT / "graphic_book/images/1/33/6.png"
CANVAS = (4200, 3000)
SPRING = (0, 0, 4200, 1070)
RIDGE = (0, 1910, 4200, 3000)
PAPER = "#f2ecdf"
INK = "#242f2b"
ACCENT = "#4e5c50"
RULE = "#ada58d"


def render(output: Path, preflight: bool) -> None:
    """Measure every text field and check the exact reading before drawing."""
    english = load_translation(PASSAGE)
    opening, separator, continuation = english.partition(" Mount Atlas is indeed ")
    if not separator:
        raise RuntimeError("The two reading columns require a sentence break before Mount Atlas")
    continuation = separator[1:] + continuation

    with Image.new("RGB", CANVAS, PAPER) as page:
        surface = ImageDraw.Draw(page)
        first = measure(surface, "English, first column", (1245, 1215, 2565, 1776),
                        opening, BODY_FONT, (56, 56), INK)
        second = measure(surface, "English, second column", (2675, 1215, 4050, 1776),
                         continuation, BODY_FONT, (56, 56), INK)
        if " ".join(field.fit.text.replace("\n", " ") for field in (first, second)) != english:
            raise RuntimeError("The measured reading differs from the exact corpus translation")

        fields = (
            measure(surface, "passage ID", (150, 1215, 1110, 1282),
                    f"PAUSANIAS  {PASSAGE}", TITLE_FONT, (39, 39), ACCENT),
            measure(surface, "title", (150, 1305, 1090, 1545),
                    "Mount Atlas", DISPLAY_FONT, (120, 114), INK),
            measure(surface, "spring caption", (150, 1093, 4040, 1167),
                    "Above · The reported crocodiles at the muddy spring. The spring’s site is uncertain.",
                    BODY_FONT, (41, 41), ACCENT),
            measure(surface, "ridge caption", (150, 1815, 4040, 1891),
                    "Below · An imagined view of the wooded western Atlas from its Atlantic side.",
                    BODY_FONT, (41, 41), ACCENT),
            first,
            second,
        )

        if not preflight:
            if output.exists():
                raise FileExistsError(output)
            for name, (left, top, right, bottom) in (("spring", SPRING), ("ridge", RIDGE)):
                with crop_to_fill(ASSETS / f"{name}.png", (right - left, bottom - top)) as art:
                    page.paste(art, (left, top))
            surface.line((150, 1192, 4050, 1192), fill=RULE, width=2)
            surface.line((150, 1797, 4050, 1797), fill=RULE, width=2)
            surface.line((1173, 1222, 1173, 1769), fill=RULE, width=2)
            for field in fields:
                field.draw(surface)
            output.parent.mkdir(parents=True, exist_ok=True)
            page.save(output, dpi=(300, 300))

    print(f"{PASSAGE}: {len(english)} characters, {len(english.split())} words, "
          f"SHA-256 {hashlib.sha256(english.encode()).hexdigest()}")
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
