"""V10 (lab.py, card #1497) on a whole batch: one Opus pass per sense, words labelled A/B/N/X by itself (card #1537).

The prompt is the lab's V10 prompt, unchanged. A/B = synonyms (difficulty bar), N = related words (shown apart, never
swapped in), X = dropped. Nothing is imported.

    python v10_run.py senses 91 --cards 2  # Opus lists the common meanings -> checked_batch_91_opus.json (card #1557:
                                           # the Sonnet lists missed hand = pass, cool = fashionable, course = dish)
    python v10_run.py run 94 --cards 10    # senses of checked_batch_94_opus.json; finished cards are not run again
    python v10_run.py filter 94 3,9,10     # Sonnet (V7's grading prompt) checks the synonyms of cards that kept far more
                                           # words than the others; N -> related, X -> dropped
    python v10_run.py build 94 [--filtered]           # -> checked_batch_94_v10.json + a check report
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


SENSES = (
    '你要列出每個英文字（限這個詞性）現在常用的所有意思，給台灣的學習者看。'
    '輸入每個字先寫「字/詞性」，下面是編號的候選意思（英文定義 :: 例句），候選可能重複、冷門，也可能漏掉最常用的意思。\n'
    '- 每個常用意思一行，最常用的排最前面；包含常見的口語意思（例：hand 動詞「遞給」、cool「很酷的」、course「一道菜」）。\n'
    '- 候選有這個意思就寫它的編號；候選沒有就寫 +。意思幾乎一樣的候選只留一個，同一個編號不要用兩次。\n'
    '- 不要：過時、罕用、專業術語、人名地名、歧視或粗俗的意思，也不要片語（give up）的意思或字的時態變化形的意思。\n'
    '- 中文用台灣用語，短而清楚；容易混淆時加括號說明，例：（一段）時間、走（路）。\n'
    '輸出 TSV，每行：字/詞性<TAB>編號或 +<TAB>中文。每個字/詞性都要至少一行；真的沒有常用意思才寫一行：字/詞性<TAB>-<TAB>-。')


def sense_candidates(e):
    """Numbered candidates of one entry: its own senses, then the ones taken out because another word already had them."""
    out = [{k: x[k] for k in ('ssid', 'senseId', 'group', 'gloss', 'example')} for x in e['senses']]
    for x in e.get('shared') or []:
        ssid = (x.get('group') or '').removeprefix('g_')
        try:
            ss = wl.wordnet().synset(ssid)
        except Exception:  # hand-made group: no WordNet text to show
            continue
        if ss is not None and ssid not in {o['ssid'] for o in out}:
            out.append({'ssid': ssid, 'senseId': x.get('senseId'), 'group': x['group'], 'gloss': ss.definition() or '',
                        'example': (ss.examples() or [''])[0]})
    return out


def senses(batch, n):
    entries, d, rel = load(f'qwen_batch_{batch:02d}.json')['entries'], folder(batch), f'{lab.REL}/prod{batch}'
    final = os.path.join(wl.OUT, f'checked_batch_{batch:02d}_opus.json')
    if os.path.exists(final):
        sys.exit(final + ' exists')
    os.makedirs(d, exist_ok=True)
    cands, jobs = {f"{e['word']}/{e['pos']}": sense_candidates(e) for e in entries}, []
    names = list(cands)
    for p in range(1, n + 1):
        part = names[len(names) * (p - 1) // n:len(names) * p // n]
        inp, out = os.path.join(d, f'm{p}.in.txt'), os.path.join(d, f'm{p}.out.tsv')
        open(inp, 'w', encoding='utf-8').write('\n'.join(
            k + ''.join(f"\n {i} {c['gloss'].split(' / ')[0][:160]}" + (f" :: {c['example'][:90]}" if c['example'] else '')
                        for i, c in enumerate(cands[k], 1)) for k in part) + '\n')
        if not os.path.exists(out):
            jobs.append({'tag': f'm{p}', 'title': f'[上下游 V10] 第 {batch} 批意思清單（{p}/{n}）', 'out': out, 'model': 'opus',
                         'body': f'只讀 {rel}/m{p}.in.txt（{len(part)} 個字/詞性），只寫 {rel}/m{p}.out.tsv。\n{SENSES}\n'
                         f'寫完核對：{len(part)} 個字/詞性都有，編號沒有超出候選範圍。'})
    done = lab.jload(f'prod{batch}', 'sense_cards.json', default=[])
    done += [{'tag': t, **r} for t, r in lab.run_jobs(jobs).items()]
    lab.jsave(done, f'prod{batch}', 'sense_cards.json')
    got, bad = {k: [] for k in names}, []
    for p in range(1, n + 1):
        for line in open(os.path.join(d, f'm{p}.out.tsv'), encoding='utf-8-sig').read().splitlines():
            f = [x.strip() for x in line.split('\t')]
            if not line.strip():
                continue
            if len(f) != 3 or f[0] not in got:
                bad.append(line)
            elif f[1] != '-':
                c = cands[f[0]][int(f[1]) - 1] if f[1].isdigit() and 0 < int(f[1]) <= len(cands[f[0]]) else None
                if (f[1] != '+' and c is None) or not f[2] or (c and c['ssid'] and c['ssid'] in {x['ssid'] for x in got[f[0]]}):
                    bad.append(line)
                else:
                    got[f[0]].append({'ssid': c['ssid'] if c else None, 'senseId': c['senseId'] if c else None,
                                      'group': None, 'zh': f[2], 'zh_source': 'AI', 'gloss': c['gloss'] if c else ''})
            else:
                got[f[0]].append(None)
    empty = [k for k, v in got.items() if not v]
    if bad or empty:
        sys.exit(f'{len(bad)} bad lines {bad[:8]}; entries without a line {empty[:20]}')
    words = [{'word': e['word'], 'pos': e['pos'], 'senses': [x for x in got[f"{e['word']}/{e['pos']}"] if x]} for e in entries]
    for w in words:
        for k, x in enumerate(w['senses'], 1):
            x['group'] = 'g_' + x['ssid'] if x['ssid'] else f"g_b{batch}_{w['word']}_{w['pos']}_{k}"
    json.dump({'batch': batch, 'reviewer': 'Claude Opus (senses only)', 'words': words},
              open(final, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    S = [x for w in words for x in w['senses']]
    print(final, len(words), 'entries', len(S), 'senses, %.1f per entry;' % (len(S) / len(words)), 'added', sum(not x['ssid'] for x in S))
    print('entries without any sense:', [f"{w['word']}/{w['pos']}" for w in words if not w['senses']])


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


def rescue(q, kept, words):
    """lab.clean() plus the forms that fit because the headword has the same form (card #1557):
    people -> individuals, best -> finest, better -> wiser. Order and labels stay as the model gave them."""
    ok = {'people': lambda w, b: w == b + 's', 'thanks': lambda w, b: w == b + 's',
          'best': lambda w, b: w.endswith('est'), 'better': lambda w, b: w.endswith('er')}.get(q['word'])
    have = {x[0] for x in kept}
    if not ok or (q['word'] in ('best', 'better') and q['pos'] != 'adjective'):
        return kept
    out = list(kept)
    for w, zh, g in words:
        w = w.lower()
        base = wl.inflection_of(w, q['pos'], [])
        if w not in have and w.isalpha() and base and base.islower() and base not in have and base != q['word'] and ok(w, base):
            out.append((w, zh, g))
            have.add(w)
    return out


def card_rows(batch, p):
    d = folder(batch)
    rows, why = answer(os.path.join(d, f'p{p}.in.txt'), os.path.join(d, f'p{p}.out.tsv'))
    return rows if rows is not None else sys.exit(f'p{p}: {why}')


def filter_cards(batch, cards):
    qs, d, rel = questions(batch), folder(batch), f'{lab.REL}/prod{batch}'
    prompt = next(v for v in lab.jload('specs', 'final.json') if v['id'] == 'V7')['stages'][1]['prompt']
    jobs = []
    for p in cards:
        shown = {i: [x[0] for x in lab.clean(qs[i], [w for w in ws if w[2] in 'AB'])] for i, ws in card_rows(batch, p).items()}
        shown = {i: ws for i, ws in shown.items() if ws}
        inp, out = os.path.join(d, f'f{p}.in.txt'), os.path.join(d, f'f{p}.out.tsv')
        if os.path.exists(out):
            sys.exit(out + ' exists')
        lab.write_input(inp, list(shown), qs, shown)
        jobs.append({'tag': f'f{p}', 'title': f'[上下游 V10] 第 {batch} 批篩選（卡 {p}）', 'out': out, 'model': 'sonnet',
                     'body': f'只讀 {rel}/f{p}.in.txt（{len(shown)} 題、{sum(map(len, shown.values()))} 個字），只寫 {rel}/f{p}.out.tsv。'
                     '每題一行：編號、英文字（詞性）、這個意思的中文 [英文定義，和中文不一致時以中文為準]、候選字。\n' + prompt +
                     f'\n輸出 {len(shown)} 行，每個編號剛好一行，編號照抄、不要重新編號，欄位用 Tab 分隔。寫完核對行數，以及每個候選字都標了。'})
    done = [{'tag': t, **r} for t, r in lab.run_jobs(jobs).items()]
    lab.jsave(done, f'prod{batch}', 'filter_cards.json')
    for p in cards:
        print(f'f{p}: words', len(filter_labels(batch, p)), 'all labelled')


def filter_labels(batch, p):
    """(question id, word) -> label; every shown word must have one."""
    inp, out = (os.path.join(folder(batch), f'f{p}{x}') for x in ('.in.txt', '.out.tsv'))
    got = {(i, w.lower()): g for i, ws in lab.to_ids(lab.parse_shown(inp, out), out).items() for w, _, g in ws if g and g in 'ABNX'}
    m = json.load(open(inp.replace('.in.txt', '.map.json')))
    want = {(m[l.split('\t')[0]], w) for l in open(inp, encoding='utf-8') if l.strip()
            for w in l.rstrip('\n').split('候選：')[-1].split()}
    if want - set(got):
        sys.exit(f'f{p}: {len(want - set(got))} of {len(want)} words without a label')
    return {k: got[k] for k in want}


def build(batch, filtered=False):
    qs, d, rows, p = questions(batch), folder(batch), {}, 1
    while os.path.exists(os.path.join(d, f'p{p}.in.txt')):
        got, why = answer(os.path.join(d, f'p{p}.in.txt'), os.path.join(d, f'p{p}.out.tsv'))
        if got is None:
            sys.exit(f'p{p}: {why}')
        rows.update(got)
        p += 1
    if filtered:
        f = {}
        for n in range(1, p):
            if os.path.exists(os.path.join(d, f'f{n}.out.tsv')):
                f.update(filter_labels(batch, n))
        moved = Counter(f.values())
        rows = {i: [(w, zh, f.get((i, w.lower()), g) if g in 'AB' else g) for w, zh, g in ws] for i, ws in rows.items()}
        print('filter labels', dict(moved))
    if set(rows) != set(qs):
        sys.exit(f'{len(set(qs) - set(rows))} senses have no answer')
    src = load(f'checked_batch_{batch:02d}_opus.json')
    at = {(w['word'], w['pos']): w for w in src['words']}
    labels, dropped, odd = Counter(), [], []
    for i, q in qs.items():
        s = at[(q['word'], q['pos'])]['senses'][q['k']]
        assert s['zh'] == q['zh']
        labels.update(g for _, _, g in rows[i])
        use = [x for x in rows[i] if x[2] in 'ABN']
        kept = rescue(q, lab.clean(q, use), use)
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
    out = os.path.join(wl.OUT, f'checked_batch_{batch:02d}_v10{'_filtered' if filtered else ''}.json')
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
    if sys.argv[1] == 'run':
        run(b, int(sys.argv[4]) if '--cards' in sys.argv else 10)
    elif sys.argv[1] == 'senses':
        senses(b, int(sys.argv[4]) if '--cards' in sys.argv else 2)
    elif sys.argv[1] == 'filter':
        filter_cards(b, [int(x) for x in sys.argv[3].split(',')])
    else:
        build(b, '--filtered' in sys.argv)
