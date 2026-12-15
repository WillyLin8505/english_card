"""#1679 (Card Manager 12/15): judge existing clips again with the new questions - no redrawing, one 35B session.

New questions: Q6 by part of speech (verbs: doing the action; other words: does the scene show the word) and Q8 human-like
hands (yes = fail). Q1-Q8 on the frame at 85 %, plus Q8 alone on the frames at 25 % and 50 % (hands show up mid-clip).
    python rejudge_q6.py
Clips: (1) the 71 new clips already imported (out2/ltxpaw_paw, final seed), (2) every clip of the 26 words that kept the
old animation (keep_old.json), (3) the current-style benchmark (out2/ltxpaw_paw_bench, judged with the old Q6).
Writes rejudge_q6.json {clip: 0|1} + rejudge_q6_detail.json next to each set's clipjudge35.json (those stay as they are).
"""
import json, sys, time
sys.argv0 = list(sys.argv)
sys.argv = [sys.argv[0], 'judge', '--set', 'paw', '--paw']
import ltx100 as L, judge  # noqa: E402
from PIL import Image, ImageSequence  # noqa: E402

O = L.p.OUT
P = O / 'ltxpaw_paw'
keep = json.loads((P / 'keep_old.json').read_text(encoding='utf-8'))
fin = json.loads((P / 'finals.json').read_text(encoding='utf-8'))
pick = json.loads((O / 'anim_pick.json').read_text(encoding='utf-8'))
new71 = [w for w, v in pick.items() if v['set'] == 'ltxpaw_paw']
JOBS = [(P, [P / 'clip' / f"{w}_{fin[w]['seed']}.gif" for w in new71] +
         [g for w in keep for g in sorted((P / 'clip').glob(f'{w}_*.gif'))]),
        (O / 'ltxpaw_paw_bench', sorted((O / 'ltxpaw_paw_bench' / 'clip').glob('*.gif')))]


def work(url):
    for d, clips in JOBS:
        f, fd = d / 'rejudge_q6.json', d / 'rejudge_q6_detail.json'
        res = json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}
        det = json.loads(fd.read_text(encoding='utf-8')) if fd.exists() else {}
        tmp = d / '_frame.png'
        for g in clips:
            if g.stem in res or not g.exists():
                continue
            w = g.stem.rsplit('_', 1)[0]
            fr = [x.convert('RGB') for x in ImageSequence.Iterator(Image.open(g))]
            t0 = time.time()
            hands = []
            for c in (0.25, 0.5):
                fr[int(c * (len(fr) - 1))].save(tmp)
                hands.append(judge.hands(tmp, url))
            fr[int(0.85 * (len(fr) - 1))].save(tmp)
            v = judge.score(tmp, w, url)
            v['hands_25_50'], v['pos'] = hands, judge.POS.get(w, '?')
            v['sec'] = round(time.time() - t0, 1)
            res[g.stem], det[g.stem] = int(L._yes(v) and not any(hands)), v
            f.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
            fd.write_text(json.dumps(det, ensure_ascii=False, indent=1), encoding='utf-8')
            print(d.name, g.stem, res[g.stem], {q: v.get(q) for q in ('q1', 'q4', 'q5', 'q6', 'q7', 'q8')}, hands, flush=True)
    if '--hold' in sys.argv0:
        hold()


HOLD_FLAG = O / 'release35.flag'


def hold(max_hours=3):
    """Card Manager 12/15: keep 35B on :8793 for the translation session (#1682) after the rejudge, so both share one
    model swap. Waits until out2/release35.flag exists (or max_hours), then with_judge's finally puts 4B back (this
    process is the only one that restores 4B)."""
    HOLD_FLAG.unlink(missing_ok=True)
    print('35B HOLD on :8793 - create', HOLD_FLAG, 'to release', flush=True)
    L.p.n.log('rejudge_q6: 35B held for the translation session')
    t0 = time.time()
    while not HOLD_FLAG.exists() and time.time() - t0 < max_hours * 3600:
        time.sleep(20)
    print('35B released after', round((time.time() - t0) / 60), 'min', flush=True)


if __name__ == '__main__':
    print(sum(len(c) for _, c in JOBS), 'clips')
    judge.with_judge(work, '35b')
    r = json.loads((P / 'rejudge_q6.json').read_text(encoding='utf-8'))
    bad71 = sorted(w for w in new71 if not r.get(f"{w}_{fin[w]['seed']}"))
    saved = sorted({k.rsplit('_', 1)[0] for k, v in r.items() if v and k.rsplit('_', 1)[0] in keep})
    print(len(bad71), 'of 71 imported fail the new questions:', bad71)
    print(len(saved), 'of', len(keep), 'kept-old words now pass:', saved)
