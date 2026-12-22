"""#1679 speed A/B on the 10 benchmark words (Card Manager 12/16, owner 「可不可以再優化五十趴的時間以上」).

Prepared only - nothing runs until Card Manager says so. Defaults in ltx100.py are NOT changed; this script patches
the module in memory and writes to its own folders, so out2/ltxpaw_paw_chibi_bench (= A, the current flow) stays.

  A  = out2/ltxpaw_paw_chibi_bench (already made 12/15 07:25-07:42 with the current flow: 3 stills + 4B ranking,
       LTX 73 frames @24 fps, seed 2 for every judge fail). Only re-judged here with today's looser Q8.
  B  = 1 still (seed 301, no 4B ranking), LTX 41 frames @12 fps (the card keeps every 2nd frame of 24 fps anyway,
       so it shows 12 fps), 35B judge, seed 2 only where seed 1 failed. -> out2/ltxpaw_paw_chibi_abB
  B0 = like B but LTX stays 73 frames @24 fps (separates "fewer stills" from "fewer frames"). -> ..._abB0

  python ab_speed.py rejudgeA      # copies A's clips to ..._abA and judges them with the current (looser) questions
  python ab_speed.py B             # or B0; times every phase -> <dir>/ab_timing.json
  python ab_speed.py sheet         # 25/50/85 % frames, A | B0 | B side by side -> out2/ab_speed_sheet.jpg

GPU rules hold: ComfyUI and 35B never run together (ltx100 swaps them), p.run rests 20 % (GPU_DUTY 0.8),
judge rests T*0.25 after each 35B call, 4B restored at the end.
"""
import json, shutil, sys, time
from pathlib import Path

MODE = sys.argv[1] if len(sys.argv) > 1 else ''
sys.argv = ['ltx100.py', 'fast', '--set', 'paw', '--paw', '--benchmark']  # same scenes, mascot, style as A
import ltx100 as L  # noqa: E402
import video_test as vt  # noqa: E402
from PIL import Image, ImageSequence  # noqa: E402

OUT = L.p.OUT
A_DIR = OUT / 'ltxpaw_paw_chibi_bench'
WORDS = [w for w in L.ms.BENCHMARK if w in L.SCN]


# Owner 12/16 「仓鼠可以拿东西，只是手指不要张开太像人的手就好了」 (Card Manager: B0/B use the new rule). Storyboards for the 10
# benchmark words rewritten by Claude so the paws may hold things; words whose old storyboard already fit keep it.
# Never write "fingers"/"hands" here: ltx100._paws() rewrites those words.
NEW_SCENES = {
    'crayon': ('a hamster sitting on a sheet of white paper holding a big yellow crayon upright in its small rounded paws, '
               'the tip of the crayon on the paper, a short yellow line on the paper',
               'The hamster moves the crayon across the paper and the yellow line grows longer.',
               'a hamster drawing a line with a yellow crayon it holds'),
    'prendre': ('close-up, a hamster on a kitchen table next to a small pile of sunflower seeds, picking up one seed '
                'in its small rounded paws',
                'The hamster lifts the seed to its mouth and stuffs it into its cheek, the cheek puffing up.',
                'a hamster taking a seed from a pile'),
    'donner': ('two hamsters on a table facing each other, one holding a big red strawberry in its small rounded paws '
               'toward the other',
               'The hamster hands the strawberry over and the other hamster takes it and sniffs it happily.',
               'one hamster giving a strawberry to another'),
    'ouvrir': ('side view, a hamster standing in front of a small closed wooden door, both small rounded paws pressed '
               'flat against the door',
               'The hamster pushes and the door swings open on its hinges, revealing a bright room behind it.',
               'a hamster opening a door'),
    'lampe': ('a hamster sitting on a desk at night next to a big desk lamp that is switched off, one small rounded paw '
              'pressing the round button on the lamp base',
              'The hamster presses the button, the lamp lights up with a warm glow and the hamster looks up at it happily.',
              'a hamster switching on a desk lamp'),
}


def _new_rule():
    for w, (sc, act, chk) in NEW_SCENES.items():
        L.SCN[w] = {'scene': sc, 'action': act, 'check': chk, 'by': 'Claude 12/16 (paws may hold, #1688)'}
        L.judge.CHECK[w] = chk


def _redirect(d):
    d.mkdir(parents=True, exist_ok=True)
    L.D, L.START, L.CLIP, L.FINAL, L.ENC = d, d / 'start', d / 'clip', d / 'final', d / 'encoded.json'


