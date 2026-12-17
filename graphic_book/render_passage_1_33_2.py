#!/usr/bin/env python3
"""Render the sanctuary at Rhamnus and the marble in Pausanias's account."""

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

PASSAGE = "1.33.2"
ASSETS = ROOT / "graphic_book/assets/generated/1_33_2"
OUTPUT = ROOT / "graphic_book/images/1/33/2.png"
CANVAS = (4200, 3000)
SANCTUARY = (1050, 0, 4200, 1980)
MARBLE = (132, 1700, 1192, 2630)
PAPER = "#f2ede3"
INK = "#262b2a"
MUTED = "#44564e"
RULE = "#a59d8a"


def render(output: Path, preflight: bool) -> None:
    """Validate all text geometry before composing either plate."""
    english = load_translation(PASSAGE)
    page = Image.new("RGB", CANVAS, PAPER)
    surface = ImageDraw.Draw(page)
    reading = measure(surface, "English", (1330, 2160, 4070, 2900), english,
                      BODY_FONT, (61, 61), INK)
    if reading.fit.text.replace("\n", " ") != english:
        raise RuntimeError("Measured English does not reproduce the exact corpus translation")

    fields = (
        measure(surface, "Passage ID", (132, 204, 1000, 280), f"PAUSANIAS {PASSAGE}",
                TITLE_FONT, (46, 46), MUTED),
        measure(surface, "Title", (132, 322, 1000, 650), "Nemesis\nat Rhamnus",
                DISPLAY_FONT, (124, 124), INK),
        measure(surface, "Location", (132, 732, 1000, 810), "NORTHEASTERN ATTICA",
                TITLE_FONT, (47, 47), MUTED),
        measure(surface, "Sanctuary caption", (132, 876, 855, 1215),
                "Reconstruction from the inland sanctuary terrace toward the coastal deme "
                "and the Euboean Gulf.", BODY_FONT, (53, 53), MUTED),
        measure(surface, "Marble caption", (132, 2673, 1200, 2900),
                "Parian marble at Marathon.\nAn imagined view of the trophy stone.",
                BODY_FONT, (45, 45), MUTED),
        reading,
    )

    if not preflight:
        if output.exists():
            raise FileExistsError(output)
        for path, (x0, y0, x1, y1), mat in (
            (ASSETS / "sanctuary.png", SANCTUARY, 0),
            (ASSETS / "marble.png", MARBLE, 12),
        ):
            if mat:
                surface.rectangle((x0 - mat, y0 - mat, x1 + mat - 1, y1 + mat - 1), fill=PAPER)
            with crop_to_fill(path, (x1 - x0, y1 - y0)) as plate:
                page.paste(plate, (x0, y0))
        surface.line((144, 853, 327, 853), fill=RULE, width=3)
        surface.line((1342, 2128, 4038, 2128), fill=RULE, width=3)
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
