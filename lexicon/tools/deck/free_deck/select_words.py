"""Free deck step 2: pick the 200 words and establish source / licence / author of every media file.
    python select_words.py <copy of collection.anki2> <media dir (read only)> <assets.json from dump_audio_assets.py> <out selection.json>
Candidates: notes of "French Top (layout A)" whose Animation has src= and no anim-fail, by Rank; the first 200 whose media all
pass. A word with any file of unknown / non-free licence, no source page, or missing on disk is skipped (never swapped).
Media name -> record:
  frtop_<h>.mp3, frtop2_<h>.mp3, frtop2_lx_<h>.mp3   h = sha1(audio_assets.path)[:16]  -> the DB row (licence, speaker, page)
  frtop2_wm_<h>.mp3                                  h = sha1(Commons file name)[:16]  -> audio2 json of the session that fetched it
  frtop_piper_*, frtop2_piper_*, frtop2_pp_*         Piper fr_FR-siwis-medium (synthetic)
  frtop_anim_*.webp                                  our own AI animation
"""
import sqlite3, re, sys, json, os, hashlib, html, urllib.parse, unicodedata

NOTES = 'C:/Users/USER/AppData/Roaming/Claude/side-session-notes/local_00e626ee-15b6-451b-8a08-619a0f5661be/'
A2_FILES = [NOTES + 'audio2_proposal/audio2.json', NOTES + 'audio2_proposal/final/audio2_by_guid.json',
            NOTES + 'audio2_proposal/five/audio2_five.json',
            'C:/Users/USER/AppData/Local/Temp/claude/s/626469260452/scratchpad/w1500/audio2.json',
            'C:/Users/USER/AppData/Local/Temp/claude/s/626469260452/scratchpad/w1500/audio2_piper.json',
            os.path.join(os.path.dirname(os.path.abspath(__file__)), 'audio2_records.json')]  # kept copy (the temp ones may vanish)
MID = 1796342400001
FULL = os.environ.get('DECK_FULL') == '1'  # the subscribers' deck: every word, unapproved animations left out
F = ['Rank', 'Word', 'Article', 'POS', 'IPA', 'Audio', 'Audio2', 'Meaning', 'English', 'French', 'Conjugation', 'Forms', 'Examples',
     'Synonyms', 'Antonyms', 'Homophones', 'Derived', 'Etymology', 'Animation']
OK_LIC = re.compile(r'^(CC0( 1\.0)?|Public domain|CC BY(-SA)? \d\.\d( fr)?)$', re.I)
PIPER = 'Piper TTS, voice fr_FR-siwis-medium (synthetic)'
AZURE = 'Microsoft Azure Speech (synthetic)'
nz = lambda t: ''.join(c for c in unicodedata.normalize('NFD', t.lower()) if unicodedata.category(c) != 'Mn')


def author_name(s):
    """Commons' machine-made author text -> a name (same rule as build_deck.speaker_name)."""
    s = ' '.join((s or '').split())
    s = re.sub(r'^No machine-readable author provided\.\s*', '', s)
    s = re.sub(r'\s*assumed \(based on copyright claims\)\.?$', '', s)
    m = re.match(r'Speaker:\s*(.+?)(?:\s+Recorder:.*)?$', s)
    s = m.group(1) if m else s
    s = re.sub(r'\s*\(Lingua Libre\)$', '', s)
    return '' if s.lower().startswith(('no machine-readable', 'own work')) else s[:80]


def page_title(url):
    return urllib.parse.unquote(url.split('File:')[-1]).replace('_', ' ') if url and 'File:' in url else ''


def title_word(title):
    """the word a Commons recording is named for ('' when the name pattern is unknown)"""
    base = re.sub(r'\.(wav|ogg|oga|mp3|flac)$', '', title, flags=re.I)
    m = re.match(r'LL-Q\d+ \([a-z]+\)-(.+)$', base)
    if m:
        return m.group(1)          # speaker-word; compared with endswith('-' + word)
    m = re.match(r'(?:Fr|Qc|FR|fr)(?:-[A-Za-z]{2,10})*-+(.+?)(?:[- ](?:fr|FR)(?:-\w+)*)?$', base)
    return m.group(1) if m else ''


def load_a2():
    out = {}
    for p in A2_FILES:
        if not os.path.exists(p):
            continue
        for k, v in json.load(open(p, encoding='utf-8')).items():
            if not v:
                continue
            f = v.get('file') or (re.search(r'sound:([^\]]+)', v.get('Audio2', '')) or [None, None])[1]
            if f:
                out.setdefault(f, dict(v, file=f))
    return out


