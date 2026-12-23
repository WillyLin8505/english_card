"""Verification A report for the owner (card #1701): markdown, Traditional Chinese.

    python offline_report.py --delivered notes_D.json --run "<dir>=<title>" [--run ...] --tag 1951_2000
                             --md lexicon/docs/offline_build_verify_A_1223.md [--guid-fields f.json] [--words gamme,mail,...]
Each <dir> holds what offline_build.py wrote plus compare.json from offline_compare.py --json. The first --run is the
result that counts (side by side below); the others are shown as tables for reference.
The hand-written introduction is offline_verify_A_head.md beside this script (--head for another file): a rerun keeps it,
so its numbers have to be brought up to date by hand when the results change.
"""
import argparse, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import offline_compare as oc

CATS = oc.CATS
ZH = {'identical': '一樣', 'richer': '更完整', 'equivalent': '同等', 'pending_ai': '等 AI 補完', 'different': '內容不同', 'poorer': '比較少',
      'missing': '沒有'}
FZH = {'Rank': '排名', 'Word': '單字', 'Article': '冠詞', 'POS': '詞性', 'IPA': '音標', 'Audio': '發音 1', 'Audio2': '發音 2', 'Meaning': '主要意思',
       'English': '英文解釋', 'French': '法文解釋', 'Conjugation': '動詞變化', 'Forms': '變化形', 'Examples': '例句', 'Synonyms': '同義詞',
       'Antonyms': '反義詞', 'Homophones': '同音字', 'Derived': '衍生詞', 'Etymology': '詞源', 'Animation': '動畫'}
j = lambda p, d=None: json.load(open(p, encoding='utf-8')) if p and os.path.exists(p) else d


def table(c):
    out = ['| 欄位 | ' + ' | '.join(ZH[x] for x in CATS) + ' |', '|---|' + '---:|' * len(CATS)]
    for f in oc.FIELDS:
        out.append('| %s %s | ' % (FZH[f], f) + ' | '.join(str(c['table'][f].get(x, 0) or '') for x in CATS) + ' |')
    t = c['total']
    out.append('| **合計（950 格）** | ' + ' | '.join('**%d**' % t.get(x, 0) for x in CATS) + ' |')
    return '\n'.join(out)


