"""#1693: words ranked 1001-1500 (RANGE=1001-1050) for the owner's 5法文 deck, adapted from v7 build_v7.py.
Build the French top-1000 .apkg (legacy schema 11) from lexicon data + fr.wiktionary HTML. No AI text."""
import sys, json, re, os, sqlite3, zipfile, hashlib, time, html
from collections import Counter
from lxml import html as LH

D, OUT = sys.argv[1], sys.argv[2]
PREP = bool(os.environ.get('PREP'))
V5 = D
def _j(n, default):
    try:
        return json.load(open(V5 + '/' + n, encoding='utf-8'))
    except OSError:
        return default
GL, ETYEN = (json.load(open(os.environ['GLOSS'], encoding='utf-8')) if os.environ.get('GLOSS') else _j('gloss.json', {})), _j('ety_en.json', {})
V7 = D
def _v7(n):
    p = os.path.join(V7, n)
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) and not os.environ.get('NOPATCH') else {}
PATCH, MANUAL, AIFILL = _v7('patch_src.json'), _v7('manual.json'), _v7('ai_fill.json')
EX_ONLY = {'soit': r'soi(?:en)?t', 'meilleur': r'meilleure?s?'}  # #1654: the lemma's form list pulled être / bon sentences
EXLOG, RELLOG, ETYLOG = {}, [], {}
AIB = '<span class="aib">AI</span>'
MEDIA_ROOT = r'D:\vibe_coding\english_card\lexicon\media'
W = sorted(json.load(open(D + '/words.json', encoding='utf-8')).values(), key=lambda o: o['rank'])
_lo, _hi = map(int, os.environ.get('RANGE', '1001-1500').split('-'))
W = [o for o in W if _lo <= o['rank'] <= _hi]
AUDIO2 = json.load(open(D + '/audio2.json', encoding='utf-8')) if os.path.exists(D + '/audio2.json') else {}  # lemma -> {file, ...}
# Piper stand-ins (run.py) live in their own file, so the Commons search can keep writing audio2.json at the same time
for _l, _v in (json.load(open(D + '/audio2_piper.json', encoding='utf-8')) if os.path.exists(D + '/audio2_piper.json') else {}).items():
    if not (AUDIO2.get(_l) or {}).get('file'):
        AUDIO2[_l] = _v
# v7.1 (#1960, owner 「A 換 7 張」): swap_v71.json {slot: {lemma, pos, cefr, rank, frhtml, data_from}} puts a word ranked
# after 1000 in the slot of a name / abbreviation card (new GUID, the old card is deleted by hand); the phrase cards
# (parce que…) keep their slot, lemma and GUID and only change what the card shows (manual.json).
SWAP = _v7('swap_v71.json')
FRALT = {}
if SWAP:
    _new = json.load(open(os.path.join(V7, SWAP.pop('_data')), encoding='utf-8'))
    for _slot, _s in SWAP.items():
        W[int(_slot)] = {'lemma': _s['lemma'], 'pos': _s['pos'], 'cefr': _s['cefr'], 'data': _new[_s['lemma']], 'rank': _s['rank']}
        FRALT[int(_slot)] = os.path.join(V7, _s['frhtml'])
e = lambda s: html.escape(str(s), quote=False)
DASH = '<span class="none">—</span>'
POS_FR = {'noun': 'nom', 'verb': 'verbe', 'adj': 'adjectif', 'adv': 'adverbe', 'pron': 'pronom', 'prep': 'préposition',
          'det': 'déterminant', 'conj': 'conjonction', 'num': 'numéral', 'intj': 'interjection'}
HEAD = {'noun': ('Nom_commun',), 'verb': ('Verbe',), 'adj': ('Adjectif',), 'adv': ('Adverbe',), 'pron': ('Pronom',),
        'prep': ('Préposition',), 'det': ('Article', 'Déterminant', 'Adjectif_possessif', 'Adjectif_démonstratif', 'Adjectif_indéfini'),
        'conj': ('Conjonction',), 'num': ('Adjectif_numéral', 'Numéral'), 'intj': ('Interjection',)}
OTHER = ('Particule', 'Locution', 'Nom_propre')



SUPT = str.maketrans('0123456789-+n', '⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺ⁿ')


