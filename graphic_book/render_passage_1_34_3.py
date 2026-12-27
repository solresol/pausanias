"""Frame the altar at Oropus between its dedications and the coda."""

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

ART = ROOT / "graphic_book/assets/generated/1_34_3/altar.png"
OUTPUT = ROOT / "graphic_book/images/1/34/3.png"


def render(output: Path, preflight: bool) -> None:
    """Measure the full reading before placing the sanctuary panorama."""
    page = Image.new("RGB", (4200, 3000), "#f7f1e4")
    draw = ImageDraw.Draw(page)
    green, ink = "#16554a", "#202c29"
    english = load_translation("1.34.3")
    cuts = [0] + [english.index(s) for s in (
        "a third portion", "A fourth part", "Amphilochus, moreover")] + [len(english)]
    boxes = [(105, 245, 1210, 1000), (1285, 245, 2680, 1000),
             (2755, 245, 4100, 1000), (1040, 2675, 4060, 2960)]
    fields = [
        measure(draw, f"reading-{i}", box, english[a:b].strip(), BODY_FONT,
                (70, 70), ink)
        for i, (box, a, b) in enumerate(zip(boxes, cuts, cuts[1:]))
    ]
    if " ".join(f.fit.text.replace("\n", " ") for f in fields) != english:
        raise ValueError("Reading differs from export")
    fields.extend([
        measure(draw, "heading", (100, 45, 3000, 195),
                "The five portions of the altar", DISPLAY_FONT, (119, 94), green),
        measure(draw, "folio", (3340, 97, 4100, 190),
                "PAUSANIAS   /   1.34.3", TITLE_FONT, (52, 45), green),
        measure(draw, "site", (105, 2675, 955, 2785),
                "OROPUS", TITLE_FONT, (51, 47), green),
        measure(draw, "caption", (105, 2780, 955, 2980),
                "Sanctuary of Amphiaraus. Conjectural reconstruction.", BODY_FONT, (49, 43), green),
    ])
    print(len(english), hashlib.sha256(english.encode()).hexdigest())
    for field in fields:
        fit = field.fit
        print(fit.name, fit.font_size, len(fit.text.splitlines()), fit.text_bbox)
    if preflight:
        return
    with crop_to_fill(ART, (4200, 1600)) as art:
        page.paste(art, (0, 1020))
    draw.line((117, 209, 4088, 209), fill="#af8650", width=4)
    for x, y, end in [(1247, 260, 940), (2717, 260, 940), (984, 2690, 2930)]:
        draw.line((x, y, x, end), fill="#af8650", width=3)
    for field in fields:
        field.draw(draw)
    output.parent.mkdir(parents=True, exist_ok=True)
    page.save(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight", action="store_true")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    render(args.output, args.preflight)
