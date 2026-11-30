"""Final checks for lab.py (card #1497): integrity of the test inputs, scores, word-level bootstrap, samples.

    python lexicon/tools/word_ladder_proto/lab_report.py
"""
import glob, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lab
lab.wl.ts()


def per_sense(setname):
    qs, J = lab.jload('sets.json')[setname], [lab.jload(setname, f'judge_{j}.json') for j in lab.JUDGES]
    out = {}
    for v in lab.versions(setname):
        r = {}
        for i, q in qs.items():
            good = [(w, sum(j[f'{i}|{w}'] in 'AB' for j in J)) for w, *_ in v['words'].get(i, [])]
            ok = [w for w, g in good if g == 2]
            pts = 50 * min(len(ok), 12) / 12 + 50 * len({lab.wl.level(w, q['pos']) for w in ok}) / 6
            r[i] = (pts, len(good), sum(g == 0 for _, g in good), len(ok))
        out[v['id']] = r
    return qs, J, out


def total(rows):
    return sum(a[0] for a in rows) / len(rows) - 100 * sum(a[2] for a in rows) / max(sum(a[1] for a in rows), 1)


for l in lab.jload('test', 'judge_log.json'):
    print('judge', l['round'], l['judge'], 'decoys', l['decoys_rejected'], 'missing', l['missing'], l.get('note', ''))

# the V8 input must hold exactly the raw V7 words plus the V2 words, for every question
qs, J, R = per_sense('test')
for setname in ('dev', 'test'):
    inp = os.path.join(lab.LAB, 'io', f'{setname}_V8_s1p1.in.txt')
    shown = lab.to_ids({l.split('\t')[0]: set(l.rstrip('\n').split('候選：')[-1].split()) if '候選：' in l else set()
                        for l in open(inp, encoding='utf-8') if l.strip()}, inp.replace('.in.txt', '.out.tsv'))
    want = {i: set(lab.source_words(setname, 'raw:V7:1', i)) | set(lab.source_words(setname, 'V2', i))
            for i in lab.jload('sets.json')[setname]}
    print(setname, 'V8 input = V7 raw + V2 words on', sum(shown[i] == want[i] for i in want), 'of', len(want),
          'questions;', sum(map(len, want.values())), 'words')

lab.table('dev')
lab.table('test')

for setname in ('dev', 'test'):
    q2, _, S = per_sense(setname)
    ents = {}
    for i, q in q2.items():
        ents.setdefault((q['word'], q['pos']), []).append(i)
    keys, rng = list(ents), random.Random(1)
    boots = [[rng.choice(keys) for _ in keys] for _ in range(2000)]
    get = lambda v, es: total([S[v][i] for e in es for i in ents[e]])
    for a, b in (('V7', 'V0'), ('V7', 'V2'), ('V7', 'V8'), ('V7', 'V10'), ('V8', 'V10'), ('V10', 'V0')):
        d = sorted(get(a, s) - get(b, s) for s in boots)
        print(f'{setname} {a}-{b}: {get(a, keys) - get(b, keys):+.1f}  95% [{d[50]:+.1f}, {d[1949]:+.1f}]')

vs = {v['id']: v for v in lab.versions('test')}
union = {i: {x[0] for v in vs.values() for x in v['words'][i]} for i in qs}
valid = {i: {w for w in union[i] if all(j[f'{i}|{w}'] in 'AB' for j in J)} for i in qs}
print('test: accepted by both judges, all versions together: %.1f words, %.1f levels per sense' % (
    sum(map(len, valid.values())) / len(qs),
    sum(len({lab.wl.level(w, qs[i]['pos']) for w in valid[i]}) for i in qs) / len(qs)))
print('\nsamples (no mark = both judges accept, ? = one, x = none)')
for i in list(qs)[::9]:
    print(f"## {qs[i]['word']}（{lab.POSZH[qs[i]['pos']]}）{qs[i]['zh']}")
    for v in ('V0', 'V7', 'V8', 'V10'):
        print('  ', v, ' '.join(w + {2: '', 1: '?', 0: 'x'}[sum(j[f'{i}|{w}'] in 'AB' for j in J)]
                                for w, *_ in vs[v]['words'][i][:22]))
print('invalid files kept:', [os.path.basename(f) for f in glob.glob(os.path.join(lab.LAB, 'invalid', '*'))])
