#!/usr/bin/env python3
"""Render the Attic mountains from the complete Pausanias corpus export."""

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

PASSAGE = "1.32.1"
ART = ROOT / "graphic_book/assets/generated/1_32_1/attic_mountains.png"
OUTPUT = ROOT / "graphic_book/images/1/32/1.png"
CANVAS = (3840, 2560)
PAPER = "#f3eee4"
INK = "#25282d"
ACCENT = "#424b57"
RULE = "#b8aa9a"
PANEL = (539, 1578, 3301, 2560)
TRANSLATION = (630, 1804, 3210, 2423)
LABELS = (
    ("Parnes", (615, 374, 830, 445)),
    ("Pentelicon", (3180, 426, 3468, 497)),
)


def render(output: Path, preflight: bool) -> None:
    """Measure all lettering and optionally composite the reviewed painting."""
    english = load_translation(PASSAGE)
    page = Image.new("RGB", CANVAS)
    draw = ImageDraw.Draw(page)
    reading = measure(draw, "complete English", TRANSLATION, english,
                      BODY_FONT, (57, 55), INK)
    if reading.fit.text.replace("\n", " ") != english:
        raise RuntimeError("Wrapped text differs from the exact exported English")

    fields = [
        measure(draw, "passage identifier", (630, 1621, 3210, 1686),
                f"PAUSANIAS  {PASSAGE}  ·  ATTICA", TITLE_FONT, (39, 39), ACCENT),
        measure(draw, "title", (630, 1686, 3210, 1801), "From the slopes of Hymettus",
                DISPLAY_FONT, (90, 90), INK),
        reading,
        measure(draw, "orientation caption", (630, 2450, 3210, 2524),
                "Interpretive view north from Hymettus across the Athenian plain.",
                BODY_FONT, (41, 41), ACCENT),
    ]
    labels = [
        measure(draw, f"{title} label", box, title, TITLE_FONT, (40, 40), INK)
        for title, box in LABELS
    ]
    if not preflight:
        if output.exists():
            raise FileExistsError(output)
        with crop_to_fill(ART, CANVAS) as painting:
            page.paste(painting)
        draw.rectangle(PANEL, fill=PAPER)
        draw.line((PANEL[0], PANEL[1], PANEL[2], PANEL[1]), fill=RULE, width=3)
        draw.line((642, 2437, 920, 2437), fill=RULE, width=3)
        for label in labels:
            draw.rectangle(label.fit.rect, fill=PAPER)
            label.draw(draw)
        for field in fields:
            field.draw(draw)
        output.parent.mkdir(parents=True, exist_ok=True)
        page.save(output, dpi=(300, 300))

    print(f"{PASSAGE}: {len(english)} characters, {len(english.split())} words, "
          f"SHA-256 {hashlib.sha256(english.encode()).hexdigest()}")
    for field in [*fields, *labels]:
        fit = field.fit
        print(f"{fit.name}: {fit.font_size} px, {len(fit.text.splitlines())} line(s), "
              f"ink {fit.text_bbox}, target {fit.rect}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight", action="store_true")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    render(args.output, args.preflight)
