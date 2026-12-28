"""Free deck step 4: build hamster_french_free200.apkg + credits.html + words.json + report.json, then verify.

    .ankienv\\Scripts\\python.exe build_free200.py <work dir> <owner media dir (read only)> <out dir>

<work dir> holds a COPY of the owner's collection.anki2 plus selection.json (select_words.py) and tatoeba.json
(tatoeba_lookup.py). Nothing is written outside <work dir> and <out dir>; the owner's collection is never opened.
On the copy: deck "Hamster French::Free 200", the cards of the 200 notes moved into it, export without scheduling
(legacy .apkg, so old clients can import it). GUIDs and the note type are untouched. Verification imports the .apkg into
a brand-new collection and checks notes / cards / new state / media / deck / note type / field text.
"""
import sys, os, json, re, shutil, html, hashlib, time, zipfile, collections, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
FULL = os.environ.get('DECK_FULL') == '1'  # the subscribers' deck: every word (select_words.py with the same DECK_FULL=1)
DECK = 'Hamster French' if FULL else 'Hamster French::Free 200'
NAME = 'hamster_french_full' if FULL else 'hamster_french_free200'
MID = 1796342400001
LIC_URL = [(r'^CC0', 'https://creativecommons.org/publicdomain/zero/1.0/'), (r'^Public domain', 'https://creativecommons.org/publicdomain/mark/1.0/'),
           (r'^CC BY-SA 2\.0 fr', 'https://creativecommons.org/licenses/by-sa/2.0/fr/'), (r'^CC BY 2\.0 fr', 'https://creativecommons.org/licenses/by/2.0/fr/'),
           (r'^CC BY-SA (\d\.\d)', 'https://creativecommons.org/licenses/by-sa/%s/'), (r'^CC BY (\d\.\d)', 'https://creativecommons.org/licenses/by/%s/')]
e = lambda t: html.escape(str(t or ''), quote=True)


def lic_link(lic):
    for rx, url in LIC_URL:
        m = re.match(rx, lic, re.I)
        if m:
            return '<a href="%s">%s</a>' % (url % m.groups() if '%s' in url else url, e(lic))
    return e(lic)


def refs(flds):
    return set(re.findall(r'\[sound:([^\]]+)\]', flds)) | set(re.findall(r'src="([^"]+)"', flds))


def audio_cell(r):
    if r['origin'] == 'piper':
        return 'Piper TTS (synthetic voice)'
    if r['origin'] == 'azure':
        return 'Microsoft Azure Speech (synthetic voice)'
    who = e(r.get('author')) or 'see file page'
    if r.get('author_inferred'):
        who += ' (uploader; the file page names no author)'
    title = urllib.parse.unquote(r['source_page'].split('File:')[-1]).replace('_', ' ')
    return '<a href="%s">%s</a><br>%s — %s' % (e(r['source_page']), e(title), who, lic_link(r['license']))


