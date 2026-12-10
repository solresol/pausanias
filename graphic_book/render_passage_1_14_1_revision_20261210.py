#!/usr/bin/env python3
"""Render the Enneakrounos replacement separately from the accepted image."""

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

PASSAGE = "1.14.1"
ART = ROOT / "graphic_book/assets/generated/1_14_1/revisions/2026-12-10/fountain.png"
OUTPUT = ROOT / "graphic_book/output/replacements/1_14_1/2026-12-10/candidate.png"
CANVAS = (3840, 3000)
PANEL = (2048, 106, 3788, 1390)
PAPER = "#f2eee4"
RULE = "#aa927a"
INK = "#282824"
ACCENT = "#41504b"


def render(output: Path, preflight: bool) -> None:
    """Fit the entire reading and its context before saving a noncanonical PNG."""
    if output.resolve().is_relative_to((ROOT / "graphic_book/images").resolve()):
        raise ValueError("Replacement previews belong outside the canonical image tree")
    english = load_translation(PASSAGE)
    page = Image.new("RGB", CANVAS, PAPER)
    draw = ImageDraw.Draw(page)
    reading = measure(draw, "complete English", (2080, 359, 3756, 1165), english,
                      BODY_FONT, (58, 58), INK)
    if reading.fit.text.replace("\n", " ") != english:
        raise RuntimeError("The measured reading differs from the exact exported English")
    fields = (
        measure(draw, "passage identifier", (2080, 146, 3756, 219),
                f"PAUSANIAS  {PASSAGE}  ·  ATHENS", TITLE_FONT, (41, 41), ACCENT),
        measure(draw, "title", (2080, 224, 3756, 345), "The Nine-Spouted Spring",
                DISPLAY_FONT, (91, 91), INK),
        reading,
        measure(draw, "historical orientation", (2080, 1190, 3756, 1340),
                "An imagined view of Enneakrounos and the temples above it. "
                "The precise location of the fountain is disputed.",
                BODY_FONT, (42, 42), ACCENT),
    )
    if not preflight:
        if output.exists():
            raise FileExistsError(output)
        with crop_to_fill(ART, CANVAS) as painting:
            page.paste(painting)
        draw.rectangle(PANEL, fill=PAPER, outline=RULE, width=2)
        draw.line((2092, 1175, 2408, 1175), fill=RULE, width=3)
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
