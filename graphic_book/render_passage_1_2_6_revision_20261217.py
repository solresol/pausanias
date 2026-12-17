#!/usr/bin/env python3
"""Render an interpretive replacement for Pausanias's story of Attica's early kings."""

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

PASSAGE = "1.2.6"
ASSETS = ROOT / "graphic_book/assets/generated/1_2_6/revisions/20261217"
CANVAS = (4200, 3000)
ATTHIS = (110, 420, 2350, 1790)
EARTH = (2410, 420, 4090, 1790)
PAPER = "#f1ece5"
INK = "#272729"
MUTED = "#5e494e"
RULE = "#a89491"


def render(output: Path | None) -> None:
    """Measure the entire English reading and render only when given a destination."""
    english = load_translation(PASSAGE)
    split = english.index(" Amphictyon then rose")
    page = Image.new("RGB", CANVAS, PAPER)
    surface = ImageDraw.Draw(page)
    opening = measure(surface, "English opening", (110, 2020, 2350, 2860),
                      english[:split], BODY_FONT, (57, 57), INK)
    closing = measure(surface, "English continuation", (2410, 2020, 4090, 2860),
                      english[split + 1:], BODY_FONT, (57, 57), INK)
    measured = " ".join(field.fit.text.replace("\n", " ") for field in (opening, closing))
    if measured != english:
        raise RuntimeError("Measured blocks do not reproduce the exact corpus English")

    fields = (
        measure(surface, "Passage ID", (110, 83, 1350, 153), f"PAUSANIAS {PASSAGE}",
                TITLE_FONT, (44, 44), MUTED),
        measure(surface, "Title", (110, 168, 2900, 370), "From Actaea to Attica",
                DISPLAY_FONT, (123, 123), INK),
        measure(surface, "Location", (3020, 263, 4090, 345), "ATHENS / ATTIC BASIN",
                TITLE_FONT, (45, 45), MUTED),
        measure(surface, "Atthis caption", (110, 1830, 2350, 1960),
                "Cranaus and Atthis above the Attic basin. An imagined early Athens.",
                BODY_FONT, (45, 45), MUTED),
        measure(surface, "Earth caption", (2410, 1830, 4090, 1960),
                "Earth, Hephaestus and the infant Erichthonius. A mythic scene.",
                BODY_FONT, (45, 45), MUTED),
        opening,
        closing,
    )

    if output is not None:
        if output.exists():
            raise FileExistsError(output)
        image_dir = (ROOT / "graphic_book/images").resolve()
        if output.resolve().is_relative_to(image_dir):
            raise ValueError("Render a replacement candidate outside the canonical page tree")
        for path, (x0, y0, x1, y1) in (
            (ASSETS / "atthis.png", ATTHIS),
            (ASSETS / "earth.png", EARTH),
        ):
            with crop_to_fill(path, (x1 - x0, y1 - y0)) as plate:
                page.paste(plate, (x0, y0))
            surface.line((x0 + 12, 1988, x1 - 12, 1988), fill=RULE, width=3)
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
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--preflight", action="store_true")
    mode.add_argument("--output", type=Path)
    args = parser.parse_args()
    render(args.output)