def sup_fix(x):
    """<sup>6</sup> -> ⁶ (10<sup>6</sup> used to read 106); ordinals like XII<sup>e</sup> -> XIIe as before"""
    for s in x.xpath('.//sup[not(contains(@class,"reference"))]'):
        t = s.text_content()
        s.drop_tree() if False else None
        tail = s.tail or ''
        new = t.translate(SUPT) if t.strip().lstrip('-').isdigit() else t
        prev = s.getprevious()
        par = s.getparent()
        if prev is not None:
            prev.tail = (prev.tail or '') + new + tail
        else:
            par.text = (par.text or '') + new + tail
        par.remove(s)

def text_of(el):
    el = LH.fromstring(LH.tostring(el, with_tail=False))
    sup_fix(el)
    for bad in el.xpath('.//ul|.//ol|.//dl|.//style|.//sup[contains(@class,"reference")]|.//figure|.//table'
                        '|.//*[contains(@style,"display:none")]|.//span[contains(@class,"ébauche")]'):
        bad.drop_tree()
    t = ' '.join(el.text_content().split())
    return re.sub(r'\s*\((?:Siècle|Date) à préciser\)\s*', ' ', t).strip()


WIK_REL = {}


def frwikt(n, pos):
    """(French definitions of the card's part of speech, etymology) from the rendered page."""
    p = D + '/frhtml/%s.html' % W[n]['lemma']
    if not os.path.exists(p):
        return [], ''
    raw = open(p, encoding='utf-8').read()
    if not raw:
        return [], ''
    root = LH.document_fromstring(raw.encode('utf-8'), parser=LH.HTMLParser(encoding='utf-8'))
    lang = sec = blk = None
    ols, ety, rel = {}, [], {}
    posids = tuple(x for v in HEAD.values() for x in v) + OTHER
    # document order works for both page formats (action=parse and REST/Parsoid)
    for el in root.iter('h2', 'h3', 'h4', 'h5', 'ol', 'ul', 'dl', 'p'):
        if el.tag[0] == 'h':
            if el.tag == 'h2':
                lang, sec = el.get('id'), None
            else:
                sec = el.get('id') or ''
                if sec.startswith(posids):
                    blk = sec
            continue
        if lang != 'Français' or not sec or any(x.tag in ('li', 'dd', 'ol', 'ul', 'dl', 'table', 'figure') for x in el.iterancestors()):
            continue
        rk = next((k for k in ('Synonymes', 'Antonymes', 'Dérivés') if sec.startswith(k)), None)
        if rk and el.tag == 'ul' and blk:
            for a in el.xpath('.//a[not(contains(@class,"new"))]'):
                t = ' '.join(a.text_content().split())
                if t and not t.startswith(('Aide', 'Thésaurus', '↑')) and t not in rel.setdefault((blk, rk), []):
                    rel[(blk, rk)].append(t)
            continue
        if sec.startswith('Étymologie'):
            for x in (el.xpath('./dd|./li') or [el]):
                x = LH.fromstring(LH.tostring(x, with_tail=False))
                for bad in x.xpath('.//style|.//sup[contains(@class,"reference")]|.//figure|.//table'):
                    bad.drop_tree()
                t = ' '.join(x.text_content().split())
                t = re.sub(r'\[[^\]]{0,12}\]|\((?:Siècle|Date) à préciser\)', '', t).strip()
                if t:
                    ety.append(t)
        elif el.tag == 'ol' and sec not in ols and not sec.startswith(('Forme', 'Références')) and 'references' not in (el.get('class') or ''):
            defs = [re.sub(r'\s*\[(?:note )?\d+\]', '', text_of(li)).strip() for li in el.xpath('./li')]
            if any(defs):
                ols[sec] = [d for d in defs if d]
    key = next((k for pre in (HEAD.get(pos, ()), OTHER) for k in ols if k.startswith(pre)), None)
    WIK_REL.clear()
    WIK_REL.update({rk: v for (b, rk), v in rel.items() if b == key})
    defs = ols.get(key, [])
    # #1654: cravate's first noun block is only the dated horse/soldier senses; "necktie" is the second block.
    # Only when every sense of the chosen block is dated, take the next block of the same heading instead.
    OLDRX = r'(?:\([^)]*\)\s*)*\((?:Vieilli|Désuet|Archaïsme|Archaïque|Obsolète|Vieux|Très rare|Rare|Histoire|Antiquité)\)'
    if key and defs and all(re.match(OLDRX, x) for x in defs):
        head = re.sub(r'_\d+$', '', key)
        alt = [k for k in ols if k != key and re.sub(r'_\d+$', '', k) == head and not all(re.match(OLDRX, x) for x in ols[k])]
        if alt:
            defs = ols[alt[0]] + defs
            V7LOG['fr_dated_block_replaced'] += 1
    return defs, ' '.join(ety)


