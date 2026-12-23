"""#1693 step 4: a second word recording from a different source than Audio (owner 12/13: front and back read twice,
different sources). Order: another lexicon recording of the word with a different source page -> a Commons file named
for the word (Lingua Libre LL-Q150 (fra)-<speaker>-<word>.wav, Fr-/Qc-<word>.ogg) -> Piper (marked in the log).
Every Commons request waits in the shared wikimedia_gate. -> audio2/<file>.mp3, audio2.json {lemma: {file, source_page, license, artist}}
    RANGE=1001-1050 python find_audio2.py

FAST version (owner 12/23): no search. Guess the exact Lingua Libre titles for the ~25 speakers who recorded most of our
words (LL-Q150 (fra)-<speaker>-<word>.wav) plus Fr-<word>.ogg, and ask Commons about 50 titles per request (imageinfo:
exists? url? licence?). Every request still waits in wikimedia_gate. Words not found -> file None (Piper in the build).
    RANGE=1651-2000 python find_audio2_fast.py"""
import json, os, sys, re, hashlib, urllib.request, urllib.parse, urllib.error, time, unicodedata
sys.path.insert(0, 'D:/vibe_coding/english_card/lexicon/backend')
from app import wikimedia_gate as gate
from sqlalchemy import select
from app import db, models as m
UA = {'User-Agent': 'english-card-deck-tool/1.0'}
W = sorted(json.load(open('words.json', encoding='utf-8')).values(), key=lambda o: o['rank'])
lo, hi = map(int, os.environ.get('RANGE', '1001-1500').split('-'))
W = [o for o in W if lo <= o['rank'] <= hi]
OUT = json.load(open('audio2.json', encoding='utf-8')) if os.path.exists('audio2.json') else {}
os.makedirs('audio2', exist_ok=True)
MEDIA_ROOT = r'D:\vibe_coding\english_card\lexicon\media'
nz = lambda t: ''.join(c for c in unicodedata.normalize('NFD', urllib.parse.unquote(t).lower()) if unicodedata.category(c) != 'Mn')


def api(params):
    u = 'https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode(dict(params, format='json', formatversion=2))
    for _ in range(4):
        gate.wait_turn()
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60)); gate.succeeded(); return r
        except urllib.error.HTTPError as ex:
            if ex.code in (429, 503):
                gate.penalize(ex.headers.get('Retry-After')); continue
            raise
    raise RuntimeError('commons api kept refusing')


def fetch(url, dest):
    for _ in range(4):
        gate.wait_turn()
        try:
            data = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read(); gate.succeeded()
            open(dest, 'wb').write(data); return True
        except urllib.error.HTTPError as ex:
            if ex.code in (429, 503):
                gate.penalize(ex.headers.get('Retry-After')); continue
            return False
    return False


def first_audio(o):
    """the recording build_1500 puts in Audio (same rule as word_audio)"""
    d = o['data']
    ready = [a for a in d['audio'] if a.get('on_disk')]
    lex = {x['id']: x['pos'] for x in d['lexemes']}
    ready.sort(key=lambda a: (lex.get(a['lexeme_id']) != o['pos'], not a.get('default')))
    return ready



def named_for(title, l):
    """True when a Commons file title is a recording of exactly the word l. LL-Q150 (fra)-<speaker>-<word>: the speaker
    may contain '-', so the title ends with '-<word>' — but then the segment before must look like a speaker, not a word
    part: 'quarante-vingt', 'archi-vendre', 'belgo-allemand' are other words (12/22: those were taken for vingt / vendre /
    allemand). A lowercase-letters-only segment is taken as a word part (a missed real speaker only costs a Piper fallback)."""
    base = re.sub(r'\.(wav|ogg|oga|mp3|flac)$', '', title.split('File:')[-1].replace('_', ' '), flags=re.I)
    if base.startswith('LL-'):
        rest = re.sub(r'^LL-Q\d+ \([a-z]+\)-', '', base)
        if not nz(rest).endswith('-' + nz(l)):
            return False
        speaker = rest[:len(rest) - len(l) - 1]
        return bool(speaker) and not re.fullmatch(r'[a-zà-ÿœæ]+', speaker.split('-')[-1])
    return nz(re.sub(r'^(Fr|Qc)-', '', base)) == nz(l)

