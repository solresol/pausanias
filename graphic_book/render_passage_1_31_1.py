#!/usr/bin/env python3
"""Pair the sanctuary at Zoster with the other cult sites in Pausanias 1.31.1."""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from graphic_book.render_passage_1_3_2 import crop_to_fill
from graphic_book.render_passage_1_29_15 import TextField, measure
from graphic_book.render_passage_1_31_1_relief import GROUND_METRES_PER_PIXEL, plate_point
from graphic_book_corpus import load_translation
from graphic_book_fonts import BODY_FONT, DISPLAY_FONT, TITLE_FONT

PASSAGE = "1.31.1"
ASSETS = ROOT / "graphic_book/assets/generated/1_31_1"
OUTPUT = ROOT / "graphic_book/images/1/31/1.png"
CANVAS = (3840, 2560)
PAINTING = (0, 0, 1700, 2350)
RELIEF = (1814, 342, 3714, 1402)
READING = (1814, 1578, 3714, 2460)
PAPER, INK, ACCENT = "#f1eee5", "#243330", "#3f5b56"
RULE, HALO, ZOSTER = "#b0aca0", "#eeeade", "#813f33"

# Gazetteer coordinates refer to the sanctuary at Zoster and to approximate
# settlement areas at the other four locations. Athens is the Acropolis.
PLACES = (
    ("Athens", 23.7257, 37.9715, "right", 205),
    ("Halimous", 23.7321, 37.9060, "left", 245),
    ("Zoster", 23.7737, 37.8100, "left", 215),
    ("Anagyrus", 23.7976, 37.8300, "right", 245),
    ("Prospalta", 23.9124, 37.8484, "right", 245),
    ("Kephale", 23.9964, 37.8118, "right", 220),
)


def prepare_map(draw: ImageDraw.ImageDraw) -> list[TextField]:
    """Measure all map lettering before placing the base or the markers."""
    fields = []
    mx, my, _, _ = RELIEF
    for name, lon, lat, side, width in PLACES:
        px, py = plate_point(lon, lat)
        x, y = mx + px, my + py
        start = x + 13 if side == "right" else x - width - 11
        color = ZOSTER if name == "Zoster" else INK
        label = measure(draw, name, (start, y - 31, start + width, y + 36),
                        name, TITLE_FONT, (38, 38), color)
        if side == "left":
            dx = start + width - 12 - label.fit.text_bbox[2]
            label.origin = (label.origin[0] + dx, label.origin[1])
            left, top, right, bottom = label.fit.text_bbox
            label.fit.text_bbox = (left + dx, top, right + dx, bottom)
        fields.append(label)
    fields.extend((
        measure(draw, "gulf", (mx + 55, my + 720, mx + 420, my + 784),
                "SARONIC GULF", BODY_FONT, (35, 35), "#f4f0e4"),
        measure(draw, "north", (mx + 1786, my + 19, mx + 1850, my + 78),
                "N", TITLE_FONT, (32, 32), INK),
        measure(draw, "scale", (mx + 48, my + 955, mx + 220, my + 1020),
                "5 km", BODY_FONT, (32, 32), "#f4f0e4"),
    ))
    for field in fields:
        x0, y0, x1, y1 = field.fit.rect
        if not (RELIEF[0] <= x0 < x1 <= RELIEF[2] and RELIEF[1] <= y0 < y1 <= RELIEF[3]):
            raise ValueError(f"Map label {field.fit.name} lies outside the relief")
    return fields


def draw_map(draw: ImageDraw.ImageDraw, fields: list[TextField]) -> None:
    """Mark the gazetteer points and distinguish the illustrated sanctuary."""
    mx, my, _, _ = RELIEF
    for name, lon, lat, _, _ in PLACES:
        x, y = plate_point(lon, lat)
        x, y = x + mx, y + my
        radius = 11 if name == "Zoster" else 8
        fill = ZOSTER if name == "Zoster" else INK
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=fill, outline=HALO, width=3)

    start = mx + 60
    end = start + round(5000 / GROUND_METRES_PER_PIXEL)
    y = my + 953
    draw.line((start, y, end, y), fill=HALO, width=4)
    for x in (start, end):
        draw.line((x, y - 7, x, y + 7), fill=HALO, width=4)

    x = mx + 1811
    draw.line((x, my + 78, x, my + 121), fill=INK, width=3)
    draw.polygon(((x, my + 69), (x - 8, my + 86), (x + 8, my + 86)), fill=INK)
    for field in fields:
        if field.fit.name in {"gulf", "scale"}:
            field.draw(draw)
        else:
            draw.text(field.origin, field.fit.text, font=field.font,
                      fill=field.color, stroke_width=3, stroke_fill=HALO)


def render(output: Path, preflight: bool) -> None:
    """Measure the exact passage and captions before opening either raster."""
    english = load_translation(PASSAGE)
    page = Image.new("RGB", CANVAS, PAPER)
    draw = ImageDraw.Draw(page)
    reading = measure(draw, "complete English", READING, english, BODY_FONT, (56, 56), INK)
    if reading.fit.text.replace("\n", " ") != english:
        raise ValueError("Wrapped English differs from the exported passage")
    fields = (
        measure(draw, "passage and region", (1814, 89, 3714, 158),
                f"PAUSANIAS {PASSAGE}   ·   ATTICA", TITLE_FONT, (38, 38), ACCENT),
        measure(draw, "title", (1808, 164, 3714, 317),
                "Sanctuaries of Attica", DISPLAY_FONT, (120, 120), INK),
        measure(draw, "painting caption", (67, 2387, 1633, 2499),
                "Reconstruction of the coastal sanctuary at Zoster, near modern Vouliagmeni.",
                BODY_FONT, (39, 39), ACCENT),
        measure(draw, "map caption", (1814, 1414, 3714, 1481),
                "Approximate ancient locations on modern terrain.", BODY_FONT, (38, 38), ACCENT),
        measure(draw, "terrain credit", (1814, 1474, 3714, 1537),
                "Relief data · Mapzen, Copernicus EU-DEM, USGS SRTM and NOAA ETOPO1",
                BODY_FONT, (30, 30), ACCENT),
        reading,
    )
    map_fields = prepare_map(draw)
    if not preflight:
        if output.exists():
            raise FileExistsError(output)
        with crop_to_fill(ASSETS / "zoster.png", PAINTING[2:]) as art:
            page.paste(art, PAINTING[:2])
        with Image.open(ASSETS / "attica_relief.png") as relief:
            if relief.size != (RELIEF[2] - RELIEF[0], RELIEF[3] - RELIEF[1]):
                raise ValueError("The relief has been resized or cropped since projection")
            page.paste(relief, RELIEF[:2])
        draw.rectangle(RELIEF, outline=RULE, width=2)
        draw.line((1826, 1554, 3702, 1554), fill=RULE, width=2)
        draw_map(draw, map_fields)
        for field in fields:
            field.draw(draw)
        output.parent.mkdir(parents=True, exist_ok=True)
        page.save(output, dpi=(300, 300))

    print(f"{PASSAGE}: {len(english)} characters, {len(english.split())} words, "
          f"SHA-256 {hashlib.sha256(english.encode()).hexdigest()}")
    for field in (*fields, *map_fields):
        fit = field.fit
        print(f"{fit.name}: {fit.font_size} px, {len(fit.text.splitlines())} line(s), "
              f"ink {fit.text_bbox}, target {fit.rect}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight", action="store_true")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    render(args.output, args.preflight)
