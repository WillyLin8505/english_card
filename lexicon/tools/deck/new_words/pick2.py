"""#1693: words ranked 1001-1500 for the French Top deck. Source: lexicon deck 10 (fr-basic-2000, wordfreq order),
positions 1000+. Skips lemmas already in the 1000-word deck (GUID frt+sha1(lemma)), names/abbreviations,
and words whose every kaikki entry of that POS is only a form of a word already in the deck."""
import sys, json, sqlite3, hashlib, re
sys.path.insert(0, 'D:/vibe_coding/english_card/lexicon/backend')
from sqlalchemy import select
from app import db, models as m
have = json.load(open('deck1000.json', encoding='utf-8'))
G = {r['guid'] for r in have}
LEM = set()
guid = lambda l: 'frt' + hashlib.sha1(l.encode()).hexdigest()[:12]
with db.session_scope() as s:
    items = [(i.position, i.lemma, i.pos, i.cefr, i.labels) for i in
             s.execute(select(m.DeckItem).where(m.DeckItem.deck_id == 11).order_by(m.DeckItem.position)).scalars()]
for p, l, *_ in items[:1000]:
    LEM.add(l)
# 1501-2000 (owner 12/22 「做完 1000 個新字」): deck 11 (fr-basic-3000, same order as deck 10, 1000 more words); skip 1001-1500 too
import os
START = int(os.environ.get('START', '1001'))
for o in (json.load(open('words_1001_1500.json', encoding='utf-8')) if START > 1001 else []):
    LEM.add(o['lemma']); G.add(o['guid'])
K = sqlite3.connect('D:/vibe_coding/english_card/lexicon/raw-data/kaikki-index.fr.sqlite3')
KPOS = {'noun': 'noun', 'verb': 'verb', 'adj': 'adj', 'adv': 'adv', 'pron': 'pron', 'prep': 'prep', 'det': 'det',
        'conj': 'conj', 'num': 'num', 'intj': 'intj'}
# hand checks (Claude, 12/22): names / brands / abbreviations / English words, and inflected forms of other words
DROP = {'martin': 'name', 'claude': 'name', 'marc': 'name', 'van': 'name particle', 'japon': 'country name', 'bordeaux': 'city name',
        'tv': 'abbreviation', 'us': 'abbreviation', 'post': 'English word', 'twitter': 'brand', 'permettant': 'participle of permettre',
        'dit': 'participle of dire', 'lettres': 'plural of lettre', 'paroles': 'plural of parole', 'amie': 'feminine of ami',
        'découvert': 'participle of découvrir', 'seine': 'river name', 'alain': 'name',
        # 1501-2000 (Claude 12/23)
        'guillaume': 'name', 'julien': 'name', 'olivier': 'name (olive tree is rare)', 'brésil': 'country name', 'devon': 'name',
        'black': 'English word', 'live': 'English word', 'big': 'English word', 'go': 'English word', 'news': 'English word',
        'show': 'English word', 'lover': 'English word', 'do': 'English word', 'san': 'name part', 'came': 'slang / English',
        'lol': 'internet slang', 'aura': 'future of avoir', 'soumis': 'participle of soumettre', 'connu': 'participle of connaître',
        'bel': 'form of beau', 'ha': 'interjection', 'ultra': 'prefix', 'henry': 'name', 'sexy': 'English word', 'micro-ordinateur': 'only 1 example; ordinateur is in the list'}
out, skip = [], []
for p, l, pos, cefr, labels in items[1000:]:
    if l in DROP:
        skip.append((l, DROP[l])); continue
    if guid(l) in G or l in LEM:
        skip.append((l, 'in deck')); continue
    ents = [json.loads(x) for (x,) in K.execute("select payload from entries where language='fr' and normalized=?", (l,))]
    same = [e for e in ents if e.get('pos') == KPOS.get(pos, pos)] or ents
    if not same:
        skip.append((l, 'no kaikki')); continue
    if all(e.get('pos') in ('name', 'abbrev', 'symbol') for e in ents) or pos in ('propn', 'name'):
        skip.append((l, 'name/abbr')); continue
    real = []
    for e in same:
        for sn in e.get('senses', []):
            fo = [f.get('word') for f in sn.get('form_of') or []]
            if fo and all(w in LEM or guid(w) in G for w in fo):
                continue
            if 'form-of' in (sn.get('tags') or []) and not fo:
                continue
            if sn.get('glosses'):
                real.append(sn['glosses'][-1])
    if not real:
        skip.append((l, 'form of deck word')); continue
    out.append({'lemma': l, 'pos': pos, 'rank': len(out) + START, 'list_position': p + 1, 'cefr': cefr,
                'meaning_en': real[0][:80], 'guid': guid(l)})
    if len(out) == 500:
        break
json.dump(out, open(os.environ.get('OUT', 'words_raw.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print(len(out), 'last list position', out[-1]['list_position'], 'skipped', len(skip))
for x in skip: print(' skip', x)