def credits_html(picked, tat, built):
    rows, trow = [], []
    for o in picked:
        a = {r['kind']: r for r in o['files'] if r['kind'] in ('Audio', 'Audio2')}
        rows.append('<tr><td>%d</td><td lang="fr">%s</td><td>%s</td><td>%s</td></tr>' % (
            o['rank'], e(o['word']), audio_cell(a['Audio']) if 'Audio' in a else '', audio_cell(a['Audio2']) if 'Audio2' in a else ''))
        parts = []
        for x in o['examples']:
            t = tat.get(x['fr']) or {}
            if t.get('fr'):
                f = t['fr'][0]
                s = '<a href="https://tatoeba.org/sentences/show/%d">#%d</a> %s' % (f['id'], f['id'], e(f['owner'] or 'unknown'))
                if t.get('en'):
                    n = t['en'][0]
                    s += ' · en <a href="https://tatoeba.org/sentences/show/%d">#%d</a> %s' % (n['id'], n['id'], e(n['owner'] or 'unknown'))
                parts.append(s)
            else:
                parts.append('AI-written example: “%s”' % e(x['fr']))
        trow.append('<tr><td>%d</td><td lang="fr">%s</td><td>%s</td></tr>' % (o['rank'], e(o['word']), '<br>'.join(parts)))
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>{'Hamster French' if FULL else 'Hamster French — Free 200'}: credits and licences</title>
<style>body{{font:15px/1.5 system-ui,sans-serif;max-width:1000px;margin:2em auto;padding:0 1em;color:#222}}
table{{border-collapse:collapse;width:100%;font-size:13px}}td,th{{border:1px solid #ccc;padding:4px 6px;vertical-align:top;text-align:left}}
th{{background:#f3f3f3}}h2{{margin-top:2em}}small{{color:#666}}</style></head><body>
<h1>{'Hamster French' if FULL else 'Hamster French — Free 200'}: credits and licences</h1>
<p><small>Built {e(built)} · {len(picked)} words · 3 cards per word</small></p>

<h2>Licence of this deck</h2>
<p>The <b>text</b> of this deck (definitions, etymologies, word forms, related words, example sentences as arranged on the cards)
is released under the <a href="https://creativecommons.org/licenses/by-sa/4.0/">Creative Commons Attribution-ShareAlike 4.0
International licence (CC BY-SA 4.0)</a>. You may share and adapt it, also commercially, if you give credit, link the licence,
say what you changed, and release your version under the same licence.</p>
<p>The <b>audio recordings</b> keep the licence of each file (table below). The <b>hamster animations</b> were made by the deck's
author with AI image and video models and may be shared together with this deck.</p>

<h2>Text sources</h2>
<ul>
<li>English definitions, short meanings, IPA, conjugation tables, word forms, homophones, part of the related words:
<a href="https://en.wiktionary.org/">English Wiktionary</a> contributors, through the <a href="https://kaikki.org/">Kaikki.org</a>
machine-readable extract (Wiktextract) — CC BY-SA 4.0.</li>
<li>French definitions, etymologies, synonyms, antonyms, derived words: <a href="https://fr.wiktionary.org/">Wiktionnaire</a>
(French Wiktionary) contributors — CC BY-SA 4.0. The page for each word is https://fr.wiktionary.org/wiki/&lt;word&gt;;
its history lists the authors.</li>
<li>Example sentences and their English translations: <a href="https://tatoeba.org/">Tatoeba</a> contributors —
<a href="https://creativecommons.org/licenses/by/2.0/fr/">CC BY 2.0 FR</a>. Sentence numbers and authors are in the second table.
The studied word is set in bold; nothing else was changed.</li>
<li>Text marked <b>AI</b> on a card (English translations of etymologies, some short glosses of related words, and the few
examples listed as “AI-written” below) was machine-generated for this deck.</li>
<li>Word ranks: frequency order from wordfreq and Lexique 3.83.</li>
</ul>

<h2>Audio</h2>
<ul>
<li>Word recordings (first and second pronunciation): volunteers of <a href="https://commons.wikimedia.org/">Wikimedia Commons</a>
and <a href="https://lingualibre.org/">Lingua Libre</a>, and the Shtooka Project. Author, file page and licence of every file
are in the table below. The files are the MP3 versions served by Wikimedia Commons of the original OGG/WAV uploads; nothing
else was changed.</li>
<li>Example-sentence audio is <b>synthetic speech</b>: either <a href="https://github.com/rhasspy/piper">Piper TTS</a>, voice
fr_FR-siwis-medium (trained on the SIWIS French Speech Synthesis Database, CC BY 4.0), or Microsoft Azure Speech (neural
text-to-speech). A few second word pronunciations are also Piper where no second human recording exists; they are marked in the table.</li>
</ul>

<h2>Animations</h2>
<p>The hamster animations are AI-generated (models: DreamShaper XL Lightning for the stills, LTX-Video 2B for the motion) and
were selected and edited by the deck's author. They are marked “AI” on the cards.</p>

<h2>Word recordings, file by file</h2>
<table><tr><th>#</th><th>Word</th><th>Pronunciation 1 — file, author, licence</th><th>Pronunciation 2 — file, author, licence</th></tr>
{chr(10).join(rows)}
</table>

<h2>Example sentences (Tatoeba, CC BY 2.0 FR)</h2>
<table><tr><th>#</th><th>Word</th><th>French sentence · English translation (sentence number and author)</th></tr>
{chr(10).join(trow)}
</table>
</body></html>
"""


DESC = ('<b>Hamster French — Free 200</b>: 200 frequent French words, each with a hamster animation, two recordings, '
        'definitions, examples with audio, etymology. 3 cards per word (English → French, spelling, listening).<br><br>'
        'Text: Wiktionary / Wiktionnaire contributors (CC BY-SA 4.0) and Tatoeba contributors (CC BY 2.0 FR). '
        'Word recordings: Wikimedia Commons / Lingua Libre volunteers (CC0, CC BY, CC BY-SA; per-file authors in credits.html). '
        'Sentence audio: synthetic (Piper TTS fr_FR-siwis-medium, Microsoft Azure Speech). Animations: AI-generated.<br>'
        'The text of this deck is released under <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>. '
        'Full credits: credits.html, published with the deck.')


if FULL:
    DESC = DESC.replace('<b>Hamster French — Free 200</b>: 200 frequent French words, each with a hamster animation, two recordings,', '<b>Hamster French</b>: 2000 frequent French words with two recordings, hamster animations and pictures,')
    assert 'Free 200' not in DESC


def main():
    work, owner_media, out = [os.path.abspath(p) for p in sys.argv[1:4]]
    os.makedirs(out, exist_ok=True)
    sel = json.load(open(os.path.join(work, 'selection.json'), encoding='utf-8'))
    tat = json.load(open(os.path.join(work, 'tatoeba.json'), encoding='utf-8'))
    ov_p = os.path.join(HERE, 'author_overrides.json')
    ov = json.load(open(ov_p, encoding='utf-8')) if os.path.exists(ov_p) else {}
    picked = sel['picked']
    N = len(picked)
    assert FULL or N == 200, N
    for o in picked:
        for r in o['files']:
            v = ov.get(r.get('source_page') or '')
            if r.get('origin') == 'commons' and not r.get('author') and v and v.get('uploader'):
                assert v['license'] == r['license'], (r['file'], v['license'], r['license'])  # live Commons agrees with the local record
                r['author'], r['author_inferred'] = v['uploader'], True

    # --- the copy: media folder with only the files needed, then deck + export
    col_path = os.path.join(work, 'collection.anki2')
    media_dir = os.path.join(work, 'collection.media')
    os.makedirs(media_dir, exist_ok=True)
    need = sorted({r['file'] for o in picked for r in o['files']})
    for n in need:
        if not os.path.exists(os.path.join(media_dir, n)):
            shutil.copy2(os.path.join(owner_media, n), os.path.join(media_dir, n))
    from anki.collection import Collection, ExportAnkiPackageOptions, NoteIdsLimit, ImportAnkiPackageRequest, ImportAnkiPackageOptions
    apkg = os.path.join(out, NAME + '.apkg')
    if os.path.exists(apkg):
        os.remove(apkg)
    col = Collection(col_path)
    nids = [o['nid'] for o in picked]
    src = {}
    for o in picked:
        n = col.get_note(o['nid'])
        if FULL and 'anim-fail' in n['Animation']:  # unapproved animations are not sold
            n['Animation'] = ''; col.update_note(n)
        assert n.guid == o['guid'] and n.mid == MID
        src[n.guid] = hashlib.sha1('\x1f'.join(n.fields).encode()).hexdigest()
    cids = [c for nid in nids for c in col.card_ids_of_note(nid)]
    assert len(cids) == 3 * N, len(cids)
    did = col.decks.id(DECK)
    d = col.decks.get(did); d['desc'] = DESC; col.decks.save(d)
    col.set_deck(cids, did)
    # new-card order for the reader, never the owner's own study order: animated words, then stills, then the rest, each by rank
    pics = {o['nid']: [f['file'] for f in o['files'] if f['kind'] == 'Animation'] for o in picked}
    key = lambda o: (2 if not pics[o['nid']] else 1 if all('_s.' in f for f in pics[o['nid']]) else 0, o['rank'])
    order = [o['guid'] for o in sorted(picked, key=key)]
    by_guid = {o['guid']: o['nid'] for o in picked}
    col.sched.schedule_cards_as_new(cids)
    col.sched.reposition_new_cards([c for g in order for c in col.card_ids_of_note(by_guid[g])], starting_from=1, step_size=1,
                                   randomize=False, shift_existing=False)
    nt_before = col.models.get(MID)
    nt_sig = hashlib.sha1(json.dumps([[f['name'] for f in nt_before['flds']], [(t['name'], t['qfmt'], t['afmt']) for t in nt_before['tmpls']],
                                      nt_before['css']], ensure_ascii=False).encode()).hexdigest()
    n_exp = col.export_anki_package(out_path=apkg, options=ExportAnkiPackageOptions(with_scheduling=False, with_deck_configs=False,
                                                                                     with_media=True, legacy=True), limit=NoteIdsLimit(nids))
    col.close()
    size = os.path.getsize(apkg)

    # --- verify in a brand-new collection
    vdir = os.path.join(work, 'verify_%d' % int(time.time())); os.makedirs(vdir)
    v = Collection(os.path.join(vdir, 'collection.anki2'))
    assert v.note_count() == 0
    v.import_anki_package(ImportAnkiPackageRequest(package_path=apkg, options=ImportAnkiPackageOptions(with_scheduling=False)))
    vn = v.db.all('select id, guid, mid, flds from notes')
    cards = v.db.all('select type, queue, ivl, reps, lapses, did from cards')
    vmedia = os.path.join(vdir, 'collection.media')
    missing = sorted({m for _, _, _, fl in vn for m in refs(fl) if not os.path.exists(os.path.join(vmedia, m))})
    referenced = {m for _, _, _, fl in vn for m in refs(fl)}
    decks = {x.id: x.name for x in v.decks.all_names_and_ids()}
    nt = v.models.get(MID)
    nt_sig2 = hashlib.sha1(json.dumps([[f['name'] for f in nt['flds']], [(t['name'], t['qfmt'], t['afmt']) for t in nt['tmpls']], nt['css']],
                                      ensure_ascii=False).encode()).hexdigest() if nt else None
    ver = {
        'notes': len(vn), 'cards': len(cards),
        'cards_new': sum(1 for c in cards if c[0] == 0 and c[1] == 0 and c[2] == 0 and c[3] == 0 and c[4] == 0),
        'revlog_rows': v.db.scalar('select count(*) from revlog'),
        'card_decks': sorted({decks.get(c[5], str(c[5])) for c in cards}),
        'media_referenced': len(referenced), 'media_missing': missing,
        'media_files_in_collection': len(os.listdir(vmedia)),
        'guids_match': {g for _, g, _, _ in vn} == set(src),
        'fields_identical_to_source': all(hashlib.sha1(fl.encode()).hexdigest() == src.get(g) for _, g, _, fl in vn),
        'notetype_id_kept': all(mid == MID for _, _, mid, _ in vn), 'notetype_name': nt['name'] if nt else None,
        'notetype_unchanged': nt_sig == nt_sig2, 'notetypes_in_fresh_collection_after_import': len(v.models.all_names_and_ids()),
        'fields': len(nt['flds']) if nt else 0, 'templates': [t['name'] for t in nt['tmpls']] if nt else [],
        'deck_description_present': any('CC BY-SA' in (v.decks.get(i) or {}).get('desc', '') for i in decks),
    }
    ver['order_ok'] = v.db.list('select n.guid from cards c join notes n on n.id=c.nid where c.ord=0 order by c.due') == order
    v.close()
    ver['ok'] = (ver['order_ok'] and ver['notes'] == N and ver['cards'] == 3 * N and ver['cards_new'] == 3 * N and not missing and ver['card_decks'] == [DECK]
                 and ver['guids_match'] and ver['fields_identical_to_source'] and ver['notetype_id_kept'] and ver['notetype_unchanged']
                 and ver['revlog_rows'] == 0)
    with zipfile.ZipFile(apkg) as z:
        zn = z.namelist()
        zmedia = json.loads(z.read('media')) if 'media' in zn else {}

    # --- outputs
    built = time.strftime('%Y-%m-%d')
    open(os.path.join(out, 'credits.html'), 'w', encoding='utf-8').write(credits_html(picked, tat, built))
    json.dump([{'rank': o['rank'], 'word': o['word'], 'pos': re.sub(r'<[^>]+>', '', o['pos']), 'guid': o['guid']} for o in picked],
              open(os.path.join(out, 'words.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    by = collections.Counter(); seen = set(); kinds = collections.Counter()
    for o in picked:
        for r in o['files']:
            if r['file'] in seen:
                continue
            seen.add(r['file'])
            kinds['animation' if r['origin'] == 'own' else 'word audio' if r['kind'] in ('Audio', 'Audio2') else 'example audio'] += 1
            if r['origin'] != 'own':
                by[('word: ' if r['kind'] in ('Audio', 'Audio2') else 'example: ') + r['license']] += 1
    ex = [x for o in picked for x in o['examples']]
    rep = {
        'built': built, 'deck': DECK, 'notetype': {'id': MID, 'name': 'French Top (layout A)'},
        'candidates': sel['candidates'], 'notes': N, 'cards': 3 * N, 'rank_range': [picked[0]['rank'], picked[-1]['rank']],
        'exported_notes_reported_by_anki': n_exp, 'apkg_format': 'legacy (collection.anki2/.anki21 in zip)', 'apkg_entries': len(zn),
        'media_files': len(need), 'media_in_apkg': len(zmedia), 'media_by_kind': dict(kinds),
        'apkg_size_mb': round(size / 1048576, 2), 'audio_by_licence': dict(sorted(by.items())),
        'skipped_for_licence': sel['skipped'],
        'authors_inferred_from_uploader': sorted({r['source_page'] for o in picked for r in o['files'] if r.get('author_inferred')}),
        'recording_named_for_other_form': [{'rank': o['rank'], 'word': o['word'], 'field': r['kind'], 'title': r['title']}
                                           for o in picked for r in o['files'] if r.get('named_for_word') is False],
        'examples': {'total': len(ex), 'tatoeba_id_and_author_found': sum(1 for x in ex if (tat.get(x['fr']) or {}).get('fr')),
                     'english_translation_id_found': sum(1 for x in ex if (tat.get(x['fr']) or {}).get('en')),
                     'ai_written': sum(1 for x in ex if x['en_ai']),
                     'note': 'the Examples field itself carries no Tatoeba ids or authors; they were matched by exact text in the local tatoeba_sentences table and are listed in credits.html only'},
        'ai_marks_by_field': dict(sum((collections.Counter(o['ai_marks']) for o in picked), collections.Counter())),
        'verification': ver,
    }
    json.dump(rep, open(os.path.join(out, 'report.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps({k: rep[k] for k in ('apkg_size_mb', 'media_files', 'media_in_apkg', 'media_by_kind', 'audio_by_licence', 'examples', 'verification')},
                     ensure_ascii=False, indent=1))
    return 0 if ver['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
