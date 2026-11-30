"""V10 (lab.py, card #1497) on a whole batch: one Opus pass per sense, words labelled A/B/N/X by itself (card #1537).

The prompt is the lab's V10 prompt, unchanged. A/B = synonyms (difficulty bar), N = related words (shown apart, never
swapped in), X = dropped. Nothing is imported.

    python v10_run.py run 94 --cards 10    # senses of checked_batch_94_opus.json; finished cards are not run again
    python v10_run.py build 94             # -> checked_batch_94_v10.json + a check report
"""
import json, os, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lab
wl = lab.wl


def load(n):
    return json.load(open(os.path.join(wl.OUT, n), encoding='utf-8'))


def questions(batch):
    src = load(f'qwen_batch_{batch:02d}.json')
    gloss = {(e['word'], e['pos'], s['ssid']): s['gloss'].split(' / ')[0][:110]
             for e in src['entries'] for s in e['senses'] if s['ssid']}
    qs, n = {}, 0
    for w in load(f'checked_batch_{batch:02d}_opus.json')['words']:
        for k, s in enumerate(w['senses']):
            n += 1
            qs[str(n)] = {'word': w['word'], 'pos': w['pos'], 'k': k, 'zh': s['zh'],
                          'gloss': gloss.get((w['word'], w['pos'], s['ssid']), '')}
    return qs


def folder(batch):
    return os.path.join(lab.LAB, f'prod{batch}')


def parts(qs, n):
    """Split into n cards of about the same size; all senses of one entry stay on one card."""
    out, ids = [[] for _ in range(n)], list(qs)
    key = lambda i: (qs[i]['word'], qs[i]['pos'])
    cur = 0
    for x, i in enumerate(ids):
        if x and key(i) != key(ids[x - 1]) and x >= len(ids) * (cur + 1) / n:
            cur += 1
        out[cur].append(i)
    return out


def answer(inp, out):
    """Rows of one card by question id, or the reason why they cannot be used."""
    if not os.path.exists(out):
        return None, 'no output'
    m = json.load(open(inp.replace('.in.txt', '.map.json')))
    lines = [l for l in open(out, encoding='utf-8-sig').read().splitlines() if l.strip()]
    nums = [l.split('\t')[0].strip() for l in lines]
    if sorted(nums) != sorted(m):
        return None, f'{len(nums)} lines for {len(m)} questions, or wrong numbers'
    rows = lab.parse(out)
    bad = sum(not g or g not in 'ABNX' for ws in rows.values() for _, _, g in ws)
    toks = sum(len(l.split('\t')[1].replace('|', ' ').split()) for l in lines if '\t' in l and l.split('\t')[1].strip() != '-')
    kept = sum(map(len, rows.values()))
    if bad or kept != toks:
        return None, f'{bad} words without a label, {toks - kept} unreadable'
    return {m[k]: v for k, v in rows.items()}, ''


