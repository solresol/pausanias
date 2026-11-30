#!/usr/bin/env python3
"""Render Pausanias 1.30.2 around a tall plate of the Academy torch race."""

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

PASSAGE = "1.30.2"
ASSETS = ROOT / "graphic_book/assets/generated/1_30_2"
OUTPUT = ROOT / "graphic_book/images/1/30/2.png"
CANVAS = (3840, 2470)
PLATE = (980, 92, 2860, 2350)
PAPER = "#f3eee5"
INK = "#252631"
ACCENT = "#50546b"
RULE = "#a39a91"


def render(output: Path, preflight: bool, layout_report: Path | None) -> None:
    """Verify the full English and every padded field before drawing the page."""
    english = load_translation(PASSAGE)
    continuation = "If one's torch is extinguished,"
    start, separator, rest = english.partition(" " + continuation)
    if not separator:
        raise ValueError("The exported translation lacks the planned reading break")

    page = Image.new("RGB", CANVAS, PAPER)
    draw = ImageDraw.Draw(page)
    first = measure(draw, "translation-opening", (108, 846, 900, 1465),
                    start, BODY_FONT, (53, 53), INK)
    second = measure(draw, "translation-continuation", (2940, 846, 3732, 2304),
                     continuation + rest, BODY_FONT, (53, 53), INK)
    reading = (first, second)
    restored = " ".join(field.fit.text.replace("\n", " ") for field in reading)
    if restored != english:
        raise ValueError("The measured lines differ from the complete exported English")

    fields = [
        measure(draw, "passage-id", (108, 135, 900, 211),
                f"PAUSANIAS  {PASSAGE}", TITLE_FONT, (40, 40), ACCENT),
        measure(draw, "place", (2940, 135, 3732, 211),
                "THE ACADEMY · ATHENS", TITLE_FONT, (40, 40), ACCENT),
        measure(draw, "title", (101, 468, 900, 755),
                "Keep the\nflame alight", DISPLAY_FONT, (121, 112), INK),
        *reading,
        measure(draw, "caption", (968, 2378, 2860, 2450),
                "From the altar of Prometheus toward Athens · Reconstruction",
                BODY_FONT, (40, 40), ACCENT),
    ]

    if not preflight:
        if output.exists():
            raise FileExistsError(output)
        left, top, right, bottom = PLATE
        with crop_to_fill(ASSETS / "academy_torch_race.png", (right - left, bottom - top)) as art:
            page.paste(art, (left, top))
        for x0, x1 in ((120, 892), (2952, 3720)):
            draw.line((x0, 248, x1, 248), fill=RULE, width=2)
            draw.line((x0, 798, x0 + 98, 798), fill=RULE, width=3)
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
            "art_rectangle": PLATE,
            "fields": [asdict(field.fit) for field in fields],
        }
        layout_report.write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n",
                                 encoding="utf-8")
    print(f"{PASSAGE} · {len(english.split())} exact words at 53 px · {len(fields)} measured fields")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight", action="store_true")
    parser.add_argument("--layout-report", type=Path)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    render(args.output, args.preflight, args.layout_report)
