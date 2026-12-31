"""Pausanias 1.35.2. Run with --proof to measure before painting."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from graphic_book_corpus import load_translation, snapshot_path
from graphic_book_fonts import BODY_FONT, TITLE_FONT

art = ROOT / "graphic_book/assets/generated/1_35_2"
page = Image.new("RGB", (4200, 3000), "#f6f1e3")
draw = ImageDraw.Draw(page)
teal = "#134f51"
rust = "#853f28"


def field(text, box, size, face=BODY_FONT, color="#202827"):
    """Wrap without changing words and check all ink against padded bounds."""
    x, y, right, bottom = box
    font = ImageFont.truetype(face, size)
    lines = [""]
    for word in text.split():
        trial = (lines[-1] + " " + word).strip()
        if font.getlength(trial) > right - x - 32:
            lines.append(word)
        else:
            lines[-1] = trial
    if " ".join(lines) != text:
        raise ValueError("Unexpected whitespace")
    for index, line in enumerate(lines):
        pos = x + 16, y + 7 + index * round(size * 1.24)
        l, t, r, b = draw.textbbox(pos, line, font=font, anchor="la")
        if l < x + 12 or t < y + 12 or r > right - 12 or b > bottom - 12:
            raise ValueError((line, box, l, t, r, b))
        draw.text(pos, line, color, font=font, anchor="la")
    print(text[:18], size, len(lines), "bottom clearance", bottom - b)


snapshot_path()
english = load_translation("1.35.2")
i, j = english.index("Further,"), english.index("charging them")
parts = [english[:i].rstrip(), english[i:j].rstrip(), english[j:]]
if " ".join(parts) != english:
    raise ValueError("Translation mismatch")
field("Salamis", (100, 1735, 1100, 1935), 148, BODY_FONT, teal)
field("Reconstruction looking west across the Bay of Eleusis", (1310, 1755, 3390, 1840), 49, TITLE_FONT, teal)
field("Salamis on the left, Eleusis on the right and Megaris ahead.", (1310, 1840, 3400, 1935), 53)
field("PAUSANIAS / 1.35.2", (3460, 1790, 4100, 1910), 48, TITLE_FONT, rust)
draw.line((116, 1960, 4084, 1960), "#ae8651", 5)
for x in (1430, 2770):
    draw.line((x, 2020, x, 2900), "#c8b690", 3)
for n, part in enumerate(parts):
    x = 100 + n * 1340
    field(part, (x, 2010, x + 1300, 2940), 71)
if "--proof" not in sys.argv:
    with Image.open(art / "bay.png") as painting:
        page.paste(ImageOps.fit(painting.convert("RGB"), (4200, 1680), Image.Resampling.LANCZOS))
    page.save(ROOT / "graphic_book/workflow/salamis.png")
