"""Build the App's word-ladder file from the V10 files (card #1558, issue #1876).

  python lexicon/tools/build_ladder_asset.py [--out FILE]

Reads every checked_batch_NN_v10_final.json and writes app/assets/compact/word_ladder_en.json (assets/compact/ is
already bundled, so pubspec.yaml stays as it is):
  senses   "<lexemeId>:<senseId>" -> group id, only links that closest_sense_id() makes and the bundled pack confirms
  heads    "<word>|<pos>" -> its group ids, most common meaning first
  meanings group id -> {"zh", "en"} (en = WordNet definition, "" for meanings WordNet does not have)
  groups   group id -> the headword and its synonyms with level and the Chinese of THIS meaning; related words are left
           out, so they can never be swapped in. A meaning without a synonym has no group.
Group ids are the admin's keys (v10-<word>-<pos>-<n>).
"""
import argparse
import json
import os
import re
import sqlite3
import sys
import zlib
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import import_word_ladder as iw
import word_ladder as wl

PACK = os.path.join(wl.ROOT, 'app', 'assets', 'lexicon', 'en-zh-TW.sqlite')
ASSET = os.path.join(wl.ROOT, 'app', 'assets', 'compact', 'word_ladder_en.json')


def definition(ssid):
    try:
        return wl.wordnet().synset(ssid) if ssid else None
    except Exception:  # an id that WordNet 2024 does not know
        return None


def read_pack(db):
    """The bundled pack's ids: lexeme id -> lemma, sense id -> lexeme id (senses are zlib JSON, one blob per word)."""
    lexemes, senses = {}, {}
    for i, head, blob in db.execute('select id, head, senses from lexemes'):
        lexemes[i] = json.loads(head)['lemma']
        for s in (json.loads(zlib.decompress(blob)) if blob else []):
            senses[s['id']] = i
    return lexemes, senses


def build(words, pack_lexemes, pack_senses):
    """pack_lexemes: lexeme id -> lemma in the bundled pack; pack_senses: sense id -> lexeme id (empty = not checked)."""
    doc = {'senses': {}, 'heads': {}, 'meanings': {}, 'groups': {}}
    st = Counter()

    def lexeme(w, pos):
        i = wl.lexeme_id(w, pos)
        if i is not None and pack_lexemes.get(i, '').lower() != w:
            st['lexeme ids not in the bundled pack'] += 1
            return None
        return i

    for e in words:
        taken, lid = set(), lexeme(e['word'], e['pos'])
        for n, s in enumerate(e['senses'], 1):
            ss = definition(s['ssid'])
            # every meaning claims its sense, with or without a ladder: a later one must not take it over
            sid = wl.closest_sense_id(e['word'], e['pos'], ss, taken) if ss is not None else None
            if sid is not None:
                taken.add(sid)
            if not s['members']:
                # still in heads, so a label with this meaning is not sent to another meaning's words
                st['meanings without synonyms (no group)'] += 1
            gid = f"v10-{e['word']}-{iw.norm_pos(e['pos'])}-{n}"
            doc['heads'].setdefault(f"{e['word']}|{e['pos']}", []).append(gid)
            doc['meanings'][gid] = {'zh': s['zh'], 'en': ss.definition() if ss is not None else ''}
            if sid is not None and lid is not None:
                if pack_senses and pack_senses.get(sid) != lid:
                    st['sense ids not in the bundled pack'] += 1
                else:
                    doc['senses'][f'{lid}:{sid}'] = gid
            if s['members']:
                head = {'w': e['word'], 'pos': e['pos'], 'level': e['level'], 'zh': s['zh']}
                doc['groups'][gid] = [{'lemma': m['w'], 'pos': m['pos'], 'cefr': m['level'], 'lexemeId': lexeme(m['w'], m['pos']),
                                       'zh': m['zh'], 'how': 'synonym', 'needs_photo_check': False}
                                      for m in [head] + s['members']]
    st.update({'meanings': len(doc['meanings']), 'groups': len(doc['groups']), 'sense links': len(doc['senses']),
               'words': sum(map(len, doc['groups'].values()))})
    return doc, st


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=ASSET)
    a = ap.parse_args()
    wl.ts()
    files = sorted(f for f in os.listdir(wl.OUT) if re.fullmatch(r'checked_batch_\d+_v10_final\.json', f))
    words = [w for f in files for w in json.load(open(os.path.join(wl.OUT, f), encoding='utf-8'))['words']]
    dup = [k for k, n in Counter((w['word'], w['pos']) for w in words).items() if n > 1]
    if not files or dup:
        sys.exit(f'files {files}; entries in more than one file: {dup[:10]}')
    db = sqlite3.connect(f'file:{PACK}?mode=ro', uri=True)
    lexemes, senses = read_pack(db)
    doc, st = build(words, lexemes, senses)
    tmp = a.out + '.tmp'
    json.dump(doc, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    os.replace(tmp, a.out)
    print(files, '->', a.out, os.path.getsize(a.out), 'bytes')
    print(dict(st))


if __name__ == '__main__':
    main()
