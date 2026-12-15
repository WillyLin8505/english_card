"""Card #1647: deck GIFs for the paid Anki deck (lexicon/docs/research/subscription_setup.md §3–4).

out2/<word>.gif (raw AnimateDiff, 512x384, ~3 MB) -> overlay (word + bounce) at 320x240 -> one shared 64-colour
palette (63 + transparent), no dithering, <= 12 fps, lossy LZW + unchanged pixels kept (lossy_gif.py)
-> out2/deck/<word>.<sha256[:10]>.gif (content hash in the name, so Anki sees a new file whenever the picture
changes) + out2/deck/manifest.json. Each file must fit BUDGET: the lossy tolerance rises step by step; only past the
last step is the frame rate halved. CPU only (no GPU).

    python deck_gif.py                  # every word in scenes100.json that has out2/<word>.gif
    python deck_gif.py boire courir     # only these
    python deck_gif.py --sheet 10       # + out2/deck/compare.png: old 240 px final vs new 320 px deck GIF, 10 words
"""
import hashlib, json, random, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageSequence

import lossy_gif
import overlay
from pipeline import BIG

HERE = Path(__file__).resolve().parent
SRC = HERE / 'out2'
OUT = SRC / 'deck'
SIZE = (320, 240)
BUDGET = 500 * 1024
MAX_FPS = 12
# (LZW colour tolerance, temporal tolerance) in RGB distance; (0, 0) = lossless. Measured 12/9 on boire/aller/huit
# at 320x240, 30 frames: 0/0 ~1000 KB, 30/16 ~640 KB, 50/30 ~490 KB.
LOSSY_STEPS = ((0, 0), (20, 12), (30, 16), (40, 24), (50, 30), (60, 36), (70, 42), (85, 50))
# Which models drew the deck GIFs (MODEL_LICENSES.md); written into the manifest for credits.html.
MODELS = ['DreamShaperXL_Lightning-SFW (still, OpenRAIL++)', 'DreamShaper_8_pruned (CreativeML OpenRAIL-M)',
          'animatediff_lightning_4step_comfyui (CreativeML OpenRAIL-M)']


def build(word):
    """Smallest loss that fits: 64 colours and every frame first, lossy tolerance raised step by step (lossy_gif.py);
    only if even the top step is over BUDGET, half the frames."""
    src = SRC / f'{word}.gif'
    duration = Image.open(src).info.get('duration') or 120
    base = word.split('~')[0]  # boire~v2: a variant drawing of boire (pipeline.py)
    frames = overlay.make(src, base, BIG.get(base), size=SIZE, frames_only=True)
    every = 1
    while 1000 / (duration * every) > MAX_FPS + 0.01:  # sources faster than 12 fps lose frames, never gain
        every += 1
    data = None
    for e in (every, every * 2):
        for lt, tt in LOSSY_STEPS:
            data = lossy_gif.encode(frames[::e], duration * e, 63, lt, tt)
            info = dict(colors=64, frames=len(frames[::e]), fps=round(1000 / (duration * e), 1), lossy=[lt, tt])
            if len(data) <= BUDGET:
                return data, info
    return data, info


def words_to_do(args):
    if args:
        return args
    scenes = json.loads((HERE / 'scenes100.json').read_text(encoding='utf-8'))
    return [w for w in scenes if (SRC / f'{w}.gif').exists()]


def sheet(names, manifest, path):
    """Left: old out2/final/<word>.gif frame 15 (240 px, shown at 320). Right: new deck GIF frame 15. KB under each."""
    rows = []
    for w in names:
        old = Image.open(SRC / 'final' / f'{w}.gif')
        old.seek(min(15, old.n_frames - 1))
        new = Image.open(OUT / manifest[w]['file'])
        new.seek(min(15 // max(1, 30 // new.n_frames), new.n_frames - 1))
        row = Image.new('RGB', (660, 262), 'white')
        row.paste(old.convert('RGB').resize(SIZE), (0, 0))
        row.paste(new.convert('RGB'), (340, 0))
        d = ImageDraw.Draw(row)
        d.text((4, 245), f'{w}  old {(SRC / "final" / f"{w}.gif").stat().st_size // 1024} KB (240 px)', fill='black')
        d.text((344, 245), f'new {manifest[w]["bytes"] // 1024} KB ({manifest[w]["fps"]} fps, lossy {manifest[w]["lossy"][0]})', fill='black')
        rows.append(row)
    out = Image.new('RGB', (660 * 2, 262 * ((len(rows) + 1) // 2)), 'white')
    for i, r in enumerate(rows):
        out.paste(r, (660 * (i % 2), 262 * (i // 2)))
    out.save(path)
    return path


def main(a):
    n_sheet = int(a[a.index('--sheet') + 1]) if '--sheet' in a else 0
    if '--sheet' in a:
        i = a.index('--sheet')
        a = a[:i] + a[i + 2:]
    OUT.mkdir(exist_ok=True)
    mpath = OUT / 'manifest.json'
    manifest = json.loads(mpath.read_text(encoding='utf-8')) if mpath.exists() else {}
    for w in words_to_do(a):
        data, info = build(w)
        sha = hashlib.sha256(data).hexdigest()
        name = f'{w}.{sha[:10]}.gif'
        old = manifest.get(w, {}).get('file')
        if old and old != name and (OUT / old).exists():
            (OUT / old).unlink()  # our own earlier output for this word, replaced by the new hash
        (OUT / name).write_bytes(data)
        manifest[w] = dict(file=name, bytes=len(data), sha256=sha, size=list(SIZE), source=f'out2/{w}.gif',
                           models=MODELS, **info)
        print(f'{w:12} {len(data) // 1024:4} KB  {info}' + ('  OVER BUDGET' if len(data) > BUDGET else ''))
    mpath.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding='utf-8')
    sizes = [v['bytes'] for v in manifest.values()]
    print(f'{len(sizes)} GIFs: avg {sum(sizes) / len(sizes) / 1024:.0f} KB, max {max(sizes) // 1024} KB, '
          f'over {BUDGET // 1024} KB: {sum(s > BUDGET for s in sizes)}')
    if n_sheet:
        names = sorted(random.Random(1647).sample([w for w in manifest if (SRC / 'final' / f'{w}.gif').exists()], n_sheet))
        print(sheet(names, manifest, OUT / 'compare.png'))


if __name__ == '__main__':
    main(sys.argv[1:])
