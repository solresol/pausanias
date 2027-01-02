"""Two traditions of Ajax, read in descending rows."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from graphic_book_corpus import load_translation
from graphic_book_fonts import BODY_FONT, TITLE_FONT

art = ROOT / "graphic_book/assets/generated/1_35_4"
paper, wine, gold = "#faf2df", "#381c2d", "#ecbd86"
page = Image.new("RGB", (2940, 2100), paper)
draw = ImageDraw.Draw(page)
draw.rectangle((1470, 0, 2939, 1049), fill=wine)


def set_type(text, box, size, colour, bold=False):
    """Check wrapped text and ink against padded bounds before drawing."""
    x, y, right, bottom = box
    face = ImageFont.truetype(TITLE_FONT if bold else BODY_FONT, size)
    lines = [""]
    for word in text.split():
        trial = (lines[-1] + " " + word).strip()
        if face.getlength(trial) > right - x - 30:
            lines.append(word)
        else:
            lines[-1] = trial
    if " ".join(lines) != text:
        raise ValueError(text)
    for n, line in enumerate(lines):
        point = (x + 15, y + 15 + n * round(size * 1.32))
        l, t, r, b = draw.textbbox(point, line, font=face, anchor="lt")
        if l < x+8 or t < y+8 or r > right-8 or b > bottom-8:
            raise ValueError((line, box, l, t, r, b))
        draw.text(point, line, font=face, fill=colour, anchor="lt")
    print(text[:15], size, len(lines), bottom-b)


words = load_translation("1.35.4")
first, sep, last = words.partition(" Regarding")
second = sep.strip() + last
if first + " " + second != words:
    raise ValueError(words)
set_type("PAUSANIAS · 1.35.4", (1550,75,2200,170), 38, gold, True)
set_type("SALAMIS", (2570,75,2880,170), 38, gold, True)
set_type("The flower of Ajax", (1550,185,2870,370), 125, paper)
draw.line((1565,390,2850,390), gold, 3)
set_type(first, (1550,440,2870,1000), 58, paper)
set_type("ILIUM · THE TOMB OF AJAX", (75,1115,1400,1210), 39, wine, True)
draw.line((90,1220,1380,1220), "#aa6543", 3)
set_type(second, (75,1260,1400,2055), 58, wine)
if "--measure" not in sys.argv:
    for name, xy in [("flower", (0, 0)), ("shore", (1470, 1050))]:
        with Image.open(art / f"{name}.png") as painting:
            page.paste(ImageOps.fit(painting.convert("RGB"), (1470, 1050)), xy)
    page.save(sys.argv[1])
