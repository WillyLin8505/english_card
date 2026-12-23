"""#1693: fr.wiktionary parsed HTML for each new word -> frhtml/<lemma>.html, through the shared Wikimedia gate (1 req/s)."""
import json, os, sys, time, urllib.request, urllib.parse, urllib.error
sys.path.insert(0, 'D:/vibe_coding/english_card/lexicon/backend')
from app import wikimedia_gate as gate
W = json.load(open(os.environ.get('WORDS', 'words_1001_1500.json'), encoding='utf-8'))
os.makedirs('frhtml', exist_ok=True)
UA = {'User-Agent': 'english-card-deck-tool/1.0'}
fail = []
for i, o in enumerate(W):
    p = 'frhtml/%s.html' % o['lemma']
    if os.path.exists(p):
        continue
    u = 'https://fr.wiktionary.org/w/api.php?action=parse&prop=text&format=json&formatversion=2&redirects=1&page=' + urllib.parse.quote(o['lemma'])
    for attempt in range(4):
        gate.wait_turn()
        try:
            d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60))
            gate.succeeded()
            if 'parse' in d:
                open(p, 'w', encoding='utf-8').write(d['parse']['text'])
            else:
                fail.append((o['lemma'], d.get('error', {}).get('code')))
            break
        except urllib.error.HTTPError as ex:
            if ex.code == 429:
                gate.penalize(ex.headers.get('Retry-After')); continue
            fail.append((o['lemma'], ex.code)); break
        except Exception as ex:
            time.sleep(5)
    if i % 50 == 49:
        print(i + 1, flush=True)
print('done', len(os.listdir('frhtml')), 'fail', fail)
