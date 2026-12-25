"""Free deck step 2b: Commons author / licence for the few recordings whose local record has no author name.
    python lookup_authors.py <selection.json> <out author_overrides.json>
One imageinfo request per 50 titles, through the shared wikimedia_gate. Metadata only, no file downloads."""
import json, sys, re, urllib.request, urllib.parse, html
sys.path.insert(0, 'D:/vibe_coding/english_card/lexicon/backend')
from app import wikimedia_gate as gate
sel = json.load(open(sys.argv[1], encoding='utf-8'))
pages = sorted({r['source_page'] for o in sel['picked'] for r in o['files'] if r.get('origin') == 'commons' and not r.get('author')})
titles = {'File:' + urllib.parse.unquote(p.split('File:')[-1]).replace('_', ' '): p for p in pages}
out = {}
names = list(titles)
for i in range(0, len(names), 50):
    u = 'https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode({'action': 'query', 'titles': '|'.join(names[i:i + 50]),
        'prop': 'imageinfo', 'iiprop': 'extmetadata', 'format': 'json', 'formatversion': 2})
    gate.wait_turn()
    r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'english-card-deck-tool/1.0'}), timeout=60)); gate.succeeded()
    norm = {n['to']: n['from'] for n in r['query'].get('normalized', [])}
    for pg in r['query']['pages']:
        t = norm.get(pg['title'], pg['title'])
        if pg.get('missing') or not pg.get('imageinfo'):
            out[titles[t]] = {'missing': True}; continue
        em = pg['imageinfo'][0]['extmetadata']
        txt = lambda k: ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', em.get(k, {}).get('value', ''))).split())
        out[titles[t]] = {'artist': txt('Artist'), 'license': txt('LicenseShortName'), 'credit': txt('Credit'), 'attribution_required': txt('AttributionRequired')}
json.dump(out, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))