def main():
    col, media, assets, outp = sys.argv[1:5]
    A = json.load(open(assets, encoding='utf-8'))
    A2 = load_a2()
    db = sqlite3.connect(col)
    cand = []
    for nid, guid, fl in db.execute('select id, guid, flds from notes where mid=?', (MID,)):
        f = dict(zip(F, fl.split('\x1f')))
        if FULL:
            if 'anim-fail' in f['Animation']:
                f['Animation'] = ''
            cand.append((int(f['Rank']), nid, guid, f)); continue
        if 'src=' in f['Animation'] and 'anim-fail' not in f['Animation'] and '_s.webp' not in f['Animation']:  # animated only: static pictures (12/25) stay out of the free deck
            cand.append((int(f['Rank']), nid, guid, f))
    cand.sort()

    def record(name, kind, word):
        """-> (record, reason it fails or '')"""
        r = {'file': name, 'kind': kind}
        if not os.path.exists(os.path.join(media, name)):
            return r, 'media file missing: ' + name
        if name.startswith('frtop_anim_'):
            r.update(origin='own', license='own AI animation'); return r, ''
        if re.match(r'frtop2?_(piper|pp)_', name):
            r.update(origin='piper', license=PIPER); return r, ''
        m = re.match(r'(frtop_|frtop2_lx_|frtop2_)([0-9a-f]{16})\.\w+$', name)
        if m:
            row = A.get(m.group(2))
            if not row:
                return r, 'no audio_assets row for ' + name
            lic = (row['license'] or '').strip()
            if row['source'].startswith('azure') or lic.startswith('Azure'):
                r.update(origin='azure', license=AZURE, db_source=row['source']); return r, ''
            r.update(origin='commons', db_source=row['source'], license=lic, source_page=row['source_page'] or '',
                     author=author_name(row['speaker']) or author_name(row['attribution']), mapping='sha1(audio_assets.path)')
        elif name.startswith('frtop2_wm_'):
            v = A2.get(name)
            if not v:
                return r, 'no audio2 record for ' + name
            title = v.get('source_file') or page_title(v.get('source_page'))
            page = v.get('source_page') or ('https://commons.wikimedia.org/wiki/File:' + urllib.parse.quote(title.replace(' ', '_'), safe="()-.,'"))
            r.update(origin='commons', license=(v.get('license') or '').strip(), source_page=page,
                     author=author_name(v.get('artist') or v.get('attribution')),
                     mapping='sha1(Commons title) ' + ('verified' if hashlib.sha1(title.encode()).hexdigest()[:16] == name[10:26] else 'NOT verified'))
        else:
            return r, 'unknown media name pattern: ' + name
        if not r['license']:
            return r, 'licence empty'
        if not OK_LIC.match(r['license']):
            return r, 'licence not accepted: ' + r['license']
        if not r['source_page']:
            return r, 'no source page'
        if kind in ('Audio', 'Audio2'):
            tw = title_word(page_title(r['source_page']))
            r['named_for_word'] = bool(tw) and (nz(tw) == nz(word) or nz(tw).endswith('-' + nz(word)))
            r['title'] = page_title(r['source_page'])
        return r, ''

    picked, skipped = [], []
    for rank, nid, guid, f in cand:
        if len(picked) == 200 and not FULL:
            break
        files, why = [], []
        refs = [(n, 'Audio') for n in re.findall(r'\[sound:([^\]]+)\]', f['Audio'])] + [(n, 'Audio2') for n in re.findall(r'\[sound:([^\]]+)\]', f['Audio2'])]
        for k in F:
            if k in ('Audio', 'Audio2'):
                continue
            refs += [(n, k) for n in re.findall(r'\[sound:([^\]]+)\]', f[k])] + [(n, k) for n in re.findall(r'src="([^"]+)"', f[k])]
        for n, k in refs:
            r, bad = record(n, k, html.unescape(f['Word']))
            files.append(r)
            if bad:
                why.append('%s: %s' % (k, bad))
        ex = []
        for m in re.finditer(r'<div class="ex"><div class="fr">(.*?)</div><div class="tr">(.*?)</div></div>', f['Examples'], re.S):
            strip = lambda t: html.unescape(re.sub(r'<[^>]+>', '', re.sub(r'<span class="aib">.*?</span>', '', t))).strip(' ')
            ex.append({'fr': strip(m.group(1)), 'en': strip(m.group(2)), 'en_ai': 'class="aib"' in m.group(2)})
        o = {'rank': rank, 'word': html.unescape(f['Word']), 'pos': f['POS'], 'guid': guid, 'nid': nid, 'files': files, 'examples': ex,
             'ai_marks': {k: f[k].count('class="aib"') for k in F if 'class="aib"' in f[k]}}
        if why:
            skipped.append({'rank': rank, 'word': o['word'], 'guid': guid, 'reasons': why})
        else:
            picked.append(o)
    json.dump({'candidates': len(cand), 'picked': picked, 'skipped': skipped}, open(outp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('candidates', len(cand), 'picked', len(picked), 'skipped', len(skipped), 'last rank', picked[-1]['rank'] if picked else None)
    for s in skipped:
        print('SKIP', s['rank'], s['word'], s['reasons'])
    noauth = [(o['word'], r['file'], r['source_page']) for o in picked for r in o['files'] if r.get('origin') == 'commons' and not r.get('author')]
    wrong = [(o['rank'], o['word'], r['kind'], r['title']) for o in picked for r in o['files'] if r.get('named_for_word') is False]
    unver = [r['file'] for o in picked for r in o['files'] if 'NOT' in r.get('mapping', '')]
    print('no author:', len(noauth), noauth[:20]); print('title names another word:', len(wrong), wrong); print('hash not verified:', len(unver), unver[:10])
    print('examples', sum(len(o['examples']) for o in picked), 'AI translations', sum(x['en_ai'] for o in picked for x in o['examples']))


if __name__ == '__main__':
    main()
