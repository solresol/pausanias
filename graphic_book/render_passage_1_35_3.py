"""Two views of Salamis around a single reading."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from graphic_book_corpus import load_translation
from graphic_book_fonts import BODY_FONT, TITLE_FONT

ART = ROOT / 'graphic_book/assets/generated/1_35_3'
page = Image.new('RGB', (4200, 3000), '#f8f0df')
pen = ImageDraw.Draw(page)


def block(words, rect, size, colour, bold=False, centre=False):
    """Wrap exact words and check every ink boundary before drawing."""
    x, y, end, bottom = rect
    font = ImageFont.truetype(TITLE_FONT if bold else BODY_FONT, size)
    lines = []
    line = ''
    for word in words.split():
        trial = (line + ' ' + word).strip()
        if font.getlength(trial) > end - x - 40:
            lines.append(line)
            line = word
        else:
            line = trial
    lines.append(line)
    if ' '.join(lines) != words:
        raise ValueError(words)
    for i, line in enumerate(lines):
        at = ((x + end)//2 if centre else x + 20, y + 18 + i*round(size*1.32))
        anchor = 'mt' if centre else 'lt'
        a,b,c,d = pen.textbbox(at, line, font=font, anchor=anchor)
        if a < x+10 or b < y+10 or c > end-10 or d > bottom-10:
            raise ValueError((line, a,b,c,d))
        pen.text(at, line, colour, font, anchor=anchor)
    print(len(lines), size, bottom-d)


red = '#883721'
ink = '#211c24'
block('PAUSANIAS · 1.35.3', (1450,125,2750,240), 56, red, True, True)
block('Salamis', (1450,285,2750,525), 191, ink, centre=True)
for y in (578,2470):
    pen.line((1490,y,2710,y), '#b4874e', 4)
block(load_translation('1.35.3'), (1470,735,2730,2430), 74, ink)
block('The ebony Ajax and the vigil of Telamon', (1420,2570,2780,2690), 56, ink, centre=True)
block('Imagined views of shrine and legend', (1420,2715,2780,2840), 51, red, centre=True)
if '--measure' not in sys.argv:
    with Image.open(ART/'diptych.png') as source:
        w,h = source.size
        for x, start, stop in [(0,0,w//2-6), (2820,w//2+6,w)]:
            crop = source.crop((start,0,stop,h))
            page.paste(ImageOps.fit(crop,(1380,3000),Image.Resampling.LANCZOS),(x,0))
    page.save(ART/'proof.png')
