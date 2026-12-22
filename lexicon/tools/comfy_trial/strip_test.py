"""#1688 (Card Manager 12/16): does one 35B call on a 3-frame strip (25/50/85 %) agree with Claude as well as the
current per-frame judging (Q1-Q8 on 85 % + Q8 alone on 25/50 %)? Judging only, no drawing. Resumable.
Clips with a Claude decision:
  round 3: final clip of the 81 words (Claude used 55, delivery3 + delivery4 chibi), per-frame = ltxpaw3_paw_chibi_rj1216
  benchmark A / B0 / B: final clip of the 10 words, Claude OK/NG from the 12/16 sheet, per-frame = each set's clipjudge35
    python strip_test.py          -> out2/strip_test.json + agreement table
"""
import json, sys, time
sys.argv = ['ltx100.py', 'judge', '--set', 'paw3', '--paw', '--hidepaws']
import ltx100 as L, judge  # noqa: E402
from PIL import Image, ImageSequence  # noqa: E402

O = L.p.OUT
from pathlib import Path  # noqa: E402
N = Path(r'C:\Users\USER\AppData\Roaming\Claude\side-session-notes\local_00e626ee-15b6-451b-8a08-619a0f5661be\paw_1679')
rd = lambda p: json.loads(Path(p).read_text(encoding='utf-8'))
used = {x['lemma'] for x in rd(N / 'delivery3' / 'guid_animation.json')} | \
       {x['lemma'] for x in rd(N / 'delivery4' / 'guid_animation.json') if x.get('version') == 'chibi'}
BW = ['boire', 'manger', 'prendre', 'crayon', 'livre', 'tasse', 'ouvrir', 'courir', 'lampe', 'donner']
CLAUDE = {'A': '1110100110', 'B0': '1111110100', 'B': '1011110000'}
SCN_PAW = rd(L.p.HERE / 'scenespaw.json')
sys.argv = ['x']
import ab_speed  # noqa: E402  (only for NEW_SCENES; importing it re-imports nothing heavy)

JOBS = []  # (key, gif, word, check, claude_ok, perframe_ok)
r3 = O / 'ltxpaw3_paw_chibi'
fin3, pf3 = rd(r3 / 'finals.json'), rd(O / 'ltxpaw3_paw_chibi_rj1216' / 'clipjudge35.json')
for w, v in fin3.items():
    st = f"{w}_{v['seed']}"
    JOBS.append((f'r3:{st}', r3 / 'clip' / f'{st}.gif', w, judge.CHECK[w], w in used, bool(pf3.get(st))))
for g, d, fin_d in (('A', 'ltxpaw_paw_chibi_abA', 'ltxpaw_paw_chibi_bench'), ('B0', 'ltxpaw_paw_chibi_abB0', None),
                    ('B', 'ltxpaw_paw_chibi_abB', None)):
    fin, pf = rd(O / (fin_d or d) / 'finals.json'), rd(O / d / 'clipjudge35.json')
    for i, w in enumerate(BW):
        st = f"{w}_{fin[w]['seed']}"
        chk = ab_speed.NEW_SCENES[w][2] if g != 'A' and w in ab_speed.NEW_SCENES else SCN_PAW[w]['check']
        JOBS.append((f'{g}:{st}', O / d / 'clip' / f'{st}.gif', w, chk, CLAUDE[g][i] == '1', bool(pf.get(st))))

F = O / 'strip_test.json'
res = rd(F) if F.exists() else {}


def work(url):
    tmp = O / '_strip.png'
    for k, gif, w, chk, _, _ in JOBS:
        if k in res:
            continue
        fr = [x.convert('RGB') for x in ImageSequence.Iterator(Image.open(gif))]
        judge.strip_image([fr[int(c * (len(fr) - 1))] for c in (0.25, 0.5, 0.85)], tmp)
        t0 = time.time()
        v = judge.score_strip(tmp, w, url, check=chk)
        v['sec'] = round(time.time() - t0, 1)
        v['ok'] = L._yes(v)
        res[k] = v
        F.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
    L.p.n.log('strip_test judged', len(JOBS), 'clips')


def report():
    out = {}
    for part, pre in (('round3', ('r3:',)), ('bench', ('A:', 'B0:', 'B:')), ('all', ('r3:', 'A:', 'B0:', 'B:'))):
        js = [j for j in JOBS if j[0].startswith(pre) and j[0] in res]
        n = len(js)
        out[part] = {'clips': n,
                     'perframe_agree_claude': sum(j[5] == j[4] for j in js),
                     'strip_agree_claude': sum(bool(res[j[0]]['ok']) == j[4] for j in js),
                     'perframe_pass': sum(j[5] for j in js), 'strip_pass': sum(bool(res[j[0]]['ok']) for j in js),
                     'claude_ok': sum(j[4] for j in js),
                     'strip_sec_avg': round(sum(res[j[0]]['sec'] for j in js) / max(n, 1), 1)}
    det = [round(v.get('sec', 0), 1) for v in rd(O / 'ltxpaw3_paw_chibi_rj1216' / 'clipjudge35_detail.json').values()]
    out['perframe_sec_avg_round3'] = round(sum(det) / len(det), 1)
    (O / 'strip_test_summary.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    if any(k not in res for k, *_ in JOBS):
        judge.with_judge(work, '35b')
    report()
