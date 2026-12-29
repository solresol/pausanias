"""The night at Oropus. Run with --proof for a noncanonical proof or --fit for type only."""

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from graphic_book_corpus import load_translation
from graphic_book_fonts import BODY_FONT, TITLE_FONT

ART = ROOT / 'graphic_book/assets/generated/1_34_5'
IVORY = '#fff4dc'
GOLD = '#efc38a'


def measure(value, rect, face, size, color):
    """Validate the complete ink bounds and preserve the exported word sequence."""
    x, y, right, bottom = rect
    font = ImageFont.truetype(face, size)
    lines = []
    for word in value.split(' '):
        if lines and font.getlength(lines[-1] + ' ' + word) <= right - x - 34:
            lines[-1] += ' ' + word
        else:
            lines.append(word)
    if ' '.join(lines) != value:
        raise ValueError(value)
    commands = []
    for i, line in enumerate(lines):
        pos = x + 16, y + 16 + font.getbbox('M', anchor='ls')[1] * -1 + i * round(size * 1.25)
        a, b, c, d = font.getbbox(line, anchor='ls')
        if min(pos[0]+a-x, pos[1]+b-y, right-pos[0]-c, bottom-pos[1]-d) < 8:
            raise ValueError((line, rect, pos))
        commands.append((pos, line, color, font))
    print(value[:18], size, len(lines), 'bottom margin', bottom-pos[1]-d)
    return commands


def main():
    """Lay out the reading above an uninterrupted nocturne."""
    passage = load_translation('1.34.5')
    split = passage.index('It is customary')
    fields = [
        ('Awaiting a dream', (125, 48, 2030, 212), BODY_FONT, 126, IVORY),
        ('PAUSANIAS   1.34.5', (2105, 104, 2810, 201), TITLE_FONT, 51, GOLD),
        ('Oropus  ·  The stoa of Amphiaraus  ·  Reconstruction',
         (2810, 104, 4090, 201), BODY_FONT, 43, GOLD),
        (passage[:split-1], (125, 295, 1950, 1110), BODY_FONT, 78, IVORY),
        (passage[split:], (2010, 295, 4090, 1110), BODY_FONT, 78, IVORY),
    ]
    if ' '.join(f[0] for f in fields[-2:]) != passage:
        raise ValueError('Translation mismatch')
    print(len(passage), 'characters')
    commands = [cmd for field in fields for cmd in measure(*field)]
    if '--fit' in sys.argv:
        return
    page = Image.new('RGB', (4200, 3000), '#141f35')
    draw = ImageDraw.Draw(page)
    draw.line((140, 245, 4060, 245), GOLD, 3)
    for pos, line, color, font in commands:
        draw.text(pos, line, color, font, anchor='ls')
    with Image.open(ART / 'stoa.png') as source:
        print(source.size)
        page.paste(ImageOps.fit(source.convert('RGB'), (4200, 1880), Image.Resampling.LANCZOS), (0, 1120))
    target = 'workflow/proof.png' if '--proof' in sys.argv else 'images/1/34/5.png'
    page.save(ROOT / 'graphic_book' / target)


if __name__ == '__main__':
    main()
