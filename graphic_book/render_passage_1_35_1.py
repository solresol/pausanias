"""Illustrate the tradition of Helen's landing off Attica."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from graphic_book_corpus import load_translation
from graphic_book_fonts import BODY_FONT, TITLE_FONT

PLATE = ROOT / "graphic_book/assets/generated/1_35_1/landing.png"
SIZE = (2800, 2000)


def typeset(text, box, face, size, minimum, colour):
    """Return individually measured ink positions inside a padded rectangle."""
    x, y, right, bottom = box
    width = right - x - 32
    for pt in range(size, minimum - 1, -1):
        font = ImageFont.truetype(face, pt)
        lines = []
        for word in text.split():
            if lines and font.getlength(lines[-1] + " " + word) <= width:
                lines[-1] += " " + word
            else:
                lines.append(word)
        if " ".join(lines) != text:
            raise ValueError("Changed whitespace")
        batch = []
        for i, line in enumerate(lines):
            a, b, c, d = font.getbbox(line)
            pos = (x + 16 - a, y + 16 + round(i * pt * 1.25))
            if pos[1] + b < y + 12 or pos[1] + d > bottom - 12 or c - a > width:
                break
            batch.append((pos, line, font, colour))
        else:
            print(pt, len(lines), bottom - pos[1] - d, lines[-1])
            return batch
    raise ValueError(text)


def main():
    """Measure all copy before painting."""
    ink = "#102f42"
    copy = typeset("PAUSANIAS · 1.35.1", (96,65,730,146), TITLE_FONT,36,32,"#803626")
    copy += typeset("Helen’s island", (91,142,1510,300), BODY_FONT,112,96,ink)
    copy += typeset(load_translation("1.35.1"), (96,335,1510,835), BODY_FONT,52,46,ink)
    copy += typeset("Off Sounion · A legendary landing", (96,850,1500,940), TITLE_FONT,34,30,"#803626")
    if "--measure" in sys.argv:
        return
    art = ImageOps.fit(Image.open(PLATE).convert("RGB"), SIZE, Image.Resampling.LANCZOS)
    draw = ImageDraw.Draw(art)
    draw.line((112,311,710,311), fill="#a56338", width=4)
    for pos, line, font, colour in copy:
        draw.text(pos, line, font=font, fill=colour)
    art.save(sys.argv[1])


if __name__ == "__main__":
    main()
