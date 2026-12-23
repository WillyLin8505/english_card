"""Round 3 of the owner's 12/23 「直溜溜地站在畫面正中間」 comparison (Card Manager: 「繼續修第 2 輪」).

    python cmp3.py stills --set cmp3 --paw --style chibi [--seed 302 --words tirer,chaud]
        both chibi writings (QSTYLE A = full style after the pose words, B = head ratio kept, 'full body' dropped) for each
        word, same seed -> out2/ltxcmp3_paw_chibi/r3/<w>_<A|B>_<seed>.png and r3/ab_sheet.jpg. Claude then writes
        r3/pick.json {word: {"q": "A"|"B", "seed": 301, "why": "..."}}.
    python cmp3.py clips --set cmp3 --paw --style chibi
        picked stills -> start/<w>_0.png, seed-1 clips, four-column sheet old / round 1 / round 2 / round 3.
"""
import json
import shutil
import sys
from PIL import Image, ImageDraw
import ltx100 as L
import batch

R3 = L.D / 'r3'
OLD = L.p.OUT / 'ltx1051_paw_chibi' / '3f'
R1 = L.p.OUT / 'ltxcmp_paw_chibi' / 'clip'
R2 = L.p.OUT / 'ltxcmp2_paw_chibi' / 'clip'


def arg(k, d):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


def stills():
    seed = int(arg('--seed', 301))
    words = arg('--words', ','.join(L.SCN)).split(',')
    R3.mkdir(parents=True, exist_ok=True)
    if not batch.preflight(L):
        return 11
    lock = batch.comfy_lock(L)

    def work():
        for w in words:
            for q in 'AB':
                out = R3 / f'{w}_{q}_{seed}.png'
                if out.exists():
                    continue
                src, sec = L.run(L.still_for(w, seed, q), 'images')
                shutil.copy(src, R3 / f'{w}_{q}_{seed}_wide.png')
                L.save_still(w, src, out, seed)
                L.p.n.log('cmp3 still', w, q, seed, sec, 's')
    try:
        L.p.with_comfy(work)
    finally:
        lock.unlink(missing_ok=True)
    W, H, lab = 416, 312, 170
    rows = [w for w in L.SCN if any(R3.glob(f'{w}_A_*.png'))]
    seeds = sorted({int(f.stem.split('_')[-1]) for f in R3.glob('*_A_*.png') if not f.stem.endswith('wide')})
    cols = [(q, s) for s in seeds for q in 'AB']
    im = Image.new('RGB', (lab + len(cols) * (W + 6), 44 + len(rows) * (H + 8)), 'white')
    dr = ImageDraw.Draw(im)
    for k, (q, s) in enumerate(cols):
        dr.text((lab + k * (W + 6), 8), f"{q} seed {s}  " + ('全部風格字放在姿勢後' if q == 'A' else '留頭身比、拿掉 full body'),
                fill='black', font=batch._font(18))
    for r, w in enumerate(rows):
        y = 44 + r * (H + 8)
        v = L.SCN[w]
        dr.text((6, y + 4), w, fill='black', font=batch._font(22))
        for j, t in enumerate((v['shot'], v['place'], v['pose'])):
            dr.text((6, y + 36 + j * 20), t, fill=(90, 90, 90), font=batch._font(15))
        for k, (q, s) in enumerate(cols):
            f = R3 / f'{w}_{q}_{s}.png'
            if f.exists():
                im.paste(Image.open(f).convert('RGB').resize((W, H)), (lab + k * (W + 6), y))
    im.save(R3 / 'ab_sheet.jpg', quality=85)
    print(R3 / 'ab_sheet.jpg')
    return 0


def clips():
    pick = json.loads((R3 / 'pick.json').read_text(encoding='utf-8'))
    words = [w for w in L.SCN if pick.get(w, {}).get('q')]
    L.START.mkdir(parents=True, exist_ok=True)
    for w in words:
        shutil.copy(R3 / f"{w}_{pick[w]['q']}_{pick[w]['seed']}.png", L.START / f'{w}_0.png')
    if not batch.preflight(L):
        return 11
    lock = batch.comfy_lock(L)
    try:
        L.gen(words, 1)
    finally:
        lock.unlink(missing_ok=True)
    W, H, lab, gap = 200, 150, 190, 22
    heads = ['舊（1051 批）', '第 1 輪', '第 2 輪（裁切）', '第 3 輪（整張縮小補背景）']
    im = Image.new('RGB', (lab + 12 * (W + 4) + gap * 3, 44 + len(L.SCN) * (H + 10)), 'white')
    dr = ImageDraw.Draw(im)
    for k, h in enumerate(heads):
        dr.text((lab + k * (3 * (W + 4) + gap), 8), h + ' 25/50/85 %', fill=(0, 110, 0) if k == 3 else 'black',
                font=batch._font(20))
    for r, w in enumerate(L.SCN):
        y = 44 + r * (H + 10)
        v = L.SCN[w]
        dr.text((6, y + 4), w, fill='black', font=batch._font(22))
        for j, t in enumerate((v['shot'], v['place'], v['pose'])):
            dr.text((6, y + 34 + j * 19), t, fill=(90, 90, 90), font=batch._font(15))
        pk = pick.get(w, {})
        dr.text((6, y + 96), f"第3輪：{pk.get('q') or '—'} seed {pk.get('seed', '')}", fill=(0, 110, 0), font=batch._font(15))
        o = OLD / f'{w}_3f.jpg'
        if o.exists():
            oi = Image.open(o)
            for i in range(3):
                im.paste(oi.crop((i * 392, 0, i * 392 + 384, 288)).resize((W, H)), (lab + i * (W + 4), y))
        for k, g in enumerate((R1 / f'{w}_1.gif', R2 / f'{w}_1.gif', L.CLIP / f'{w}_1.gif'), start=1):
            if g.exists():
                for i, f in enumerate(batch.frames3(g)):
                    im.paste(f.resize((W, H)), (lab + k * (3 * (W + 4) + gap) + i * (W + 4), y))
    out = L.D / 'old_r1_r2_r3.jpg'
    im.save(out, quality=85)
    print(out)
    return 0


if __name__ == '__main__':
    sys.exit(stills() if sys.argv[1] == 'stills' else clips())