def items(F, name):
    return F.get(name, {}).get('items') or []


LABELS = {x.lower() for x in ('Familier', 'Québec', 'Vieilli', 'Argot', 'Désuet', 'Vulgaire', 'Anglicisme', 'Rare', 'Populaire', 'Louisiane', 'Péjoratif',
          'Courant', 'Soutenu', 'Très rare', 'Archaïsme', 'Ironique', 'Lorraine', 'Littéraire', 'Belgique', 'Suisse', 'Acadie', 'Canada', 'Afrique',
          'Neutre', 'Plaisant', 'Technique', 'Moderne', 'Régional', 'Antiphrase', 'Euphémisme', 'Enfantin', 'Injurieux', 'Raciste', 'Vieux', 'Sens figuré',
          'Figuré', 'Par extension', 'Néologisme', 'Poétique', 'Ancien', 'Familièrement', 'Informel', 'Langage enfantin', 'France', 'Maghreb', 'Antilles', 'Réunion')}


def merge(a, b, limit, lemma=''):
    seen = dict.fromkeys(x for x in list(a or []) + list(b or []) if x and x.lower() != lemma.lower() and x.lower() not in LABELS)
    single = [x for x in seen if ' ' not in x]
    return (single + [x for x in seen if ' ' in x])[:limit]


def rel_html(words, lemma, pos, kind):
    out = []
    for w in words:
        RELLOG.append({'w': w, 'src': lemma, 'pos': pos, 'kind': kind})
        g = GL.get(w)
        if g and g[0] is None:  # reviewer dropped it (junk, label, name, abbreviation)
            continue
        if g:
            out.append('<div>%s <span class="gloss">— %s</span>%s</div>' % (e(w), e(g[0]), AIB if g[1] else ''))
        else:
            out.append('<div>%s</div>' % e(w))
    return ''.join(out)


def words_of(F, name, limit):
    seen = dict.fromkeys(i.get('word') or i.get('form') for i in items(F, name) if not i.get('hide_by_default'))
    return [w for w in seen if w][:limit]


media = {}
sys.path.insert(0, 'D:/vibe_coding/english_card/lexicon/backend')
from sqlalchemy import select
from app import db, models as m
_ids = [a['id'] for o in W for a in o['data']['audio']]
with db.session_scope() as _s:
    APATH = dict(_s.execute(select(m.AudioAsset.id, m.AudioAsset.path).where(m.AudioAsset.id.in_(_ids))).all())


def sound(rel):
    if not rel:
        return ''
    path = os.path.join(MEDIA_ROOT, rel)
    if not os.path.exists(path):
        return ''
    name = 'frtop_' + hashlib.sha1(rel.encode()).hexdigest()[:16] + os.path.splitext(rel)[1]
    media[name] = path
    return '[sound:%s]' % name


def player(rel):
    t = sound(rel)
    return '<audio controls preload="none" src="%s" style="height:26px;vertical-align:middle"></audio>' % t[7:-1] if t else ''


def word_audio(d, pos):
    ready = [dict(a, path=APATH[a['id']]) for a in d['audio'] if a.get('on_disk') and APATH.get(a['id'])]
    if not ready:
        return None
    lex = {x['id']: x['pos'] for x in d['lexemes']}
    ready.sort(key=lambda a: (lex.get(a['lexeme_id']) != pos, not a.get('default')))
    return ready[0]


def audio2(lemma):
    a = AUDIO2.get(lemma)
    if not a or not a.get('file'):
        return ''
    media[a['file']] = os.path.join(D, 'audio2', a['file'])
    return '[sound:%s]' % a['file']


def senses(F, pos):
    gl = [x for x in items(F, 'definition') if x.get('gloss')]
    rare = lambda x: bool({'archaic', 'obsolete', 'rare', 'dated', 'vulgar', 'historical'} & set(x.get('labels') or []))
    main = sorted((x for x in gl if x.get('pos') == pos), key=rare)
    other = [x for x in gl if x.get('pos') != pos and not rare(x)]

    def li(x, tag):
        lab = ', '.join((x.get('labels') or [])[:2])
        return '<li>%s%s%s</li>' % ('<span class="lab">%s</span> ' % e(x.get('pos')) if tag else '',
                                    '<span class="lab">(%s)</span> ' % e(lab) if lab else '', e(x['gloss']))
    out = '<ol>' + ''.join(li(x, False) for x in main[:5]) + '</ol>' if main else ''
    if other:
        out += '<ul class="also">' + ''.join(li(x, True) for x in other[:3]) + '</ul>'
    return out, (main or other)[:1]


