"""Owner 12/7 「越誇張越好記」: put a big bouncing word on a ComfyUI GIF.

The model can't count or write, so the things it can't draw (the 8 in huit, the 7 in sept) and the French
word itself are added here: thick outlined text that bounces and pulses every frame.

    python overlay.py out/huit_s21_m1.3.gif huit --big 8      -> out/final/huit.gif (240x180, 64 colours)"""
import math, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageSequence

FONT = r'C:\Windows\Fonts\ariblk.ttf'  # Arial Black: chunky, readable at 240 px
SIZE = (240, 180)
COLORS = [(255, 214, 10), (255, 90, 120), (80, 200, 255), (130, 230, 110)]


def text(d, xy, s, size, fill, anchor):
    d.text(xy, s, font=ImageFont.truetype(FONT, size), fill=fill, anchor=anchor,
           stroke_width=max(2, size // 9), stroke_fill=(40, 25, 50))


def make(src, word, big=None, out=None, punch=True):
    frames = [f.convert('RGB').resize(SIZE, Image.LANCZOS) for f in ImageSequence.Iterator(Image.open(src))]
    n, res = len(frames), []
    for i, f in enumerate(frames):
        t = 2 * math.pi * i / n
        if punch:  # 12/7: low-denoise AnimateDiff keeps the drawing right but barely moves -> zoom punch + wobble
            # squash and stretch (owner 12/7: 变长、变大变小): tall-thin <-> short-wide, like a rubber toy
            k = math.sin(2 * t)
            zx, zy = 1.13 - 0.12 * k, 1.16 + 0.14 * k  # both stay >= 1 so no black edges
            g = f.resize((int(SIZE[0] * zx), int(SIZE[1] * zy)), Image.LANCZOS).rotate(3 * math.sin(t), Image.BICUBIC)
            l, u = (g.width - SIZE[0]) // 2, int((g.height - SIZE[1]) * 0.7)  # keep the feet in view
            f = g.crop((l, u, l + SIZE[0], u + SIZE[1]))
        d = ImageDraw.Draw(f)
        if big:  # giant number, pulsing and wobbling in the upper right (long text: smaller, centred at the top)
            short = len(big) <= 2
            size = int((54 if short else 40) * (1 + 0.22 * abs(math.sin(2 * t))))
            xy = (SIZE[0] - 38, 40 + 6 * math.sin(2 * t)) if short else (SIZE[0] // 2, 30 + 5 * math.sin(2 * t))
            text(d, xy, big, size, COLORS[(i // 4) % len(COLORS)], 'mm')
        # the French word, bouncing at the bottom
        text(d, (SIZE[0] // 2, SIZE[1] - 24 - 10 * abs(math.sin(2 * t))), word, 30, (255, 255, 255), 'mm')
        res.append(f.quantize(64, method=Image.Quantize.MEDIANCUT))
    out = Path(out or Path(src).parent / 'final' / f'{word}.gif')
    out.parent.mkdir(exist_ok=True)
    res[0].save(out, save_all=True, append_images=res[1:], duration=120, loop=0, optimize=True)
    return out


if __name__ == '__main__':
    a = sys.argv[1:]
    big = a[a.index('--big') + 1] if '--big' in a else None
    print(make(a[0], a[1], big))
