#!/usr/bin/env python3
"""Render the three geographical scenes in Pausanias 1.33.4."""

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

PASSAGE = "1.33.4"
ASSETS = ROOT / "graphic_book/assets/generated/1_33_4"
OUTPUT = ROOT / "graphic_book/images/1/33/4.png"
CANVAS = (4200, 3000)
PAPER = "#f2ebdc"
INK = "#242925"
MUTED = "#4a5045"
RULE = "#a18b6a"
PLATES = (
    ("Britain", "britain.png", (120, 445, 1370, 1975)),
    ("Southern Red Sea", "red_sea.png", (1475, 445, 2725, 1975)),
    ("Meroë and the Nile", "meroe.png", (2830, 445, 4080, 1975)),
)


def render(output: Path, preflight: bool) -> None:
    """Measure all fields before opening any of the three landscape plates."""
    english = load_translation(PASSAGE)
    starts = [0, english.index("As for the Ethiopians"), english.index("The most just")]
    ends = [starts[1] - 1, starts[2] - 1, len(english)]
    segments = [english[start:end] for start, end in zip(starts, ends, strict=True)]
    page = Image.new("RGB", CANVAS, PAPER)
    surface = ImageDraw.Draw(page)
    header = (
        measure(surface, "Passage ID", (108, 87, 1900, 160), f"PAUSANIAS  {PASSAGE}",
                TITLE_FONT, (46, 46), MUTED),
        measure(surface, "Title", (105, 191, 4092, 363), "Ocean, Red Sea and Nile",
                DISPLAY_FONT, (142, 142), INK),
    )
    labels = []
    reading = []
    for (label, _, (left, _, right, _)), segment in zip(PLATES, segments, strict=True):
        labels.append(
            measure(surface, f"{label} heading", (left - 12, 2034, right + 12, 2121),
                    label, TITLE_FONT, (50, 50), INK)
        )
        reading.append(
            measure(surface, f"{label} English", (left - 12, 2155, left + 1188, 2714),
                    segment, BODY_FONT, (58, 58), INK)
        )
    note = measure(
        surface, "Interpretive note", (108, 2815, 4092, 2929),
        "Interpretive views of the Strait of Dover, the southern Red Sea and Kush. "
        "The location of the fish-eaters’ bay is uncertain.",
        BODY_FONT, (42, 42), MUTED,
    )

    wrapped = " ".join(field.fit.text.replace("\n", " ") for field in reading)
    if wrapped != english:
        raise RuntimeError("Wrapped text differs from the full exported translation")

    fields = (*header, *labels, *reading, note)
    if not preflight:
        if output.exists():
            raise FileExistsError(output)
        surface.line((120, 403, 4079, 403), fill=RULE, width=3)
        surface.line((120, 2778, 4079, 2778), fill=RULE, width=3)
        for _, filename, (left, top, right, bottom) in PLATES:
            surface.rectangle((left - 2, top - 2, right + 1, bottom + 1), fill=RULE)
            with crop_to_fill(ASSETS / filename, (right - left, bottom - top)) as plate:
                page.paste(plate, (left, top))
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
    parser.add_argument("--preflight", action="store_true")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    render(args.output, args.preflight)
