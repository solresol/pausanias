#!/usr/bin/env python3
"""Render Pausanias 1.33.7 between two studies of Nemesis."""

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

PASSAGE = "1.33.7"
ASSETS = ROOT / "graphic_book/assets/generated/1_33_7"
OUTPUT = ROOT / "graphic_book/images/1/33/7.png"
CANVAS = (4200, 3000)
PLATES = {
    "rhamnus.png": (72, 260, 1332, 2530),
    "winged.png": (2868, 260, 4128, 2530),
}
PAPER = "#f1ebdf"
INK = "#26282a"
ACCENT = "#504542"
RULE = "#9a8273"


def render(output: Path, preflight: bool) -> None:
    """Measure the reading and captions, then place the two raster plates."""
    english = load_translation(PASSAGE)
    with Image.new("RGB", CANVAS, PAPER) as page:
        surface = ImageDraw.Draw(page)
        reading = measure(
            surface, "reading", (1438, 914, 2762, 2460),
            english, BODY_FONT, (62, 58), INK,
        )
        if reading.fit.text.replace("\n", " ") != english:
            raise RuntimeError("The measured reading differs from the exact corpus translation")
        fields = (
            measure(surface, "passage ID", (1438, 536, 2762, 618),
                    f"PAUSANIAS {PASSAGE} · ATTICA", TITLE_FONT, (39, 39), ACCENT),
            measure(surface, "title", (1438, 652, 2762, 802),
                    "Wings of Nemesis", DISPLAY_FONT, (112, 104), INK),
            reading,
            measure(surface, "Rhamnus heading", (92, 2571, 1300, 2637),
                    "Wingless · Rhamnus", TITLE_FONT, (43, 43), INK),
            measure(surface, "Rhamnus caption", (92, 2648, 1300, 2800),
                    "Reconstruction of the Classical cult image.", BODY_FONT, (39, 39), ACCENT),
            measure(surface, "winged heading", (2878, 2571, 4086, 2637),
                    "Winged · Later type", TITLE_FONT, (43, 43), INK),
            measure(surface, "winged caption", (2878, 2648, 4086, 2800),
                    "Imagined bronze after Roman-period examples.", BODY_FONT, (39, 39), ACCENT),
        )

        if not preflight:
            for name, (left, top, right, bottom) in PLATES.items():
                with crop_to_fill(ASSETS / name, (right - left, bottom - top)) as art:
                    page.paste(art, (left, top))
            surface.line((1450, 853, 2750, 853), fill=RULE, width=2)
            for field in fields:
                field.draw(surface)
            output.parent.mkdir(parents=True, exist_ok=True)
            with output.open("xb") as handle:
                page.save(handle, format="PNG", dpi=(300, 300))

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