def conj(F):
    f = lambda n: ' / '.join(x['form'] for x in items(F, n)[:2])
    people = ['1s', '2s', '3s', '1p', '2p', '3p']
    tenses = [('Présent', 'present'), ('Imparfait', 'imperfect'), ('Futur', 'future'), ('Conditionnel', 'conditional'), ('Subjonctif', 'subjunctive')]
    cols = [(t, k) for t, k in tenses if any(f('fr_%s_%s' % (k, p)) for p in people)]
    if not cols:
        return ''
    out = '<div class="scroll"><table><tr><th></th>' + ''.join('<th>%s</th>' % t for t, _ in cols) + '</tr>'
    for p, who in zip(people, ['je', 'tu', 'il / elle', 'nous', 'vous', 'ils / elles']):
        out += '<tr><th>%s</th>' % who + ''.join('<td>%s</td>' % (e(f('fr_%s_%s' % (k, p))) or '—') for _, k in cols) + '</tr>'
    out += '</table></div>'
    extra = [(a, f(b)) for a, b in [('Participe passé', 'fr_past_participle'), ('Participe présent', 'fr_present_participle'), ('Auxiliaire', 'fr_auxiliary')]]
    imp = ', '.join(x for x in (f('fr_imperative_2s'), f('fr_imperative_1p'), f('fr_imperative_2p')) if x)
    extra.append(('Impératif', imp))
    return out + '<div class="kv">' + ' · '.join('%s : <b>%s</b>' % (a, e(v)) for a, v in extra if v) + '</div>'


def exaudio(lemma, x):
    path = (x.get('audio') or {}).get('path')
    EXLOG.setdefault(lemma, []).append({'text': x['text'], 'audio': path})
    if path:
        return player(path)
    h = hashlib.sha1(x['text'].encode()).hexdigest()[:16]
    f = V5 + '/piper/%s.mp3' % h
    if os.path.exists(f):
        name = 'frtop_piper_%s.mp3' % h
        media[name] = f
        return '<audio controls preload="none" src="%s" style="height:26px;vertical-align:middle"></audio>' % name
    return ''


VERBS = {o['lemma'] for o in W if o['pos'] not in ('noun', 'adj')}  # the verb-use filter below is for noun/adjective cards only
CLITIC = re.compile(r"(?i)(?:(?<![\w'’-])(?:je|tu|il|elle|on|ils|elles|qui|ne|se|me|te|nous|vous|y)\s+|(?<![\w'’-])[jnsmt]['’])$")  # #1654
EXH = _v7('ex_homograph.json')  # #1654: homograph cards (été, fait, cour, fil…) take only hand-checked Tatoeba sentences of this word


