#!/usr/bin/env python3
"""Render the handoff of the concealed offerings at Prasiai."""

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

PASSAGE = "1.31.2"
ASSETS = ROOT / "graphic_book/assets/generated/1_31_2"
OUTPUT = ROOT / "graphic_book/images/1/31/2.png"
CANVAS = (3840, 2560)
PAINTING = (3840, 2270)
READING_PAPER = (0, 0, 1696, 1186)
PAPER, INK, ACCENT, RULE = "#f1ebdd", "#242a29", "#733e36", "#b7aa96"


def render(output: Path, preflight: bool) -> None:
    """Measure all lettering and render only when the full export fits."""
    english = load_translation(PASSAGE)
    page = Image.new("RGB", CANVAS, PAPER)
    surface = ImageDraw.Draw(page)
    reading = measure(surface, "complete English", (98, 319, 1634, 1170),
                      english, BODY_FONT, (55, 55), INK)
    if reading.fit.text.replace("\n", " ") != english:
        raise ValueError("Wrapped English differs from the complete export")
    fields = (
        measure(surface, "passage and region", (98, 78, 1634, 148),
                f"PAUSANIAS {PASSAGE}   ·   EASTERN ATTICA", TITLE_FONT, (37, 37), ACCENT),
        measure(surface, "title", (94, 159, 1634, 284),
                "From Prasiai to Delos", DISPLAY_FONT, (106, 106), INK),
        reading,
        measure(surface, "reconstruction caption", (98, 2293, 3742, 2360),
                "Reconstruction of the handoff at Prasiai, on the bay of modern Porto Rafti.",
                BODY_FONT, (42, 42), INK),
        measure(surface, "route heading", (98, 2409, 3742, 2464),
                "RELAY AS TOLD BY PAUSANIAS", TITLE_FONT, (32, 32), ACCENT),
        measure(surface, "route", (98, 2464, 3742, 2536),
                "Hyperboreans  →  Arimaspians  →  Issedones  →  Scythians  →  Sinope  →  "
                "Prasiai (via Greece)  →  Delos (by the Athenians)",
                BODY_FONT, (49, 49), INK),
    )

    if not preflight:
        if output.exists():
            raise FileExistsError(output)
        with crop_to_fill(ASSETS / "prasiai.png", PAINTING) as painting:
            page.paste(painting, (0, 0))
        surface.rectangle(READING_PAPER, fill=PAPER)
        surface.line((110, 293, 1608, 293), fill=RULE, width=2)
        surface.line((110, 2385, 3730, 2385), fill=RULE, width=2)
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
