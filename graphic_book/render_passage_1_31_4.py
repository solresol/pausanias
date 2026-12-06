#!/usr/bin/env python3
"""Render the temple altars of Phlya described in Pausanias 1.31.4."""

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

PASSAGE = "1.31.4"
ASSETS = ROOT / "graphic_book/assets/generated/1_31_4"
OUTPUT = ROOT / "graphic_book/images/1/31/4.png"
CANVAS = (3840, 2670)
ART_TOP = 765
READING = (1476, 77, 3720, 618)
PAPER = "#f2ece2"
INK = "#292925"
ACCENT = "#754d44"
RULE = "#b3a293"


def render(output: Path, preflight: bool) -> None:
    """Measure the complete reading before opening the art or saving a page."""
    english = load_translation(PASSAGE)
    page = Image.new("RGB", CANVAS, PAPER)
    surface = ImageDraw.Draw(page)
    reading = measure(surface, "complete English", READING, english, BODY_FONT, (56, 56), INK)
    if reading.fit.text.replace("\n", " ") != english:
        raise ValueError("The wrapped reading differs from the exported English")

    left, right = 113, 1335
    fields = (
        measure(surface, "passage and region", (left, 87, right, 152),
                f"PAUSANIAS  {PASSAGE}  ·  ATTICA", TITLE_FONT, (41, 41), ACCENT),
        measure(surface, "title", (left, 190, right, 323),
                "Altars of Phlya", DISPLAY_FONT, (103, 103), INK),
        measure(surface, "Phlya location", (left, 366, right, 441),
                "Phlya · near Chalandri", BODY_FONT, (43, 43), INK),
        measure(surface, "Myrrhinous location", (left, 443, right, 518),
                "Myrrhinous · at Merenda", BODY_FONT, (43, 43), INK),
        measure(surface, "Athmonon location", (left, 520, right, 595),
                "Athmonon · modern Marousi", BODY_FONT, (43, 43), INK),
        reading,
        measure(surface, "illustration caption", (1476, 653, 3720, 727),
                "Reconstruction of Phlya’s second temple. Altar forms and placement are conjectural.",
                BODY_FONT, (40, 40), ACCENT),
    )

    if not preflight:
        if output.exists():
            raise FileExistsError(output)
        with crop_to_fill(ASSETS / "phlya_temple.png", (CANVAS[0], CANVAS[1] - ART_TOP)) as plate:
            page.paste(plate, (0, ART_TOP))
        surface.line((1413, 106, 1413, 575), fill=RULE, width=2)
        surface.line((1488, 635, 1728, 635), fill=RULE, width=2)
        for field in fields:
            field.draw(surface)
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
    arguments = parser.parse_args()
    render(arguments.output, arguments.preflight)