def examples(d, lemma, F):
    if lemma in EXH:
        rx = re.compile(EXH[lemma].get('rx') or r'(?<![\w-])(%s)(?![\w-])' % EXH[lemma]['mark'], re.I)  # rx: v7.1 phrase cards
        out = []
        for x in EXH[lemma]['ex']:
            marked = rx.sub(lambda m: '%s' % m.group(1), x['text'])
            out.append('<div class="ex"><div class="fr">%s %s</div><div class="tr">%s</div></div>' % (
                e(marked).replace('', '<b>').replace('', '</b>'), exaudio(lemma, x), e(x['translation']['text']) + (AIB if x.get('ai') else '')))
        return ''.join(out), len(out)
    if lemma in EX_ONLY:
        rx = re.compile(r'(?<![\w-])(%s)(?![\w-])' % EX_ONLY[lemma], re.I)
        pool = d['examples'] + EXTRA_EX.get(lemma, [])
        cand = [((0, not 12 <= len(x['text']) <= 60, x.get('level') or 'Z', len(x['text'])), x) for x in pool
                if rx.search(x['text']) and (x.get('translation') or {}).get('text')]
        cand.sort(key=lambda c: c[0])
        out = []
        for _, x in cand[:10]:
            marked = rx.sub(lambda m: '%s' % m.group(1), x['text'])
            out.append('<div class="ex"><div class="fr">%s %s</div><div class="tr">%s</div></div>' % (
                e(marked).replace('', '<b>').replace('', '</b>'), exaudio(lemma, x), e(x['translation']['text']) + (AIB if x.get('ai') else '')))
        return ''.join(out), len(out)
    forms = {lemma.lower()}
    for k, v in F.items():
        if k.startswith('fr_') or k == 'inflections':
            forms |= {x['form'].lower() for x in v.get('items') or [] if len(x.get('form') or '') > 1}
    rx = re.compile(r'(?<![\w-])(%s)(?![\w-])' % '|'.join(sorted(map(re.escape, forms), key=len, reverse=True)), re.I)
    cand = []
    for x in d['examples'] + EXTRA_EX.get(lemma, []):  # #1677: more Tatoeba sentences, then AI ones (marked)
        tr = (x.get('translation') or {})
        if x.get('status') != 'ok' or not tr.get('text') or (tr.get('source') != 'tatoeba' and not x.get('ai')):
            continue
        t = x['text']
        if lemma not in VERBS and any(CLITIC.search(t[:m.start()]) for m in rx.finditer(t)):
            V7LOG['ex_verb_use_dropped'] += 1  # #1654: 'je me demande', 'nous sommes', 'il lit' on a noun card
            continue
        cand.append(((not rx.search(t), bool(x.get('ai')), not 12 <= len(t) <= 60, x.get('level') or 'Z', len(t)), x))
    cand.sort(key=lambda c: c[0])
    out = []
    for i, (_, x) in enumerate(cand[:10]):
        marked = rx.sub(lambda m: '\x01%s\x02' % m.group(1), x['text'])
        out.append('<div class="ex"><div class="fr">%s %s</div><div class="tr">%s</div></div>' % (
            e(marked).replace('\x01', '<b>').replace('\x02', '</b>'), exaudio(lemma, x), e(x['translation']['text']) + (AIB if x.get('ai') else '')))
    return ''.join(out), len(out)


EXTRA_EX = _v7('extra_examples.json')
REL_FIELD = {'Synonyms': 'syn', 'Antonyms': 'ant', 'Derived': 'der', 'Homophones': 'hom'}
V7LOG = Counter()


def apply_v7(v, lemma, pos):
    """#1654: fill empty fields — sources first (patch_src.json), hand fixes (manual.json), then Qwen 35B (ai_fill.json, marked AI)."""
    empty = lambda x: not re.sub(r'<[^>]+>|&nbsp;|\s', '', x or '')
    p = PATCH.get(v['Rank'], {})
    for k, val in p.items():
        if k.startswith('_') or not empty(v.get(k)):
            continue
        if k == 'Homophones':
            v[k] = '<br>'.join(e(x) for x in val)
        elif k in REL_FIELD:
            v[k] = rel_html(val, lemma, pos, REL_FIELD[k])
            if k == 'Derived' and p.get('_derived_label'):
                v[k] = '<div class="lab">apparentés</div>' + v[k]
        else:
            v[k] = val
        V7LOG['src_' + k] += 1
    for k, val in MANUAL.get(lemma, {}).items():
        v[k] = val
        for name in re.findall(r'(frtop_piper_word_\w+\.mp3)', val):
            media[name] = os.path.join(V7, 'media', name)
        V7LOG['manual_' + k] += 1
    for k, val in AIFILL.get(lemma, {}).items():
        if not empty(v.get(k)):
            continue
        if k in REL_FIELD and k != 'Homophones':
            v[k] = ''.join('<div>%s%s</div>' % (e(w), (' <span class="gloss">— %s</span>' % e(g)) if g else '') for w, g in val) + AIB
        else:
            v[k] = val + AIB
        V7LOG['ai_' + k] += 1


FIELDS = ['Rank', 'Word', 'Article', 'POS', 'IPA', 'Audio', 'Audio2', 'Meaning', 'English', 'French', 'Conjugation', 'Forms',
          'Examples', 'Synonyms', 'Antonyms', 'Homophones', 'Derived', 'Etymology', 'Animation']
