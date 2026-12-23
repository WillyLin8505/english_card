"""#1693: lexicon API data for the 500 new words -> words.json [{lemma, pos, cefr, rank, guid, data}] (same shape as deck35)."""
import json, urllib.request, urllib.parse, concurrent.futures as cf, os
W = json.load(open(os.environ.get('WORDS', 'words_1001_1500.json'), encoding='utf-8'))
out = json.load(open('words.json', encoding='utf-8')) if os.path.exists('words.json') else {}
def get(o):
    if o['lemma'] in out and out[o['lemma']].get('data'):
        return o['lemma'], out[o['lemma']]
    try:
        d = json.load(urllib.request.urlopen('http://127.0.0.1:5173/api/words/fr/en/' + urllib.parse.quote(o['lemma'], safe=''), timeout=180))
        return o['lemma'], dict(o, data=d)
    except Exception as e:
        return o['lemma'], dict(o, data=None, err=str(e))
with cf.ThreadPoolExecutor(3) as ex:
    for i, (l, v) in enumerate(ex.map(get, W)):
        out[l] = v
        if i % 50 == 49:
            json.dump(out, open('words.json', 'w', encoding='utf-8'), ensure_ascii=False); print(i + 1, flush=True)
json.dump(out, open('words.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('done', len(out), 'errors', [l for l, v in out.items() if not v.get('data')])
