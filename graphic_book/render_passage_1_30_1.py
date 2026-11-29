#!/usr/bin/env python3
"""Render Pausanias 1.30.1 as two facing altar studies."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from dataclasses import asdict
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from graphic_book.render_passage_1_3_2 import crop_to_fill
from graphic_book.render_passage_1_29_15 import measure
from graphic_book_corpus import load_translation
from graphic_book_fonts import BODY_FONT, DISPLAY_FONT, TITLE_FONT

PASSAGE = "1.30.1"
ASSETS = ROOT / "graphic_book/assets/generated/1_30_1"
OUTPUT = ROOT / "graphic_book/images/1/30/1.png"
CANVAS = (3840, 2712)
PAPER = "#f4efe4"
CITY_PAPER = "#eeebe3"
INK = "#252922"
ACADEMY_INK = "#415348"
CITY_INK = "#6a413a"
RULE = "#a1947d"
ACADEMY = (114, 1127, 1844, 2557)
CITY = (1996, 1127, 3726, 2557)
READING = ((105, 593, 1810, 978), (1987, 199, 3727, 1099))


def render(output: Path, preflight: bool, layout_report: Path | None) -> None:
    """Measure every field, verify exact English, and then compose the two plates."""
    english = load_translation(PASSAGE)
    opening, tail = english.split(" The altar within", maxsplit=1)
    city_story = "The altar within" + tail
    page = Image.new("RGB", CANVAS, PAPER)
    draw = ImageDraw.Draw(page)

    first = measure(draw, "translation-academy", READING[0], opening,
                    BODY_FONT, (54, 54), INK)
    second = measure(draw, "translation-city", READING[1], city_story,
                     BODY_FONT, (54, 54), INK)
    reading = (first, second)
    restored = " ".join(field.fit.text.replace("\n", " ") for field in reading)
    if restored != english:
        raise ValueError("The measured lines differ from the complete exported English")

    fields = [
        measure(draw, "passage", (105, 104, 1850, 162),
                f"PAUSANIAS  {PASSAGE}   ·   ATHENS", TITLE_FONT, (33, 33), ACADEMY_INK),
        measure(draw, "title", (99, 250, 1850, 406),
                "Eros and Anteros", DISPLAY_FONT, (124, 116), INK),
        measure(draw, "academy-heading", (105, 517, 1844, 577),
                "AT THE ACADEMY ENTRANCE", TITLE_FONT, (39, 39), ACADEMY_INK),
        first,
        measure(draw, "city-heading", (1987, 104, 3727, 162),
                "WITHIN THE CITY OF ATHENS", TITLE_FONT, (39, 39), CITY_INK),
        second,
        measure(draw, "academy-caption", (105, 2581, 1844, 2668),
                "The altar of Eros outside the Academy, reconstructed.",
                BODY_FONT, (39, 37), ACADEMY_INK),
        measure(draw, "city-caption", (1987, 2581, 3727, 2668),
                "An imagined setting for the city’s altar of Anteros.",
                BODY_FONT, (39, 37), CITY_INK),
    ]

    if not preflight:
        if output.exists():
            raise FileExistsError(output)
        draw.rectangle((1921, 0, CANVAS[0], CANVAS[1]), fill=CITY_PAPER)
        draw.line((1920, 96, 1920, 2657), fill=RULE, width=2)
        for left, right in ((114, 1844), (1996, 3726)):
            draw.line((left, 178, right, 178), fill=RULE, width=2)
        for rectangle, filename in ((ACADEMY, "academy_eros.png"), (CITY, "city_anteros.png")):
            left, top, right, bottom = rectangle
            with crop_to_fill(ASSETS / filename, (right - left, bottom - top)) as plate:
                page.paste(plate, (left, top))
            draw.rectangle((left - 1, top - 1, right, bottom), outline=RULE, width=2)
        for field in fields:
            field.draw(draw)
        output.parent.mkdir(parents=True, exist_ok=True)
        page.save(output, dpi=(300, 300))

    if layout_report is not None:
        audit = {
            "passage": PASSAGE,
            "canvas": CANVAS,
            "english_sha256": hashlib.sha256(english.encode()).hexdigest(),
            "english_words": len(english.split()),
            "art_rectangles": [ACADEMY, CITY],
            "fields": [asdict(field.fit) for field in fields],
        }
        layout_report.write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n",
                                 encoding="utf-8")
    print(f"{PASSAGE}: {len(english.split())} exact words at 54 px, {len(fields)} measured fields")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--preflight", action="store_true")
    parser.add_argument("--layout-report", type=Path)
    arguments = parser.parse_args()
    render(arguments.output, arguments.preflight, arguments.layout_report)