def _fps12():
    orig_graph, orig_small = vt.ltx_graph, vt.small

    def graph(*a, **k):
        g = orig_graph(*a, **k)
        g['7']['inputs']['frame_rate'] = 12.0
        g['11']['inputs']['frame_rate'] = 12
        return g

    vt.ltx_graph = graph
    vt.small = lambda src, out, word='boire', every=2, webp=True: orig_small(src, out, word=word, every=1, webp=webp)
    L.VLEN = 41  # 8k+1 for the LTX VAE; 41 frames @12 fps = 3.4 s (A: 73 @24 fps shown as 37 @12 fps = 3.0 s)


def run_b(name, fps12):
    d = OUT / f'ltxpaw_paw_chibi_ab{name}'
    _redirect(d)
    _new_rule()
    if fps12:
        _fps12()
    t, t0 = {}, time.time()

    def mark(k):
        nonlocal t0
        t[k] = round(time.time() - t0, 1)
        t0 = time.time()
        (d / 'ab_timing.json').write_text(json.dumps(t, indent=1), encoding='utf-8')
        L.p.n.log('ab_speed', name, k, t[k], 's')

    L.gen(WORDS, 1)            # still seed 301 + clip seed 1 in one ComfyUI session, encode on a CPU thread
    mark('stills+video1+encode')
    fails = L.failed_first(WORDS)  # 35B judges seed-1 clips
    mark('judge1')
    L.gen(fails, 2)
    mark('video2')
    L.finals(WORDS)            # 35B judges seed-2 clips, encodes the winners
    mark('judge2+finals')
    t['total'] = round(sum(v for k, v in t.items() if k != 'total'), 1)
    t['words'], t['seed2_words'] = len(WORDS), len(fails)
    (d / 'ab_timing.json').write_text(json.dumps(t, indent=1), encoding='utf-8')
    print(json.dumps(t, indent=1))


def rejudge_a():
    d = OUT / 'ltxpaw_paw_chibi_abA'
    if not (d / 'clip').exists():
        shutil.copytree(A_DIR / 'clip', d / 'clip')
        shutil.copytree(A_DIR / 'final', d / 'final')
        shutil.copy(A_DIR / 'finals.json', d / 'finals_orig.json')
    _redirect(d)
    t0 = time.time()
    res = L.judge_clips()
    print('A rejudged', len(res), 'clips in', round(time.time() - t0), 's;', sum(res.values()), 'pass')


def sheet():
    from PIL import ImageDraw
    cols = [('A', A_DIR), ('B0', OUT / 'ltxpaw_paw_chibi_abB0'), ('B', OUT / 'ltxpaw_paw_chibi_abB')]
    cols = [(n, d) for n, d in cols if (d / 'final').exists()]
    W, H = 240, 180
    img = Image.new('RGB', (110 + len(cols) * 3 * W, 24 + len(WORDS) * H), 'white')
    dr = ImageDraw.Draw(img)
    for ci, (n, d) in enumerate(cols):
        dr.text((110 + ci * 3 * W + 4, 4), f'{n}  (25 / 50 / 85 %)', fill='black')
        fj = json.loads((d / 'finals.json').read_text(encoding='utf-8')) if (d / 'finals.json').exists() else {}
        for ri, w in enumerate(WORDS):
            f = d / 'final' / f'{w}.webp'
            if not f.exists():
                continue
            fr = [x.convert('RGB') for x in ImageSequence.Iterator(Image.open(f))]
            for k, c in enumerate((0.25, 0.5, 0.85)):
                img.paste(fr[int(c * (len(fr) - 1))].resize((W, H)), (110 + ci * 3 * W + k * W, 24 + ri * H))
            v = fj.get(w, {})
            dr.text((110 + ci * 3 * W + 4, 24 + ri * H + 4), f"seed {v.get('seed')} judge {'ok' if v.get('passed') else 'x'}",
                    fill='red')
    for ri, w in enumerate(WORDS):
        dr.text((6, 24 + ri * H + H // 2), w, fill='black')
    out = OUT / 'ab_speed_sheet.jpg'
    img.save(out, quality=85)
    print(out)


if __name__ == '__main__':
    if MODE == 'rejudgeA':
        rejudge_a()
    elif MODE in ('B', 'B0'):
        run_b(MODE, fps12=(MODE == 'B'))
    elif MODE == 'sheet':
        sheet()
    else:
        print(__doc__)
