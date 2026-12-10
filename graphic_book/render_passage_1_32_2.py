#!/usr/bin/env python3
"""Typeset four views of Attic mountain cult sites around the exported passage."""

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

PASSAGE = "1.32.2"
ART_DIRECTORY = ROOT / "graphic_book/assets/generated/1_32_2"
OUTPUT = ROOT / "graphic_book/images/1/32/2.png"
CANVAS = (3840, 3200)
PLATE_SIZE = (1752, 900)
PAPER = "#f4eee4"
INK = "#28251f"
ACCENT = "#734637"
RULE = "#b39e87"

PLATES = (
    ("pentelicus", "I. Pentelicus", "NORTHEAST OF ATHENS", 112, 365),
    ("hymettus", "II. Hymettus", "SOUTHEAST OF ATHENS", 1976, 365),
    ("parnes", "III. Parnes", "NORTHWEST OF ATHENS", 112, 1615),
    ("anchesmus", "IV. Anchesmus", "TOURKOVOUNIA (PROPOSED)", 1976, 1615),
)


def render(output: Path, preflight: bool) -> None:
    """Fit every local field before painting or saving the page."""
    english = load_translation(PASSAGE)
    starts = (
        0,
        english.index("; upon Hymettus") + 2,
        english.index("On Parnes there is"),
        english.index("Also, there is Mount Anchesmus"),
    )
    ends = (*starts[1:], len(english))
    parts = [english[start:end].rstrip(" ") for start, end in zip(starts, ends)]
    page = Image.new("RGB", CANVAS, PAPER)
    draw = ImageDraw.Draw(page)
    headings = [
        measure(draw, "passage identifier", (100, 77, 2200, 144),
                f"PAUSANIAS  {PASSAGE}  ·  ATTICA", TITLE_FONT, (39, 39), ACCENT),
        measure(draw, "page title", (100, 155, 3728, 306),
                "Gods on the Attic heights", DISPLAY_FONT, (110, 110), INK),
    ]
    captions = [measure(draw, "reconstruction note", (100, 3074, 3728, 3170),
                         "Conjectural views. The paved altar on Hymettus draws on the excavated open-air sanctuary.",
                         BODY_FONT, (42, 42), ACCENT)]
    readings = []
    for (stem, name, location, x, y), part in zip(PLATES, parts, strict=True):
        foot = y + PLATE_SIZE[1]
        right = x + PLATE_SIZE[0]
        headings.append(measure(draw, f"{stem} heading", (x - 12, foot + 10, x + 865, foot + 102),
                                name, DISPLAY_FONT, (62, 62), INK))
        headings.append(measure(draw, f"{stem} orientation", (x + 875, foot + 24, right, foot + 98),
                                location, TITLE_FONT, (35, 35), ACCENT))
        reading_bottom = 1595 if y == 365 else 3020
        readings.append(measure(draw, f"{stem} English", (x - 12, foot + 110, right, reading_bottom),
                                part, BODY_FONT, (57, 57), INK))

    reconstructed = " ".join(field.fit.text.replace("\n", " ") for field in readings)
    if reconstructed != english:
        raise RuntimeError("The four readings do not reproduce the exact exported English")

    fields = [*headings, *readings, *captions]
    if not preflight:
        if output.exists():
            raise FileExistsError(output)
        for stem, _, _, x, y in PLATES:
            with crop_to_fill(ART_DIRECTORY / f"{stem}.png", PLATE_SIZE) as painting:
                page.paste(painting, (x, y))
        draw.line((112, 330, 3727, 330), fill=RULE, width=3)
        draw.line((112, 3062, 3727, 3062), fill=RULE, width=3)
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