# the word list picked a minor part of speech for these very common words
POS_FIX = {}
POS_FR['particle'] = 'particule'
HEAD['particle'] = ('Adverbe', 'Particule')
notes, stats = [], Counter()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # forms_1692.py lives next to this script
from forms_1692 import forms_html  # noqa: E402
FORMS_UNSURE = {}
for n, o in enumerate(W):
    d, lemma, pos = o['data'], o['lemma'], POS_FIX.get(o['lemma'], o['pos'])
    F = {f['field']: f for f in d['fields']}
    gender = [x['form'] for x in items(F, 'fr_gender')]
    article = {'m': 'un', 'f': 'une'}.get(gender[0], '') if pos == 'noun' and len(set(gender)) == 1 else ('un / une' if pos == 'noun' and set(gender) >= {'m', 'f'} else '')
    ipas = items(F, 'ipa')
    ipa = next((x['ipa'] for x in ipas if x.get('pos') == pos), ipas[0]['ipa'] if ipas else '')
    a = word_audio(d, pos)
    eng, first = senses(F, pos)
    frdefs, ety = frwikt(n, pos)
    # #1654 (35B review): Wiktionary lists old senses first, so the 4-item cap dropped the main one (cravate had no "necktie",
    # montre's "watch" was 4th). Dated/rare senses go last; the order among the rest is kept.
    _old = lambda x: bool(re.match(r'(?:\([^)]*\)\s*)*\((?:Vieilli|Désuet|Archaïsme|Archaïque|Obsolète|Vieux|Très rare|Rare|Histoire|Antiquité)\)', x))
    _fr0 = frdefs[:4]
    frdefs = sorted(frdefs, key=_old)  # (a domain-label tier was tried and made acheter / éléphant worse: dropped)
    if frdefs[:4] != _fr0:
        V7LOG['fr_old_senses_moved_down'] += 1
    ety = ety.replace(' Si vous la connaissez, vous pouvez l’ajouter en cliquant ici.', '')  # 12/8 Wiktionary boilerplate
    forms = []
    if items(F, 'fr_plural') and pos in ('noun', 'adj'):
        forms.append('pluriel : <b>%s</b>' % e(items(F, 'fr_plural')[0]['form']))
    for k, lab in (('fr_feminine', 'féminin'), ('fr_feminine_singular', 'féminin'), ('fr_masculine_plural', 'masculin pluriel'), ('fr_feminine_plural', 'féminin pluriel')):
        if pos in ('adj', 'det', 'noun') and items(F, k):
            forms.append('%s : <b>%s</b>' % (lab, e(items(F, k)[0]['form'])))
    _fh = forms_html(lemma, POS_FR.get(pos, pos), article)  # #1692 fixed Forms format (4 cells / singulier-pluriel)
    if isinstance(_fh, dict):
        FORMS_UNSURE[lemma] = _fh
    elif _fh:
        forms = [_fh]
    elif not forms and pos != 'verb':
        forms = ['<i>invariable</i>']  # adverbs, prepositions… (Manager 12/22 forms check: never blank)
    ex, nex = examples(d, lemma, F)
    v = {
        'Rank': str(o.get('rank') or n + 1), 'Word': e(lemma), 'Article': article, 'POS': POS_FR.get(pos, pos) + ({'m': ' · masculin', 'f': ' · féminin'}.get(gender[0], '') if pos == 'noun' and gender else ''),
        'IPA': e(ipa), 'Audio': sound(a['path']) if a else '', 'Audio2': audio2(lemma), 'Animation': '', 'Meaning': e(first[0]['gloss']) if first else '', 'English': eng,
        'French': '<ol>' + ''.join('<li>%s</li>' % e(x) for x in frdefs[:4]) + '</ol>' if frdefs else '',
        'Conjugation': conj(F) if pos == 'verb' else '', 'Forms': ' · '.join(dict.fromkeys(forms)), 'Examples': ex,
        'Synonyms': rel_html(merge(WIK_REL.get('Synonymes'), words_of(F, 'synonyms', 20), 12), lemma, pos, 'syn'), 'Antonyms': rel_html(merge(WIK_REL.get('Antonymes'), words_of(F, 'antonyms', 20), 8), lemma, pos, 'ant'),
        'Homophones': '<br>'.join(e(x) for x in words_of(F, 'homophones', 6)), 'Derived': rel_html(merge(WIK_REL.get('Dérivés'), words_of(F, 'derived_terms', 30), 12, lemma), lemma, pos, 'der'),
        'Etymology': e(ety[:600] + ('…' if len(ety) > 600 else '')) + ('<div class="tr" style="margin-top:4px">%s%s</div>' % (e(ETYEN[lemma]), AIB) if ETYEN.get(lemma) else ''),
    }
    apply_v7(v, lemma, pos)
    ETYLOG[lemma] = ety[:600] + ('…' if len(ety) > 600 else '')
    for k in ('Audio', 'English', 'French', 'Examples', 'Etymology', 'IPA'):
        stats[k] += bool(v[k])
    stats['ex_total'] += nex
    if pos == 'verb':
        stats['verbs'] += 1
        stats['conj'] += bool(v['Conjugation'])
    notes.append((o, v))

