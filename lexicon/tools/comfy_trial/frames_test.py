"""Card Manager 12/23 test (b): 73 vs 49 frames (3 s vs 2 s @24 fps) on 5 words - is the action finished, seconds saved.

    python frames_test.py --set 1351 --paw --style chibi

Same still (seed 301) and seed 1 for both lengths, one ComfyUI session, waits on out2/comfy.lock like batch.
Out: out2/test_frames/ (clips, times.json, frames_73_vs_49.jpg: per word 25/50/85 % of each length + seconds).
"""
import json, shutil, sys, time
from PIL import Image, ImageDraw
import ltx100 as L
import batch

WORDS = ['glace', 'échelle', 'champion', 'balle', 'lait']
LENS = (73, 49)
D = L.p.OUT / 'test_frames'
# Card Manager 12/23 (owner approved): 8 words of a running batch, its APPROVED start stills (start/<w>_0.png), the
# batch's own video prompt (keep-view + no zoom). --words a,b,c or the first 8 approved in claude_judge_start.json.
if (L.START / '..' / 'claude_judge_start.json').exists() or '--words' in sys.argv:
    if '--words' in sys.argv:
        WORDS = sys.argv[sys.argv.index('--words') + 1].split(',')
    else:
        _j = json.loads((L.D / 'claude_judge_start.json').read_text(encoding='utf-8'))
        WORDS = [w for w, v in _j.items() if v.get('ok') and (L.START / f'{w}_0.png').exists()][:8]
    D = L.p.OUT / f'test_frames_{L.SET}'


def main():
    D.mkdir(parents=True, exist_ok=True)
    tf = D / 'times.json'
    times = batch._rd(tf, {})
    if not batch.preflight(L):
        return 11
    lock = batch.comfy_lock(L)
    try:
        def work():
            for w in WORDS:
                st = D / f'{w}_still.png'
                if not st.exists() and (L.START / f'{w}_0.png').exists():
                    shutil.copy(L.START / f'{w}_0.png', st)
                if not st.exists():
                    src, sec = L.run(L.still_graph(L.pair(w)[0], 301, w in L.CROWD), 'images')
                    shutil.copy(src, st)
            try:
                L.p.rt.post('/free', {'unload_models': True, 'free_memory': True})
            except Exception:
                pass
            inp = L.p.rt.COMFY / 'ComfyUI' / 'input'
            for w in WORDS:
                name = 'frtest_' + ''.join(c for c in w if c.isascii() and c.isalpha()) + '.png'
                Image.open(D / f'{w}_still.png').convert('RGB').resize((L.VW, L.VH), Image.LANCZOS).save(inp / name)
                for n in LENS:
                    out = D / f'{w}_{n}.gif'
                    if out.exists():
                        continue
                    t0 = time.time()
                    g = L.vt.ltx_graph(name, L.motion_text(w), 1, w=L.VW, h=L.VH, length=n)
                    src, sec = L.run(L._vneg(g) if L._composed(w) else g, 'gifs')
                    shutil.copy(src, out)
                    times[f'{w}_{n}'] = round(sec if isinstance(sec, (int, float)) else time.time() - t0, 1)
                    batch._wr(tf, times)
                    L.p.n.log('frames_test', w, n, times[f'{w}_{n}'], 's')
        L.p.with_comfy(work)
    finally:
        lock.unlink(missing_ok=True)
    # sheet
    W, H, lab = 200, 150, 150
    im = Image.new('RGB', (lab + 6 * (W + 4) + 20, 40 + len(WORDS) * (H + 8)), 'white')
    dr = ImageDraw.Draw(im)
    dr.text((6, 6), '73 格（3 秒）                                             49 格（2 秒）      各取 25/50/85 %', fill='black',
            font=batch._font(18))
    for r, w in enumerate(WORDS):
        y = 40 + r * (H + 8)
        dr.text((6, y + 6), w, fill='black', font=batch._font(20))
        for k, n in enumerate(LENS):
            dr.text((6, y + 40 + k * 24), f'{n} 格 {times.get(f"{w}_{n}", "?")} s', fill=(90, 90, 90), font=batch._font(15))
            for i, f in enumerate(batch.frames3(D / f'{w}_{n}.gif')):
                im.paste(f.resize((W, H)), (lab + (k * 3 + i) * (W + 4) + (16 if k else 0), y))
    im.save(D / 'frames_73_vs_49.jpg', quality=85)
    t73 = sum(times[f'{w}_73'] for w in WORDS) / len(WORDS)
    t49 = sum(times[f'{w}_49'] for w in WORDS) / len(WORDS)
    print(json.dumps({'avg_73_s': round(t73, 1), 'avg_49_s': round(t49, 1), 'saved_pct': round(100 * (1 - t49 / t73), 1)}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
