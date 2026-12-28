"""Render the offering at Oropus from the approved exchange snapshot."""

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from graphic_book_corpus import load_translation
from graphic_book_fonts import BODY_FONT, TITLE_FONT

ART = ROOT / 'graphic_book/assets/generated/1_34_4'
PAPER = '#f8f1df'
INK = '#231e1b'
TEAL = '#104a50'
BRASS = '#b7874c'


def fit(content, box, face, high, low, pad):
    """Measure every line, including its ink, and return drawing instructions."""
    x, y, right, bottom = box
    for size in range(high, low - 1, -1):
        font = ImageFont.truetype(face, size)
        lines = []
        for word in content.split():
            if lines and font.getlength(lines[-1] + ' ' + word) <= right-x-2*pad:
                lines[-1] += ' ' + word
            else:
                lines.append(word)
        advance = round(size * 1.19)
        positions = []
        for i, line in enumerate(lines):
            l, t, r, b = font.getbbox(line, anchor='ls')
            px, py = x+pad, y+pad+size+i*advance
            if px+l < x+pad-2 or px+r > right-pad or py+t < y+pad or py+b > bottom-pad:
                break
            positions.append(((px, py), line))
        else:
            assert ' '.join(lines) == content
            print(size, len(lines), line, 'bottom clearance', bottom-py-b)
            return font, positions
    raise ValueError(f'Cannot fit {box}')


def render():
    """Lay out the two readings before loading the painting."""
    passage = load_translation('1.34.4')
    split = passage.index('Iophon')
    texts = [passage[:split].rstrip(), passage[split:]]
    assert ' '.join(texts) == passage
    boxes = [(0, 1447, 1330, 2580), (2230, 1310, 3600, 2580)]
    readings = [fit(t, b, BODY_FONT, 63, 52, 66) for t, b in zip(texts, boxes)]
    size = min(f.size for f, _ in readings)
    blocks = [(fit(t, b, BODY_FONT, size, size, 66), INK) for t, b in zip(texts, boxes)]
    blocks.extend([
        (fit('The Spring of Amphiaraus', (42, 5, 2030, 155), BODY_FONT, 104, 88, 18), TEAL),
        (fit('OROPUS · RECONSTRUCTION',
             (2150, 52, 2970, 142), TITLE_FONT, 46, 38, 12), TEAL),
        (fit('PAUSANIAS 1.34.4', (2990, 52, 3580, 142), TITLE_FONT, 48, 42, 12), INK),
    ])
    if '--measure' in sys.argv:
        return
    page = Image.new('RGB', (3600, 2580), PAPER)
    painting = Image.open(ART / 'spring.png').convert('RGB')
    page.paste(ImageOps.fit(painting, (3600, 2410), Image.Resampling.LANCZOS), (0, 170))
    draw = ImageDraw.Draw(page)
    draw.rectangle((0, 164, 3599, 169), fill=BRASS)
    for x, y, end, bottom in boxes:
        draw.rectangle((x, y, end, bottom), fill=PAPER)
        draw.line((x, y, end, y), fill=BRASS, width=6)
    for (font, lines), colour in blocks:
        for position, line in lines:
            draw.text(position, line, font=font, anchor='ls', fill=colour)
    page.save(ROOT / 'graphic_book/workflow/1_34_4.png')


if __name__ == '__main__':
    render()
