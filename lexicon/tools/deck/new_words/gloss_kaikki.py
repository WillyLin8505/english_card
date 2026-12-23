"""#1693 step 5: English gloss for every synonym / antonym / derived word on the cards (prep.json 'rel').
kaikki (English Wiktionary) first, first sense, <= 50 chars -> gloss.json {word: [gloss, is_ai]}; the rest -> gloss_todo.json
for the Claude reviewer (AI, marked)."""
import json, sqlite3, re, os
K = sqlite3.connect('D:/vibe_coding/english_card/lexicon/raw-data/kaikki-index.fr.sqlite3')
P = json.load(open('prep.json', encoding='utf-8'))
GL = json.load(open('gloss.json', encoding='utf-8')) if os.path.exists('gloss.json') else {}
def shorten(g, n=50):
    g = re.sub(r'\s*\([^)]*\)', '', g).strip().rstrip('.')
    if len(g) <= n:
        return g
    g = re.split(r';|\.\s', g)[0]
    out = ''
    for p in g.split(', '):
        if out and len(out) + len(p) + 2 > n:
            break
        out = (out + ', ' if out else '') + p
    return out if len(out) <= n + 10 else ''
todo = {}
for r in P['rel']:
    w = r['w']
    if w in GL:
        continue
    g = ''
    for (pl,) in K.execute("select payload from entries where language='fr' and normalized=?", (w,)):
        e = json.loads(pl)
        for s in e.get('senses', []):
            if s.get('form_of') or 'form-of' in (s.get('tags') or []):
                continue
            if s.get('glosses'):
                g = shorten(s['glosses'][-1]); break
        if g:
            break
    if g:
        GL[w] = [g, False]
    else:
        todo.setdefault(w, {'word': w, 'of': r['src'], 'kind': r['kind']})
json.dump(GL, open('gloss.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
json.dump(list(todo.values()), open('gloss_todo.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print('kaikki', sum(1 for v in GL.values() if not v[1]), 'todo', len(todo))
