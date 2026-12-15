"""#1679 (Card Manager 12/14, option 1): does the 4B pick the same start still as 35B?

For the two trials kept in %TEMP% (ltxpaw_paw_try4_1214 = 5 mid-action storyboards, ltxpaw_paw_trial5c_1214 =
5 hamster-action storyboards) the 4B scores the same 3 stills per word with judge.QS (calls through model_gate) and
picks like paw_stills does (first that passes, else most points). Writes compare_rank.json and a sheet:
each row = the 3 stills, green frame = 35B pick, blue bar = 4B pick.
    python compare_rank.py <sheet.jpg>
"""
import json, os, sys, time
from pathlib import Path
from PIL import Image, ImageDraw
import judge

H = Path(__file__).resolve().parent
T = Path(os.environ['TEMP'])
TRIALS = [('try4', T / 'ltxpaw_paw_try4_1214', T / 'scenespaw_try3.json'),
          ('5c', T / 'ltxpaw_paw_trial5c_1214', T / 'scenespaw_trial5c.json')]


def pick(vs):
    return next((i for i, v in enumerate(vs) if v['ok']), max(range(len(vs)), key=lambda i: vs[i]['points']))


def main(sheet):
    rows, res = [], []
    for name, d, scn in TRIALS:
        chk = json.loads((d / 'stillcheck.json').read_text(encoding='utf-8'))
        sc = json.loads(scn.read_text(encoding='utf-8'))
        for w, c in chk.items():
            judge.CHECK[w] = sc[w]['check']
            stills = [d / 'start' / f'{w}_s{i}.png' for i in range(3)]
            t0 = time.time()
            vs = [judge.score_still(p, w, judge.URLS['4b']) for p in stills]
            sec = round((time.time() - t0) / 3, 1)
            b35 = c['still']
            p35 = [t['points'] for t in c['tries']]
            # 35B stopped at the first pass, so it may have scored fewer than 3; compare picks only
            r = {'trial': name, 'word': w, 'pick35': b35, 'points35': p35, 'pick4b': pick(vs),
                 'points4b': [v['points'] for v in vs], 'same': pick(vs) == b35, 'sec_per_still': sec}
            res.append(r)
            rows.append((r, stills))
            print(name, w, '35B', b35, p35, '4B', r['pick4b'], r['points4b'], 'same' if r['same'] else 'DIFF', sec, 's', flush=True)
    (H / 'compare_rank.json').write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
    W, Hh, L = 220, 165, 22
    im = Image.new('RGB', (W * 3, (Hh + L) * len(rows)), 'white')
    dr = ImageDraw.Draw(im)
    for k, (r, stills) in enumerate(rows):
        y = k * (Hh + L)
        dr.text((4, y + 4), f"{r['trial']} {r['word']}: 35B={r['pick35']} {r['points35']}  4B={r['pick4b']} {r['points4b']}"
                + ('  same' if r['same'] else '  DIFFERENT'), fill='black')
        for i, p in enumerate(stills):
            im.paste(Image.open(p).convert('RGB').resize((W, Hh)), (i * W, y + L))
            if i == r['pick35']:
                dr.rectangle((i * W + 2, y + L + 2, i * W + W - 3, y + L + Hh - 3), outline=(0, 170, 0), width=5)
            if i == r['pick4b']:
                dr.rectangle((i * W + 10, y + L + Hh - 18, i * W + W - 10, y + L + Hh - 8), fill=(30, 90, 230))
    im.save(sheet, quality=80)
    same = sum(r['same'] for r in res)
    print(f'{same}/{len(res)} same pick, {sum(r["sec_per_still"] for r in res) / len(res):.1f} s per still (4B)')


if __name__ == '__main__':
    main(sys.argv[1])