def cell(field, s, n=260):
    it = oc.items(field, s)
    if field == 'Examples':
        return '%d 句' % len(it) + ('（其中 AI 寫的 %d 句）' % s.count('class="aib"') if 'class="aib"' in s else '')
    if it is not None and field != 'English':
        t = '、'.join(it) if it else ''
        ai = s.count('class="aib"')
        t = ('（%d 個' % len(it) + ('，其中 %d 個的英文是 AI 寫的）' % ai if ai else '）') + t) if it else ''
    else:
        t = oc.txt(s)
    t = t.replace('|', '／')
    n = 1100 if field == 'Etymology' else n
    return (t[:n] + '…' if len(t) > n else t) or '（空白）'


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--delivered', required=True); ap.add_argument('--run', action='append', required=True, help='<dir>=<title>')
    ap.add_argument('--tag', required=True); ap.add_argument('--md', required=True); ap.add_argument('--guid-fields')
    ap.add_argument('--words', default='')
    ap.add_argument('--head', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'offline_verify_A_head.md'))
    a = ap.parse_args(argv)
    D = {n['lemma']: n for n in j(a.delivered)}
    gf = j(a.guid_fields, {})
    for n in D.values():
        n['fields'].update(gf.get(n['guid'], {}))
    R = []
    for spec in a.run:
        d, _, title = spec.partition('=')
        R.append({'title': title or d, 'notes': {n['lemma']: n for n in j(os.path.join(d, 'notes_%s.json' % a.tag))},
                  'cmp': j(os.path.join(d, 'compare.json')), 'stats': j(os.path.join(d, 'offline_stats_%s.json' % a.tag)),
                  'todo': j(os.path.join(d, 'ai_todo.json')), 'plan': j(os.path.join(d, 'audio_plan_%s.json' % a.tag))})
    L = []
    if a.head and os.path.exists(a.head):
        L.append(open(a.head, encoding='utf-8').read().rstrip() + '\n')
    KIND = {'gloss': '相關字的英文', 'examples': '例句不足 10 句的字', 'forms': '變化形', 'ety': '詞源英譯'}
    for r in R:
        c, s, td = r['cmp'], r['stats'], r['todo']
        n = sum(c['total'].values())
        ok = sum(c['total'].get(x, 0) for x in oc.PASS)
        pend = c['total'].get('pending_ai', 0)
        L += ['## ' + r['title'], '',
              '- 花的時間：**%.0f 秒**（讀字典 %.1f、讀 Tatoeba 例句檔 %.1f、組卡 %.1f）；上網 0 次；AI 0 次（0 token）。' % (
                  s['seconds']['total'], s['seconds']['kaikki'], s['seconds']['tatoeba'], s['seconds']['build']),
              '- 一樣＋更完整＋同等：**%d／%d＝%.1f %%**（門檻 95 %%）。另有 %d 格在等 AI 補（不算過）；AI 補完後最多到 %.1f %%（推算）。' % (
                  ok, n, 100 * ok / n, pend, 100 * (ok + pend) / n),
              '- 留給 AI 補的：%s；沒有任何本機來源、AI 也不能寫的：%s。' % (
                  '、'.join('%s %d 項' % (KIND.get(x, x), v) for x, v in sorted(_count(td['items']).items())) or '0 項',
                  '、'.join('%s %d 個字' % (FZH.get(x, x), v) for x, v in sorted(_count(td['needs_source'], 'field').items())) or '0'),
              '- 錄音：要下載的檔案 %d 個（清單已列好，沒有下載）；第二段發音找不到真人、要用 Piper 代替的 %d 個字；例句錄音 %d 句全部用本機 Piper。' % (
                  s['downloads_planned'], s['piper_words'], s['piper_sentences'])]
        if c.get('ety_french'):
            e = c['ety_french']
            L.append('- 詞源的法文原文跟已交付的比：完全一樣 %d 個字、已交付的多一點（年代或標題）%d 個字、不一樣 %d 個字、沒得比 %d 個字。' % (
                e.get('fr_same', 0), e.get('fr_part', 0), e.get('fr_other', 0), e.get('n/a', 0)))
        L += ['', table(c), '']
    # the five words, first run only
    r = R[0]
    words = [w for w in a.words.split(',') if w] or list(D)[:5]
    L += ['## 五個字並排', '', '只列有差別的欄位；右邊是「%s」。' % r['title'].split('：')[-1],
          '同義詞／衍生詞「等 AI 補完」＝少掉的字都列在 `ai_todo.json` 等 AI 寫英文意思（補上後會標 AI）；本機版不會自己編。',
          '詞源那一格：已交付的是「法文原文＋AI 英譯（結尾有 AI）」；本機版只有法文原文，英譯等 AI 寫。', '']
    for w in words:
        d = D[w]['fields']
        L += ['### %s（第 %s 名，%s）' % (w, d['Rank'], oc.txt(d['POS'])), '', '| 欄位 | 已交付的卡 | 本機版 | 判定 |', '|---|---|---|---|']
        for f in oc.FIELDS:
            v = r['cmp']['rows'][w][f]
            if v == 'identical':
                continue
            if f in ('Audio', 'Audio2'):
                p = [x for x in r['plan'].values() if x['lemma'] == w and x['field'] == f]
                rec = '（沒有）' if not p else 'Piper 合成' if p[0]['kind'] == 'piper' else '真人：' + p[0]['commons_file']
                dd = 'Piper 合成' if 'frtop2_pp_' in d[f] else '真人錄音' if d[f] else '（沒有）'
                L.append('| %s | %s | %s | %s |' % (FZH[f], dd, rec, ZH[v]))
                continue
            L.append('| %s | %s | %s | %s |' % (FZH[f], cell(f, d[f]), cell(f, r['notes'][w]['fields'][f]), ZH[v]))
        L.append('')
    open(a.md, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print('wrote', a.md, len('\n'.join(L)), 'chars')
    return 0


def _count(items, key='kind'):
    c = {}
    for x in items:
        c[x[key]] = c.get(x[key], 0) + 1
    return c


if __name__ == '__main__':
    sys.exit(main())
