"""Owner 12/8 「那个 size 的问题帮我解决」: card animations must stay small (1,000 cards x 3 MB would choke a phone import).
Budget: ≤ 350 KB per card (research report lexicon/docs/research/deck_subscription.md asked ≤ 0.5 MB).

Measured 12/8 on a 4 s LTX clip, 240x180 (out2/video/sz_*):
    GIF 64 colours 12 fps 687 KB | GIF 32 col 535 KB | GIF 48 col 8 fps 338 KB
    WebP q70 12 fps 293 KB       | WebP q55 246 KB   | WebP q70 8 fps 149 KB   (side by side: no visible difference)
Animated WebP plays in Anki desktop (Chromium), AnkiDroid (Android WebView), AnkiMobile (iOS 14+ WKWebView) and
Flutter, and keeps full colour, so it is the default; GIF stays as a fallback with one shared palette.
Each format steps down (quality, then frame rate) until the file fits the budget.

    python shrink.py out2/final            # every *.gif -> out2/final_webp/<name>.webp, prints sizes
    python shrink.py a.gif --gif           # GIF fallback -> a.small.gif
"""
import io, sys
from pathlib import Path
from PIL import Image, ImageSequence

BUDGET = 350 * 1024


def frames_of(src):
    im = Image.open(src)
    dur = im.info.get('duration') or 83
    return [f.convert('RGB') for f in ImageSequence.Iterator(im)], dur


def webp_bytes(fr, dur, q):
    b = io.BytesIO()
    fr[0].save(b, 'WEBP', save_all=True, append_images=fr[1:], duration=dur, loop=0, quality=q, method=6)
    return b.getvalue()


def gif_bytes(fr, dur, colors):
    pal = fr[len(fr) // 2].quantize(colors, method=Image.Quantize.MEDIANCUT)  # one palette: no flicker, smaller
    q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in fr]
    b = io.BytesIO()
    q[0].save(b, 'GIF', save_all=True, append_images=q[1:], duration=dur, loop=0, optimize=True)
    return b.getvalue()


def shrink(fr, dur, fmt='webp', budget=BUDGET):
    """Best version under budget: try quality/colours first, then drop every 2nd frame (12 -> 6-8 fps)."""
    steps = (75, 65, 55, 45) if fmt == 'webp' else (64, 48, 32)
    enc = webp_bytes if fmt == 'webp' else gif_bytes
    data = None
    for every in (1, 2):
        f, d = fr[::every], dur * every
        for s in steps:
            data = enc(f, d, s)
            if len(data) <= budget:
                return data
    return data  # smallest we could make; caller sees the size


def main(a):
    fmt = 'gif' if '--gif' in a else 'webp'
    src = Path(a[0])
    files = sorted(src.glob('*.gif')) if src.is_dir() else [src]
    outdir = src.parent / (src.name + '_webp') if src.is_dir() and fmt == 'webp' else None
    if outdir:
        outdir.mkdir(exist_ok=True)
    tot_in = tot_out = 0
    for f in files:
        fr, dur = frames_of(f)
        data = shrink(fr, dur, fmt)
        out = (outdir / f'{f.stem}.webp') if outdir else f.with_suffix('.small.gif' if fmt == 'gif' else '.webp')
        out.write_bytes(data)
        tot_in += f.stat().st_size
        tot_out += len(data)
        if len(data) > BUDGET:
            print('OVER BUDGET', f.name, len(data) // 1024, 'KB')
    print(f'{len(files)} files: {tot_in / 1048576:.1f} MB -> {tot_out / 1048576:.1f} MB '
          f'(avg {tot_out / max(1, len(files)) / 1024:.0f} KB)')


if __name__ == '__main__':
    main(sys.argv[1:])