SPEAKERS = ['DSwissK', '0x010C', 'Jérémy-Günther-Heinz Jähnick', 'LoquaxFR', 'Eihel', 'DenisdeShawi', 'Bananax47', 'Lepticed7',
            'Poslovitch', 'GrandCelinien', 'Helenou66', 'Sartus85', 'Aemines1', 'Althea81', 'Fabricio Cardenas (Culex)', 'Arthur Crbz',
            'WikiLucas00', 'Aemines2', 'Ben (Mathsou)', 'Fhala.K', 'Benoît Prieur', 'Guilhelma', 'Ash Crow', 'VictorDtmtc', 'Jules78120',
            'AureaCapra', 'Mecanautes', 'Simon Villeneuve']
t0 = time.time()
todo, P1 = [], {}
with db.session_scope() as s:
    for o in W:
        l = o['lemma']
        if OUT.get(l, {}).get('file'):
            continue
        ready = first_audio(o)
        a1 = ready[0] if ready else None
        p1 = nz((a1 or {}).get('source_page') or '')
        P1[l] = p1
        alt = [a for a in ready[1:] if nz(a.get('source_page') or '') != p1 and a.get('source_page')
               and ('File:' not in a['source_page'] or named_for(a['source_page'], l))]
        if alt:
            path = s.execute(select(m.AudioAsset.path).where(m.AudioAsset.id == alt[0]['id'])).scalar()
            if path and os.path.exists(os.path.join(MEDIA_ROOT, path)):
                f = 'frtop2_lx_' + hashlib.sha1(path.encode()).hexdigest()[:16] + os.path.splitext(path)[1]
                import shutil; shutil.copy(os.path.join(MEDIA_ROOT, path), os.path.join('audio2', f))
                OUT[l] = {'file': f, 'from': 'lexicon', 'source_page': alt[0]['source_page'], 'license': alt[0].get('license'),
                          'artist': alt[0].get('attribution')}
                continue
        todo.append(l)
print('lexicon done; to look up on Commons:', len(todo), flush=True)
titles = {}  # title -> lemma
for l in todo:
    for sp in SPEAKERS:
        titles['File:LL-Q150 (fra)-%s-%s.wav' % (sp, l)] = l
    titles['File:Fr-%s.ogg' % l] = l
found = {}  # lemma -> [(title, imageinfo)]
names = list(titles)
nreq = 0
for i in range(0, len(names), 50):
    r = api({'action': 'query', 'titles': '|'.join(names[i:i + 50]), 'prop': 'imageinfo', 'iiprop': 'url|extmetadata'}); nreq += 1
    norm = {n['to']: n['from'] for n in r['query'].get('normalized', [])}
    for pg in r['query'].get('pages', []):
        if pg.get('missing') or not pg.get('imageinfo'):
            continue
        t = norm.get(pg['title'], pg['title'])
        l = titles.get(t) or titles.get(pg['title'])
        if l:
            found.setdefault(l, []).append((pg['title'], pg['imageinfo'][0]))
print('title requests', nreq, 'words with a file', len(found), flush=True)
for l in todo:
    got = None
    for t, ii in sorted(found.get(l, []), key=lambda x: not x[0].startswith('File:LL-')):
        if nz(ii.get('descriptionurl', '')) == P1[l]:
            continue
        lic = ii.get('extmetadata', {}).get('LicenseShortName', {}).get('value', '')
        if not re.search(r'CC0|CC BY|Public domain', lic, re.I):
            continue
        parts = urllib.parse.urlsplit(ii['url']).path.split('/')
        mp3 = 'https://upload.wikimedia.org/wikipedia/commons/transcoded/%s/%s/%s/%s.mp3' % (parts[-3], parts[-2], parts[-1], parts[-1])
        f = 'frtop2_wm_' + hashlib.sha1(t[5:].encode()).hexdigest()[:16] + '.mp3'
        if fetch(mp3, os.path.join('audio2', f)):
            artist = re.sub(r'<[^>]+>', ' ', ii.get('extmetadata', {}).get('Artist', {}).get('value', ''))
            got = {'file': f, 'from': 'commons', 'source_page': ii['descriptionurl'], 'license': lic, 'artist': ' '.join(artist.split())[:120]}
            break
    OUT[l] = got or {'file': None, 'from': 'none'}
    json.dump(OUT, open('audio2.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(OUT, open('audio2.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('done', sum(1 for o in W if OUT.get(o['lemma'], {}).get('file')), 'of', len(W), 'in %.0f s' % (time.time() - t0))
