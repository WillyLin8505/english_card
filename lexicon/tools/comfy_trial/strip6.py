"""Card #1721 / playbook 坑 18: judge every clip on 6 frames in a row.
    python strip6.py <set> <seed> [words]   -> out2/ltx<set>_paw_chibi/strip6_<seed>/sheet_NN.jpg (5 clips per sheet)
    python strip6.py <set> review           -> delivery/review_sheet.jpg, 6 frames per delivered clip (from final/<w>.webp)"""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageSequence
D = Path(__file__).resolve().parent / 'out2' / f'ltx{sys.argv[1]}_paw_chibi'
F = ImageFont.truetype('C:/Windows/Fonts/msjh.ttc', 20)


def frames(p, n=6):
    fr = [f.convert('RGB') for f in ImageSequence.Iterator(Image.open(p))]
    idx = [round(i * (len(fr) - 1) / (n - 1)) for i in range(n)]
    return [fr[i].resize((256, 192), Image.LANCZOS) for i in idx]


def sheet(rows, out, per=5):
    out.parent.mkdir(exist_ok=True)
    for n in range(0, len(rows), per):
        part = rows[n:n + per]
        im = Image.new('RGB', (6 * 260 + 4, len(part) * 224 + 4), 'white')
        dr = ImageDraw.Draw(im)
        for r, (label, p) in enumerate(part):
            for c, f in enumerate(frames(p)):
                im.paste(f, (4 + c * 260, 4 + r * 224))
            dr.text((6, 4 + r * 224 + 194), label, fill='black', font=F)
        im.save(str(out).replace('NN', f'{n // per + 1:02d}'), quality=85)
    print('sheets', (len(rows) + per - 1) // per, 'clips', len(rows))


if sys.argv[2] == 'review':
    G = json.loads((D / 'delivery' / 'guid_animation.json').read_text(encoding='utf-8'))
    rows = [(f"{x['lemma']}  →  取代 {x.get('replaces')}", D / 'delivery' / 'media' / x['media']) for x in G]
    sheet(rows, D / 'delivery' / 'review_sheet_NN.jpg', per=len(rows) or 1)
    (D / 'delivery' / 'review_sheet_01.jpg').replace(D / 'delivery' / 'review_sheet.jpg')
else:
    seed = sys.argv[2]
    ws = sys.argv[3:] or sorted(p.stem.rsplit('_', 1)[0] for p in (D / 'clip').glob(f'*_{seed}.gif'))
    sheet([(f'{w}  (seed {seed})', D / 'clip' / f'{w}_{seed}.gif') for w in ws], D / f'strip6_{seed}' / 'sheet_NN.jpg')
