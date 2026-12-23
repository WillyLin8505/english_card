"""fr_label_map.json: what the Wiktionnaire page shows for each tag of the French extract (card #1701).

    python learn_fr_labels.py --frhtml <dir of saved pages> --words <words.json> [--words ...] [--exclude 1951-2000]

The extract stores a definition's labels as English tags ("figuratively", "broadly", topic "music"); the page (and the cards
made from pages) shows "(Sens figuré)", "(Par extension)", "(Musique)". Nothing is guessed: the table is counted from pages
already on disk — for every definition found in both, a tag that stands alone against one label is one vote; a pair is
kept with >= 3 votes and >= 80 % of that tag's votes. A tag with no entry gets no label on the card.
--exclude keeps a range of ranks out of the count (the verification range, so it is not judged by its own pages).
"""
import argparse, json, os, re, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import offline_build as ob  # noqa: E402

LAB = re.compile(r'^\(([^)]*)\)\s*')


def split_labels(d):
    labs = []
    while True:
        m = LAB.match(d)
        if not m:
            return labs, d
        labs += [x.strip() for x in m.group(1).split(',') if x.strip()]
        d = d[m.end():]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--frhtml', required=True); ap.add_argument('--words', action='append', required=True)
    ap.add_argument('--exclude'); ap.add_argument('--out', default=ob.FR_LABELS)
    a = ap.parse_args(argv)
    lo, hi = map(int, a.exclude.split('-')) if a.exclude else (0, -1)
    words = [o for p in a.words for o in json.load(open(p, encoding='utf-8')) if not lo <= o['rank'] <= hi]
    FR = ob.FrWikt()
    FR.labels = {}
    pairs, used = [], 0
    for o in words:
        defs, _, _ = ob.frwikt(os.path.join(a.frhtml, o['lemma'] + '.html'), o['pos'])
        if not defs:
            continue
        used += 1
        by = {}
        for x in FR.block(o['lemma'], o['pos']):
            for s in x['senses']:
                if len(s['g']) == 1:
                    by.setdefault(s['g'][0].translate(ob.UNSUP).strip(), s)
        for d in defs:
            labs, rest = split_labels(d)
            s = by.get(rest)
            if s is None:
                continue
            raw = {str(r) for r in s.get('r') or []}
            pairs.append(([t for t in list(s.get('t') or []) + list(s.get('o') or [])], [x for x in labs if x not in raw]))
    votes = defaultdict(Counter)
    known = {}
    for _ in range(3):   # single against single first, then what is left once the known pairs are taken away
        votes.clear()
        for tags, labs in pairs:
            t = [x for x in tags if not (x in known and known[x] in labs)]
            lb = [x for x in labs if x not in {known[y] for y in tags if y in known}]
            if len(t) == 1 and len(lb) == 1:
                votes[t[0]][lb[0]] += 1
            for x in tags:
                if x in known and known[x] in labs:
                    votes[x][known[x]] += 1
        known = {t: c.most_common(1)[0][0] for t, c in votes.items()
                 if c.most_common(1)[0][1] >= 3 and c.most_common(1)[0][1] / sum(c.values()) >= 0.8}
    out = {'how': 'counted by learn_fr_labels.py from saved Wiktionnaire pages; tag -> label shown on the page',
           'pages': used, 'definitions_matched': len(pairs), 'excluded_ranks': a.exclude,
           'map': dict(sorted(known.items())), 'votes': {t: votes[t][l] for t, l in sorted(known.items())}}
    json.dump(out, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('pages', used, 'definitions matched', len(pairs), 'labels learned', len(known))
    print(', '.join('%s=%s' % kv for kv in sorted(known.items())))
    return 0


if __name__ == '__main__':
    sys.exit(main())
