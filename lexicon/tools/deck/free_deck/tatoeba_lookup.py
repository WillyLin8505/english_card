"""Free deck step 3: Tatoeba sentence id + owner for every example (the Examples field carries neither).
    python tatoeba_lookup.py <selection.json> <out tatoeba.json>
Exact text match in the local tatoeba_sentences table (lang fra); the English side is the linked sentence with the same text."""
import json, sys
sys.path.insert(0, 'D:/vibe_coding/english_card/lexicon/backend')
from sqlalchemy import text
from app import db
sel = json.load(open(sys.argv[1], encoding='utf-8'))
out = {}
with db.session_scope() as s:
    print(s.execute(text("select lang, count(*) from tatoeba_sentences where lang in ('fra','fr','eng','en') group by lang")).all())
    for o in sel['picked']:
        for x in o['examples']:
            rows = s.execute(text("select id, owner from tatoeba_sentences where lang='fra' and md5(text)=md5(:t) and text=:t order by id"), {'t': x['fr']}).all()
            rec = {'fr': [{'id': r.id, 'owner': r.owner} for r in rows], 'en': []}
            if rows and not x['en_ai']:
                ids = [r.id for r in rows]
                en = s.execute(text("select distinct t.id, t.owner from tatoeba_links l join tatoeba_sentences t on t.id = l.b "
                                    "where l.a = any(:ids) and t.lang='eng' and t.text=:t order by t.id"), {'ids': ids, 't': x['en']}).all()
                rec['en'] = [{'id': r.id, 'owner': r.owner} for r in en]
            out[x['fr']] = rec
json.dump(out, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False)
n = len(out); print('sentences', n, 'fr found', sum(bool(v['fr']) for v in out.values()), 'fr with owner', sum(bool(v['fr'] and v['fr'][0]['owner']) for v in out.values()),
                    'en found', sum(bool(v['en']) for v in out.values()))
