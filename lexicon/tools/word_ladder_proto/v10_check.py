"""Quality check of a V10 production batch (card #1537) against the lab's blind labels, without new judging:
the lab's 121 senses are part of batch 94, so every word the two judges already saw can be scored.
Words they never saw are counted as unjudged, not as right. Also lists members that need a look."""
import json, os, re, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lab
wl = lab.wl
wl.ts()

doc = json.load(open(os.path.join(wl.OUT, 'checked_batch_94_v10%s.json' % ('_filtered' if '--filtered' in sys.argv else '')), encoding='utf-8'))
at = {(w['word'], w['pos'], s['zh']): s for w in doc['words'] for s in w['senses']}
for part in ('members', 'related'):
    for setname in ('dev', 'test'):
        J = [lab.jload(setname, f'judge_{j}.json') for j in lab.JUDGES]
        c, wrong, total = Counter(), [], 0
        for i, q in lab.jload('sets.json')[setname].items():
            for m in at[(q['word'], q['pos'], q['zh'])][part]:
                labs = [j.get(f"{i}|{m['w']}") for j in J]
                total += 1
                if None in labs:
                    c['unjudged'] += 1
                    continue
                good = sum(x in 'AB' for x in labs)
                c[('wrong', 'disputed', 'valid')[good]] += 1
                if not good:
                    wrong.append(f"{q['word']}【{q['zh']}】→{m['w']}({''.join(labs)})")
        n = total - c['unjudged']
        print(part, setname, total, 'words,', n, 'judged:', {k: f'{c[k]} ({c[k] / max(n, 1):.1%})' for k in ('valid', 'disputed', 'wrong')})
        if part == 'members':
            print('  wrong:', wrong)

rows = [(w, s, part, m) for w in doc['words'] for s in w['senses'] for part in ('members', 'related') for m in s[part]]
name = lambda r: f"{r[0]['word']}【{r[1]['zh']}】→{r[3]['w']}={r[3]['zh']}"
simp = set('这为们个来时会对说国过还后见发经长问题实现开关动认识让书买卖车东乐爱')
print('simplified characters:', [name(r) for r in rows if set(r[3]['zh']) & simp][:20])
print('mainland words:', [name(r) for r in rows if re.search('信息|視頻|視屏|質量|軟件|網絡|屏幕|打印|優化|用戶|菜單|默認|項目|水平線|土豆|出租車|鼠標|幼兒園', r[3]['zh'])][:20])
print('no Chinese / Latin letters in zh:', [name(r) for r in rows if not re.search('[一-鿿]', r[3]['zh']) or re.search('[A-Za-z]', r[3]['zh'])][:20])
print('synonyms that are not common words:', [name(r) for r in rows if r[2] == 'members' and not wl.common(r[3]['w'])][:40])
odd = [name(r) for r in rows if r[2] == 'members' and wl.lexdb() and not wl.wordnet().synsets(r[3]['w'])]
print('synonyms WordNet does not know:', len(odd), odd[:40])
