"""Compact sqlite index of the French-edition Wiktionnaire extract (card #1701, owner 12/23).

    python -I -X utf8 lexicon/tools/deck/new_words/build_frwikt_index.py [<dump .jsonl.gz>] [<index .sqlite3>]

The dump (kaikki.org, raw-data/kaikki-frwiktionary/kaikki.org-dictionary-Francais.jsonl.gz, 400 MB gz / 3.3 GB text) is
downloaded data: this script only reads it as text (gzip stream, json.loads), is run with -I, uses the standard library
only and never unpacks it to disk. One pass; the index goes beside the dump:
    entries(word, pos, n, payload)   payload = json with only what the deck needs:
        pos, pos_title, tags, ety (etymology_texts), senses [{g: glosses, t: tags, o: topics, r: raw_tags, f: 1 if form-of}],
        syn / ant / der / rel [words], sounds [{audio, mp3_url, ipa}] (recordings only) + ipa, hom [homophones],
        en [{w: English translation, i: sense_index}]
    meta(key, value)                 source file, its size and mtime, rows, seconds
Quotations (senses[].examples) are left out: they have no English translation, so the cards cannot use them.
offline_build.py reads the index; rebuild it when the dump is replaced (meta 'source_size' tells).
"""
import gzip, json, os, sqlite3, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.abspath(os.path.join(HERE, '..', '..', '..', 'raw-data', 'kaikki-frwiktionary'))
DUMP = os.path.join(RAW, 'kaikki.org-dictionary-Francais.jsonl.gz')
INDEX = os.path.join(RAW, 'frwiktionary-index.sqlite3')
words_of = lambda xs: list(dict.fromkeys(x.get('word') for x in xs or [] if isinstance(x, dict) and isinstance(x.get('word'), str) and x.get('word')))


def compact(e):
    senses = []
    for s in e.get('senses') or []:
        d = {'g': [g for g in s.get('glosses') or [] if isinstance(g, str)]}
        for k, short in (('tags', 't'), ('topics', 'o'), ('raw_tags', 'r')):
            if s.get(k):
                d[short] = s[k]
        if s.get('form_of') or s.get('alt_of'):
            d['f'] = 1
        if d['g']:
            senses.append(d)
    sounds, ipa, hom = [], '', []
    for s in e.get('sounds') or []:
        if s.get('audio') and s.get('mp3_url'):
            sounds.append({k: s[k] for k in ('audio', 'mp3_url', 'ipa', 'raw_tags') if s.get(k)})
        elif s.get('ipa') and not ipa:
            ipa = s['ipa']
        if s.get('homophone'):
            hom.append(s['homophone'])
    p = {'pos': e.get('pos'), 'pos_title': e.get('pos_title'), 'senses': senses}
    for k, v in (('tags', e.get('tags')), ('ety', e.get('etymology_texts')), ('syn', words_of(e.get('synonyms'))),
                 ('ant', words_of(e.get('antonyms'))), ('der', words_of(e.get('derived'))), ('rel', words_of(e.get('related'))),
                 ('sounds', sounds), ('ipa', ipa), ('hom', hom),
                 ('en', [{'w': t['word'], 'i': t.get('sense_index')} for t in e.get('translations') or []
                         if t.get('lang_code') == 'en' and isinstance(t.get('word'), str) and t.get('word')])):
        if v:
            p[k] = v
    return p


def main(argv=None):
    a = (argv if argv is not None else sys.argv[1:])
    dump = a[0] if a else DUMP
    index = a[1] if len(a) > 1 else INDEX
    t0 = time.time()
    tmp = index + '.building'
    if os.path.exists(tmp):
        os.remove(tmp)
    c = sqlite3.connect(tmp)
    c.executescript('PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF;'
                    'CREATE TABLE entries(word TEXT NOT NULL, pos TEXT, n INTEGER, payload TEXT NOT NULL);'
                    'CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);')
    rows, skipped, batch = 0, 0, []
    with gzip.open(dump, 'rt', encoding='utf-8') as fh:
        for n, ln in enumerate(fh):
            try:
                e = json.loads(ln)
            except ValueError:
                skipped += 1
                continue
            w = e.get('word')
            if e.get('lang_code') != 'fr' or not isinstance(w, str) or not w:
                skipped += 1
                continue
            batch.append((w, e.get('pos'), n, json.dumps(compact(e), ensure_ascii=False, separators=(',', ':'))))
            if len(batch) >= 20000:
                c.executemany('insert into entries values(?,?,?,?)', batch)
                rows += len(batch)
                batch = []
                if rows % 400000 == 0:
                    print(rows, 'rows', round(time.time() - t0), 's', flush=True)
    c.executemany('insert into entries values(?,?,?,?)', batch)
    rows += len(batch)
    c.execute('CREATE INDEX ix_word ON entries(word)')
    st = os.stat(dump)
    secs = round(time.time() - t0, 1)
    c.executemany('insert into meta values(?,?)', [('source', os.path.basename(dump)), ('source_size', str(st.st_size)),
                                                   ('source_mtime', str(int(st.st_mtime))), ('rows', str(rows)),
                                                   ('skipped', str(skipped)), ('build_seconds', str(secs)),
                                                   ('built', time.strftime('%Y-%m-%d %H:%M:%S'))])
    c.commit()
    c.close()
    os.replace(tmp, index)
    print('index', index, rows, 'rows, skipped', skipped, ',', round(os.path.getsize(index) / 1e6), 'MB,', secs, 's')
    return 0


if __name__ == '__main__':
    sys.exit(main())
