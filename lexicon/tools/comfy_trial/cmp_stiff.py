"""Owner 12/23 「直溜溜地站在畫面正中間…略顯呆板」: redraw 8 stiff 1051 words with the composition recipe
(scenescmp.json, energetic motion tail) and build an old-vs-new sheet.

    python cmp_stiff.py --set cmp --paw --style chibi
Out: out2/ltxcmp_paw_chibi/ (start, clip, final) and out2/ltxcmp_paw_chibi/old_vs_new.jpg
"""
import sys
from PIL import Image, ImageDraw
import ltx100 as L
import batch

OLD = L.p.OUT / 'ltx1051_paw_chibi' / '3f'


def main():
    words = list(L.SCN)
    if not batch.preflight(L):
        return 11
    lock = batch.comfy_lock(L)
    try:
        L.gen(words, 1)
    finally:
        lock.unlink(missing_ok=True)
    W, H, lab, gap = 220, 165, 150, 24
    r1 = L.p.OUT / 'ltxcmp_paw_chibi' / 'clip' if L.SET == 'cmp2' else None  # round 2: old / round 1 / round 2
    cols = 9 if r1 else 6
    im = Image.new('RGB', (lab + cols * (W + 4) + gap * (cols // 3 - 1), 44 + len(words) * (H + 10)), 'white')
    dr = ImageDraw.Draw(im)
    heads = ['舊（1051 批）', '第 1 輪（構圖字＋大動作）'] + (['第 2 輪（寬圖裁切＋姿勢優先）'] if r1 else [])
    for k, h in enumerate(heads):
        dr.text((lab + k * (3 * (W + 4) + gap), 8), h + ' 25/50/85 %', fill=(0, 110, 0) if k else 'black', font=batch._font(20))
    for r, w in enumerate(words):
        y = 44 + r * (H + 10)
        v = L.SCN[w]
        dr.text((6, y + 4), w, fill='black', font=batch._font(22))
        for j, t in enumerate((v['shot'], v['place'], v['pose'])):
            dr.text((6, y + 36 + j * 20), t, fill=(90, 90, 90), font=batch._font(15))
        o = OLD / f'{w}_3f.jpg'
        if o.exists():  # 3 frames side by side, 384 wide each + 8 px gaps
            oi = Image.open(o)
            for i in range(3):
                im.paste(oi.crop((i * 392, 0, i * 392 + 384, 288)).resize((W, H)), (lab + i * (W + 4), y))
        srcs = ([r1 / f'{w}_1.gif'] if r1 else []) + [L.CLIP / f'{w}_1.gif']
        for k, g in enumerate(srcs, start=1):
            for i, f in enumerate(batch.frames3(g)):
                im.paste(f.resize((W, H)), (lab + k * (3 * (W + 4) + gap) + i * (W + 4), y))
    out = L.D / 'old_vs_new.jpg'
    im.save(out, quality=85)
    print(out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