def run(batch, n):
    qs, d = questions(batch), folder(batch)
    os.makedirs(d, exist_ok=True)
    prompt = next(v for v in lab.jload('specs', 'final.json') if v['id'] == 'V10')['stages'][0]['prompt']
    rel = f'{lab.REL}/prod{batch}'
    jobs = []
    for p, part in enumerate(parts(qs, n), 1):
        inp, out = os.path.join(d, f'p{p}.in.txt'), os.path.join(d, f'p{p}.out.tsv')
        lab.write_input(inp, part, qs, {i: [] for i in part})
        if answer(inp, out)[0] is not None:
            continue
        if os.path.exists(out):
            os.replace(out, out + f'.bad{int(os.path.getmtime(out))}')
        body = (f'只讀 {rel}/p{p}.in.txt（{len(part)} 題），只寫 {rel}/p{p}.out.tsv。'
                '每題一行：編號、英文字（詞性）、這個意思的中文 [英文定義，和中文不一致時以中文為準]。\n' + prompt +
                f'\n輸出 {len(part)} 行，每個編號剛好一行，編號照抄、不要重新編號，欄位用 Tab 分隔；'
                '沒有字就寫「編號<TAB>-」。寫完核對行數和編號。')
        jobs.append({'tag': f'p{p}', 'title': f'[上下游 V10] 第 {batch} 批（{p}/{n}）', 'body': body, 'out': out, 'model': 'opus'})
    print(len(qs), 'senses;', len(jobs), 'cards to run', flush=True)
    done = lab.jload(f'prod{batch}', 'cards.json', default=[])
    done += [{'tag': t, **r} for t, r in lab.run_jobs(jobs).items()]
    lab.jsave(done, f'prod{batch}', 'cards.json')
    for p in range(1, n + 1):
        rows, why = answer(os.path.join(d, f'p{p}.in.txt'), os.path.join(d, f'p{p}.out.tsv'))
        print(f'p{p}', 'ok' if rows is not None else 'NOT USABLE: ' + why)
    print('all cards: out %d, cache write %d, cache read %d, longest %.1f min' % (
        *(sum(c.get(k, 0) for c in done) for k in ('out', 'cw', 'cr')), max(c.get('min', 0) for c in done)))
    print('model problems:', [c for c in done if any(k in c for k in ('error', 'error_model', 'error_usage'))])


def build(batch):
    qs, d, rows, p = questions(batch), folder(batch), {}, 1
    while os.path.exists(os.path.join(d, f'p{p}.in.txt')):
        got, why = answer(os.path.join(d, f'p{p}.in.txt'), os.path.join(d, f'p{p}.out.tsv'))
        if got is None:
            sys.exit(f'p{p}: {why}')
        rows.update(got)
        p += 1
    if set(rows) != set(qs):
        sys.exit(f'{len(set(qs) - set(rows))} senses have no answer')
    src = load(f'checked_batch_{batch:02d}_opus.json')
    at = {(w['word'], w['pos']): w for w in src['words']}
    labels, dropped, odd = Counter(), [], []
    for i, q in qs.items():
        s = at[(q['word'], q['pos'])]['senses'][q['k']]
        assert s['zh'] == q['zh']
        labels.update(g for _, _, g in rows[i])
        kept = lab.clean(q, [x for x in rows[i] if x[2] in 'ABN'])
        dropped += [f"{q['word']}→{w}" for w, _, g in rows[i] if g in 'ABN' and w.lower() not in {x[0] for x in kept}]
        s['members'], s['related'] = [], []
        for w, zh, g in kept:
            if wl.offensive(w):
                dropped.append(f"{q['word']}→{w} (offensive)")
                continue
            if not zh:
                odd.append(f"{q['word']}→{w}: no zh")
            m = {'w': w, 'pos': q['pos'], 'zh': zh, 'zh_source': 'AI', 'level': wl.level(w, q['pos']), 'label': g}
            s['related' if g == 'N' else 'members'].append(m)
    for w in src['words']:
        w['level'] = wl.level(w['word'], w['pos'])
    src['reviewer'] = 'Claude Opus V10'
    out = os.path.join(wl.OUT, f'checked_batch_{batch:02d}_v10.json')
    json.dump(src, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    S = [s for w in src['words'] for s in w['senses']]
    print(out, len({w['word'] for w in src['words']}), 'words', len(src['words']), 'entries', len(S), 'senses')
    print('labels', dict(labels), '| synonyms', sum(len(s['members']) for s in S), '| related', sum(len(s['related']) for s in S))
    print('senses without synonyms', sum(not s['members'] for s in S), '| without any word', sum(not s['members'] and not s['related'] for s in S))
    print('levels per sense %.2f' % (sum(len({m['level'] for m in s['members']}) for s in S) / len(S)))
    print('cleaned out', len(dropped), dropped[:40])
    print('problems', odd[:20])


if __name__ == '__main__':
    wl.ts()
    b = int(sys.argv[2])
    run(b, int(sys.argv[4]) if '--cards' in sys.argv else 10) if sys.argv[1] == 'run' else build(b)