if PREP:
    json.dump({'ex': EXLOG, 'rel': RELLOG, 'ety': ETYLOG}, open(D + '/prep.json', 'w', encoding='utf-8'), ensure_ascii=False)
    print('PREP done', len(EXLOG), len(RELLOG), len(ETYLOG))
    sys.exit(0)

CSS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "styleB.css"), encoding="utf-8").read()
QFMT = '<div class="w"><span class="art">{{Article}}</span> {{Word}}</div><div class="ipa">{{IPA}}</div><div class="mid">{{Audio}}{{Audio}}</div>'


def S(title, field, always=True, cls=''):
    body = '<div class="sec%s"><h4>%s</h4>{{#%s}}{{%s}}{{/%s}}{{^%s}}<span class="none">—</span>{{/%s}}</div>' % (cls, title, field, field, field, field, field)
    always = False  # #1654 owner 「不要看到空的欄位」: every section is hidden when its field is empty
    return body if always else '{{#%s}}<div class="sec%s"><h4>%s</h4>{{%s}}</div>{{/%s}}' % (field, cls, title, field, field)


AFMT = ('{{FrontSide}}<hr id=answer><div class="pos">{{POS}}</div>'
        + S('Définitions (français)', 'French', True, ' frs')
        + '{{#English}}<div class="sec en"><h4>English</h4>{{#Meaning}}<div class="meaning">{{Meaning}}</div>{{/Meaning}}{{English}}</div>{{/English}}' + S('Exemples', 'Examples')
        + S('Conjugaison', 'Conjugation', False) + S('Formes', 'Forms') + S('Synonymes', 'Synonyms', True, ' rel') + S('Antonymes', 'Antonyms', True, ' rel')
        + S('Homophones', 'Homophones', True, ' rel') + S('Mots dérivés', 'Derived', True, ' rel') + S('Étymologie', 'Etymology')
        + '<div class="src">#{{Rank}} · Wiktionary (CC BY-SA) · Tatoeba (CC BY) · Wikimedia Commons / Azure TTS</div>')

# #1654 manager 12/8: ship the owner's current style B template (+ hide-when-empty), so subscribers' imports keep it
_SB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'owner_template.json')  # #1693: the owner's current French Top (layout A) template, read from the Anki backup  # durable copy (not a scratchpad)
if os.path.exists(_SB) and not os.environ.get('SIMPLE_TMPL'):
    _sb = json.load(open(_SB, encoding='utf-8'))
    QFMT, AFMT, CSS = _sb['qfmt'], _sb['afmt'], _sb['css']
    print('template: owner style B')

