#!/usr/bin/env python3
"""Render the reviewed diptych for the Pausanias 1.18.2 replacement."""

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

PASSAGE = "1.18.2"
ART = ROOT / "graphic_book/assets/generated/1_18_2/revisions/2026-12-16"
CANVAS = (4000, 3240)
CHEST = (92, 325, 2330, 2275)
ACROPOLIS = (2380, 325, 3908, 2275)
PAPER = "#f3eee5"
INK = "#25272c"
ACCENT = "#535665"
RULE = "#aba2a0"


def render(output: Path | None, preflight: bool) -> None:
    """Set both readings exactly and restrict rendering to an isolated proof."""
    english = load_translation(PASSAGE)
    transition = "It was at this very place"
    myth, history = english.split(" " + transition, 1)
    history = transition + history

    page = Image.new("RGB", CANVAS, PAPER)
    draw = ImageDraw.Draw(page)
    first = measure(draw, "English opening", (92, 2470, 2330, 3140),
                    myth, BODY_FONT, (58, 58), INK)
    second = measure(draw, "English continuation", (2380, 2470, 3908, 3003),
                     history, BODY_FONT, (58, 58), INK)
    if " ".join(field.fit.text.replace("\n", " ") for field in (first, second)) != english:
        raise RuntimeError("Measured text does not reproduce the exact corpus translation")
    fields = (
        measure(draw, "Passage ID", (92, 61, 1400, 125), f"PAUSANIAS {PASSAGE}",
                TITLE_FONT, (40, 40), ACCENT),
        measure(draw, "Title", (92, 127, 2860, 295), "Aglauros and the steep ascent",
                DISPLAY_FONT, (105, 105), INK),
        measure(draw, "Place", (3030, 205, 3908, 285), "ATHENS / ACROPOLIS",
                TITLE_FONT, (44, 44), ACCENT),
        measure(draw, "Myth caption", (92, 2312, 2330, 2410),
                "Athena’s chest  ·  A scene from the myth", TITLE_FONT, (43, 43), ACCENT),
        measure(draw, "History caption", (2380, 2312, 3908, 2410),
                "The east slope  ·  An imagined view of 480 BCE", TITLE_FONT, (41, 41), ACCENT),
        first,
        second,
        measure(draw, "Ascent note", (2380, 3034, 3908, 3160),
                "The route of the ascent and the palisade’s form are conjectural.",
                BODY_FONT, (42, 42), ACCENT),
    )

    if not preflight:
        if output is None:
            raise ValueError("Specify an isolated candidate path with --output")
        if output.resolve().is_relative_to(ROOT / "graphic_book/images"):
            raise ValueError("The review candidate must be outside the canonical page tree")
        if output.exists():
            raise FileExistsError(output)
        for name, box in (("athenas_chest.png", CHEST), ("east_slope.png", ACROPOLIS)):
            left, top, right, bottom = box
            with crop_to_fill(ART / name, (right - left, bottom - top)) as painting:
                page.paste(painting, (left, top))
        draw.line((104, 2435, 3896, 2435), fill=RULE, width=2)
        for field in fields:
            field.draw(draw)
        output.parent.mkdir(parents=True, exist_ok=True)
        page.save(output, dpi=(300, 300))

    print(f"{PASSAGE} · {len(english)} characters · {len(english.split())} words · "
          f"SHA-256 {hashlib.sha256(english.encode()).hexdigest()}")
    for field in fields:
        fit = field.fit
        print(f"{fit.name}: {fit.font_size} px, {len(fit.text.splitlines())} lines, "
              f"ink {fit.text_bbox}, target {fit.rect}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    render(args.output, args.preflight)
