#!/usr/bin/env python3
"""Render Pausanias 1.31.5 from the approved English and two raster plates."""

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

PASSAGE = "1.31.5"
ASSETS = ROOT / "graphic_book/assets/generated/1_31_5"
OUTPUT = ROOT / "graphic_book/images/1/31/5.png"
CANVAS = (3840, 2720)
ART = (1620, 0, 3840, 1810)
MAP = (120, 420, 1520, 1680)
PAPER = "#f2eee3"
INK = "#252d32"
ACCENT = "#374e64"
RULE = "#a7a89c"

# Plate pixels come from the same Web Mercator window as the relief component.
WEST, EAST, NORTH = 23.435, 24.270, 38.420
PLACES = (
    ("Amarynthos", 23.9091, 38.3870),
    ("Athmonon", 23.7880, 38.0466),
    ("Athens", 23.7260, 37.9715),
    ("Myrrhinous", 23.9661, 37.8778),
)


def project(lon: float, lat: float) -> tuple[int, int]:
    """Map geographic coordinates to the displayed terrain plate."""
    from graphic_book.render_passage_1_31_1_relief import mercator

    left, top = mercator(WEST, NORTH)
    right, _ = mercator(EAST, NORTH)
    x, y = mercator(lon, lat)
    scale = (MAP[2] - MAP[0]) / (right - left)
    return round(MAP[0] + (x - left) * scale), round(MAP[1] + (y - top) * scale)


def render(output: Path, preflight: bool) -> None:
    """Measure every field before reading the art or writing an output file."""
    english = load_translation(PASSAGE)
    split = english.index(" The site called Kolainis")
    page = Image.new("RGB", CANVAS, PAPER)
    surface = ImageDraw.Draw(page)

    first = measure(surface, "English, left column", (115, 1984, 1840, 2647),
                    english[:split], BODY_FONT, (56, 56), INK)
    second = measure(surface, "English, right column", (1980, 1984, 3715, 2647),
                     english[split + 1:], BODY_FONT, (56, 56), INK)
    if " ".join(field.fit.text.replace("\n", " ") for field in (first, second)) != english:
        raise RuntimeError("The arranged English differs from the export")

    fields = [
        measure(surface, "passage and region", (110, 79, 1520, 144),
                "PAUSANIAS  1.31.5  ·  ATTICA AND EUBOEA", TITLE_FONT, (40, 40), ACCENT),
        measure(surface, "title", (110, 147, 1520, 398),
                "Amarysia across\nthe gulf", DISPLAY_FONT, (98, 98), INK),
        measure(surface, "gulf label", (487, 535, 908, 596),
                "EUBOEAN GULF", TITLE_FONT, (32, 32), INK),
        measure(surface, "map note", (110, 1702, 1520, 1808),
                "North up · Modern terrain (Mapzen)\nAncient deme locations are approximate.",
                BODY_FONT, (37, 37), ACCENT),
        measure(surface, "scene caption", (1620, 1826, 3720, 1930),
                "Reconstruction of a festival gathering at the sanctuary of Artemis Amarysia, Amarynthos.",
                BODY_FONT, (41, 41), ACCENT),
        first,
        second,
    ]
    labels = []
    for name, lon, lat in PLACES:
        x, y = project(lon, lat)
        box = (x + 18, y - 31, MAP[2] - 12, y + 40)
        field = measure(surface, name, box, name, BODY_FONT, (38, 38), INK)
        labels.append((x, y, field))

    if not preflight:
        if output.exists():
            raise FileExistsError(output)
        with crop_to_fill(ASSETS / "amarynthos_festival.png", (ART[2] - ART[0], ART[3] - ART[1])) as plate:
            page.paste(plate, ART[:2])
        with Image.open(ASSETS / "euboean_gulf_relief.png") as relief:
            if relief.size != (MAP[2] - MAP[0], MAP[3] - MAP[1]):
                raise ValueError("Relief size differs from the coordinate window")
            page.paste(relief, MAP[:2])
        surface.rectangle(MAP, outline=RULE, width=2)
        surface.line((120, 1955, 3719, 1955), fill=RULE, width=2)
        for x, y, field in labels:
            left, top, right, bottom = field.fit.text_bbox
            surface.rectangle((left - 8, top - 7, right + 9, bottom + 7), fill=PAPER)
            surface.ellipse((x - 8, y - 8, x + 8, y + 8), fill=INK, outline=PAPER, width=3)
        for field in fields + [record[2] for record in labels]:
            field.draw(surface)
        output.parent.mkdir(parents=True, exist_ok=True)
        page.save(output, dpi=(300, 300))

    print(f"{PASSAGE}: {len(english)} characters, {len(english.split())} words, "
          f"SHA-256 {hashlib.sha256(english.encode()).hexdigest()}")
    for field in fields + [record[2] for record in labels]:
        fit = field.fit
        print(f"{fit.name}: {fit.font_size} px, {len(fit.text.splitlines())} line(s), "
              f"ink {fit.text_bbox}, target {fit.rect}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight", action="store_true")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    arguments = parser.parse_args()
    render(arguments.output, arguments.preflight)