if os.environ.get('TYPEONLY'):
    json.dump({'qfmt': QFMT, 'afmt': AFMT, 'css': CSS}, open(D + '/notetype_B.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('type only'); sys.exit(0)
MID, DID = 1796342400001, 1796342400002
DECK = '5法文'
now = int(time.time())
col = D + '/collection.anki2'
if os.path.exists(col):
    os.remove(col)
c = sqlite3.connect(col)
c.executescript("""
CREATE TABLE col(id integer primary key,crt integer,mod integer,scm integer,ver integer,dty integer,usn integer,ls integer,conf text,models text,decks text,dconf text,tags text);
CREATE TABLE notes(id integer primary key,guid text,mid integer,mod integer,usn integer,tags text,flds text,sfld integer,csum integer,flags integer,data text);
CREATE TABLE cards(id integer primary key,nid integer,did integer,ord integer,mod integer,usn integer,type integer,queue integer,due integer,ivl integer,factor integer,reps integer,lapses integer,left integer,odue integer,odid integer,flags integer,data text);
CREATE TABLE revlog(id integer primary key,cid integer,usn integer,ease integer,ivl integer,lastIvl integer,factor integer,time integer,type integer);
CREATE TABLE graves(usn integer,oid integer,type integer);
""")
model = {str(MID): {'id': MID, 'name': 'French Top (layout A)', 'type': 0, 'mod': now, 'usn': -1, 'sortf': 1, 'did': DID,
                    'flds': [{'name': f, 'ord': i, 'sticky': False, 'rtl': False, 'font': 'Arial', 'size': 20, 'media': []} for i, f in enumerate(FIELDS)],
                    'tmpls': [{'name': 'French → English', 'ord': 0, 'qfmt': QFMT, 'afmt': AFMT, 'bqfmt': '', 'bafmt': '', 'did': None}],
                    'css': CSS, 'latexPre': '', 'latexPost': '', 'latexsvg': False, 'req': [[0, 'any', [1]]], 'tags': [], 'vers': []}}


def deck(i, name):
    return {'id': i, 'name': name, 'mod': now, 'usn': -1, 'lrnToday': [0, 0], 'revToday': [0, 0], 'newToday': [0, 0], 'timeToday': [0, 0],
            'collapsed': False, 'browserCollapsed': False, 'desc': '', 'dyn': 0, 'conf': 1, 'extendNew': 0, 'extendRev': 0}


dconf = {'1': {'id': 1, 'name': 'Default', 'mod': 0, 'usn': 0, 'maxTaken': 60, 'autoplay': True, 'timer': 0, 'replayq': True,
               'new': {'delays': [1, 10], 'ints': [1, 4, 7], 'initialFactor': 2500, 'order': 1, 'perDay': 20, 'bury': False},
               'rev': {'perDay': 200, 'ease4': 1.3, 'ivlFct': 1, 'maxIvl': 36500, 'bury': False, 'hardFactor': 1.2},
               'lapse': {'delays': [10], 'mult': 0, 'minInt': 1, 'leechFails': 8, 'leechAction': 1}, 'dyn': False}}
c.execute('insert into col values(1,?,?,?,11,0,0,0,?,?,?,?,?)', (now, now * 1000, now * 1000, '{}', json.dumps(model),
          json.dumps({'1': deck(1, 'Default'), str(DID): deck(DID, DECK)}), json.dumps(dconf), '{}'))
for i, (o, v) in enumerate(notes):
    nid = MID + 1000 + i
    guid = 'frt' + hashlib.sha1(o['lemma'].encode()).hexdigest()[:12]
    sfld = html.unescape(re.sub(r'<[^>]+>', '', v['Word'])) or o['lemma']  # v7.1: phrase cards show 'parce que'
    csum = int(hashlib.sha1(v['Rank'].encode()).hexdigest()[:8], 16)
    tags = ' french-top1500 %s ' % (o['cefr'] or '')
    c.execute('insert into notes values(?,?,?,?,-1,?,?,?,?,0,"")', (nid, guid, MID, now, tags, '\x1f'.join(v[f] for f in FIELDS), sfld, csum))
    c.execute('insert into cards values(?,?,?,0,?,-1,0,0,?,0,0,0,0,0,0,0,0,"")', (nid + 100000, nid, DID, now, i + 1))
c.commit()
c.close()
with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as z:
    z.write(col, 'collection.anki2')
    mm = {}
    for i, (name, path) in enumerate(media.items()):
        z.write(path, str(i), compress_type=zipfile.ZIP_STORED)
        mm[str(i)] = name
    z.writestr('media', json.dumps(mm))
json.dump([dict(guid='frt' + hashlib.sha1(o['lemma'].encode()).hexdigest()[:12], lemma=o['lemma'], fields=v) for o, v in notes],
          open(D + '/notes_%d_%d.json' % (_lo, _hi), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(media, open(D + '/media_%d_%d.json' % (_lo, _hi), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print('v7', dict(V7LOG))
print('forms unsure (fill forms/forms_ai.json):', FORMS_UNSURE)
print('notes', len(notes), 'media', len(media), 'MB', round(os.path.getsize(OUT) / 1e6, 1), dict(stats))
# 12/9 #1663 owner 「重劃並且併入到流程」: every build puts the passed word animations (35B or Claude passed, not abstract) on
# the cards as a last step; GUIDs and the other fields stay the same. NO_ANIM=1 skips it.
if False:  # animations come from the animation session (#1693)
    import subprocess
    subprocess.run([sys.executable, r'D:\vibe_coding\english_card\lexicon\tools\deck\add_anim.py', OUT, OUT], check=True)
