"""French Top notes from local files only: no network, no AI (card #1701, owner 12/23, flow_first_principles_1223.md P2).

    python lexicon/tools/deck/new_words/offline_build.py --words <words_A_B.json> --range 1951-2000 --out <dir>
                                                         [--frhtml <dir of cached Wiktionnaire pages>]

run.py's default path is untouched; this is a second way to make the same notes_<a>_<b>.json. Where each field comes from:
  Rank Word                      the word list
  Article POS IPA English Meaning Conjugation Forms Homophones   kaikki (English Wiktionary's French entries,
                                 raw-data/kaikki-index.fr.sqlite3 = an index of kaikki-fr/kaikki.org-dictionary-French.jsonl)
  French                         the French Wiktionnaire extract (kaikki.org, raw-data/kaikki-frwiktionary/, read through
                                 frwiktionary-index.sqlite3 = build_frwikt_index.py, 67 s once): the definitions of the card's
                                 part of speech, labels via fr_label_map.json (learn_fr_labels.py). No index and no --frhtml ->
                                 empty and listed in ai_todo "needs_source"; never written by AI.
  Synonyms Antonyms Derived      the French extract's lists + kaikki's; English gloss = first sense of the related word's own
                                 kaikki entry, else the English translations the French extract gives for that word.
                                 Neither -> the item is left out and goes to ai_todo.json
  Etymology                      French text from the French extract; its English translation is an ai_todo item ("ety",
                                 marked AI when answered). English Wiktionary's etymology is used only when there is no
                                 French text at all, as the text itself (owner 12/23: never in the translation slot)
  Examples                       Tatoeba export in raw-data/tatoeba/fr-en/<snapshot>/ (sentence + its English translation);
                                 recordings are Piper (local): piper_todo_<a>_<b>.json lists what to synthesise. The French
                                 extract's quotations have no English translation, so they are not used.
  --frhtml <dir>                 saved fr.wiktionary pages instead of the French extract (comparison only); --no-frdump
                                 ignores the extract.
  Audio Audio2                   not downloaded here: audio_plan_<a>_<b>.json lists the Commons mp3 URL (from either dump)
                                 of the first recording and of a second one by another speaker (file names as on the cards). No second speaker ->
                                 Piper stand-in, as run.py does.
Files written to --out: notes_<a>_<b>.json, audio_plan_<a>_<b>.json, piper_todo_<a>_<b>.json, list_<a>_<b>.json, ai_todo.json
(what only AI or a person can add; answers go to ai_done.json {id: value}, a rerun merges them marked AI),
offline_stats_<a>_<b>.json (seconds, counts). Nothing is invented: an item with no source is left out.
"""
import argparse, bz2, glob, hashlib, html, json, os, re, socket, sqlite3, sys, time, unicodedata, urllib.parse
from collections import Counter


def _no_network(*a, **k):
    raise RuntimeError('offline_build makes no network requests')


socket.socket.connect = _no_network          # a guard, not a setting: this script must never reach the network
socket.create_connection = _no_network

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
RAW = os.path.join(ROOT, 'lexicon', 'raw-data')
KAIKKI_DB = os.path.join(RAW, 'kaikki-index.fr.sqlite3')
AIB = '<span class="aib">AI</span>'
FIELDS = ['Rank', 'Word', 'Article', 'POS', 'IPA', 'Audio', 'Audio2', 'Meaning', 'English', 'French', 'Conjugation', 'Forms',
          'Examples', 'Synonyms', 'Antonyms', 'Homophones', 'Derived', 'Etymology', 'Animation']
POS_FR = {'noun': 'nom', 'verb': 'verbe', 'adj': 'adjectif', 'adv': 'adverbe', 'pron': 'pronom', 'prep': 'préposition',
          'det': 'déterminant', 'conj': 'conjonction', 'num': 'numéral', 'intj': 'interjection', 'particle': 'particule'}
KPOS = {'det': ('det', 'article'), 'num': ('num',), 'particle': ('particle',)}
LEX_POS = {'noun': 'noun', 'verb': 'verb', 'adj': 'adj', 'adv': 'adv', 'prep': 'prep', 'pron': 'pron', 'num': 'num', 'intj': 'intj',
           'conj': 'conj', 'det': 'det', 'article': 'det', 'particle': 'particle'}
LABEL_TAGS = {'informal', 'formal', 'slang', 'colloquial', 'vulgar', 'offensive', 'derogatory', 'humorous', 'literary', 'figuratively',
              'idiomatic', 'countable', 'uncountable', 'transitive', 'intransitive', 'British', 'US', 'Australia', 'Canada', 'archaic',
              'dated', 'rare', 'obsolete', 'technical', 'euphemistic', 'childish', 'poetic'}
RARE = {'archaic', 'obsolete', 'rare', 'dated', 'vulgar', 'historical'}
FORM_SKIP = {'table-tags', 'inflection-template', 'class', 'romanization', 'auxiliary'}
LOW_TAGS = {'obsolete', 'archaic', 'rare', 'dialectal', 'nonstandard', 'misspelling', 'alternative', 'dated', 'pronunciation-spelling',
            'eye-dialect'}
FR_GENDER_HEAD = {'m': 'm', 'f': 'f', 'mf': 'm/f', 'm-p': 'm', 'f-p': 'f', 'mf-p': 'm/f', 'mfbysense': 'm/f'}
FR_NOT_SPELLING = re.compile(r'[ʁɛɔɑəɲŋʃʒɥʔˈˌ.ɡ/\[\]]|[0-9]')
FORM_GLOSS = re.compile(r'^(?:feminine|masculine|plural|singular|(?:first|second|third)[- ]person|past participle|present participle|'
                        r'inflection|(?:alternative|obsolete|archaic|dated|nonstandard|superseded|rare|post-1990|pre-1990) (?:form|spelling)|'
                        r'misspelling)\b.* of ', re.I)
ETY_REF = re.compile(r'\s*\(etymology \d+(?:\.\d+)?(?:,[^()]*)?\)', re.I)
LABELS_FR = {x.lower() for x in (
    'Familier', 'Québec', 'Vieilli', 'Argot', 'Désuet', 'Vulgaire', 'Anglicisme', 'Rare', 'Populaire', 'Louisiane', 'Péjoratif', 'Courant',
    'Soutenu', 'Très rare', 'Archaïsme', 'Ironique', 'Lorraine', 'Littéraire', 'Belgique', 'Suisse', 'Acadie', 'Canada', 'Afrique', 'Neutre',
    'Plaisant', 'Technique', 'Moderne', 'Régional', 'Antiphrase', 'Euphémisme', 'Enfantin', 'Injurieux', 'Raciste', 'Vieux', 'Sens figuré',
    'Figuré', 'Par extension', 'Néologisme', 'Poétique', 'Ancien', 'Familièrement', 'Informel', 'Langage enfantin', 'France', 'Maghreb',
    'Antilles', 'Réunion')}
CLITIC = re.compile(r"(?i)(?:(?<![\w'’-])(?:je|tu|il|elle|on|ils|elles|qui|ne|se|me|te|nous|vous|y)\s+|(?<![\w'’-])[jnsmt]['’])$")
PLAYER = '<audio controls preload="none" src="%s" style="height:26px;vertical-align:middle"></audio>'
e = lambda s: html.escape(str(s), quote=False)
h16 = lambda t: hashlib.sha1(t.encode()).hexdigest()[:16]
nz = lambda t: ''.join(c for c in unicodedata.normalize('NFD', urllib.parse.unquote(t).lower()) if unicodedata.category(c) != 'Mn')


# ---------------------------------------------------------------- kaikki
class Kaikki:
    def __init__(self, path=KAIKKI_DB):
        self.c = sqlite3.connect('file:%s?mode=ro' % path.replace('\\', '/'), uri=True)
        self.memo = {}

    def entries(self, w):
        if w not in self.memo:
            rows = []
            for key in dict.fromkeys((w, w.lower())):
                rows = [json.loads(p) for (p,) in self.c.execute("select payload from entries where language='fr' and normalized=?", (key,))]
                if rows:
                    break
            # exact spelling first, then the other capitalisation (parisien the noun is under Parisien, Trésor = the Treasury)
            self.memo[w] = sorted(rows, key=lambda x: x.get('word') != w)
        return self.memo[w]


def gloss_of(s):
    g = (s.get('glosses') or s.get('raw_glosses') or [''])[-1].strip()
    return ETY_REF.sub('', g).strip()


def is_form_sense(s):
    t = set(s.get('tags') or [])
    return bool(s.get('form_of') or s.get('alt_of') or t & {'form-of', 'alt-of'}
                or any(FORM_GLOSS.match(g) for g in (s.get('glosses') or [gloss_of(s)])))


def of_pos(ents, pos):
    want = KPOS.get(pos, (pos,))
    return sorted((x for x in ents if x.get('pos') in want), key=lambda x: want.index(x['pos']))


def fr_gender(nouns):
    head, tags = [], set()
    for x in nouns:
        for h in x.get('head_templates', []):
            a = h.get('args') or {}
            g = FR_GENDER_HEAD.get(a.get('1', '')) or FR_GENDER_HEAD.get(a.get('g', ''))
            if g:
                head.append(g)
        for s in x.get('senses', []):
            tags |= set(s.get('tags', []))
        tags |= set(x.get('tags', []))
    if head:
        return head[0]
    if 'epicene' in tags or {'masculine', 'feminine'} <= tags:
        return 'm/f'
    return 'm' if 'masculine' in tags else 'f' if 'feminine' in tags else None


def english(ents, pos):
    """(English field html, Meaning) - the same shape build_1500.senses makes from the lexicon's definition items."""
    main, other, seen = [], [], set()
    real_pos = {LEX_POS.get(x.get('pos')) for x in ents if any(gloss_of(s) and not is_form_sense(s) for s in x.get('senses', []))}
    for x in ents:
        p = LEX_POS.get(x.get('pos'))
        if not p:
            continue
        ss = [s for s in x.get('senses', []) if gloss_of(s) and not is_form_sense(s)]
        mine = x.get('pos') in KPOS.get(pos, (pos,))
        if p not in real_pos:   # only forms of another word: the card's own POS keeps one line, other POS are left out
            ss = [s for s in x.get('senses', []) if gloss_of(s)][:1] if mine else []
        for s in ss:
            g = gloss_of(s)
            if (p, g) in seen:
                continue
            seen.add((p, g))
            tags = set(s.get('tags') or [])
            labels = sorted(tags & LABEL_TAGS)
            ety = str(x.get('etymology_number') or '')
            if ety.isdigit() and int(ety) > 1:
                labels.append('etymology-' + ety)   # as the lexicon labels a later etymology's senses
            (main if mine else other).append({'pos': p, 'gloss': g, 'labels': labels, 'rare': bool(RARE & tags)})
    rare = lambda d: d['rare']
    main.sort(key=rare)
    other = [d for d in other if not rare(d)]

    def li(d, tag):
        lab = ', '.join(d['labels'][:2])
        return '<li>%s%s%s</li>' % ('<span class="lab">%s</span> ' % e(d['pos']) if tag else '',
                                    '<span class="lab">(%s)</span> ' % e(lab) if lab else '', e(d['gloss']))
    out = '<ol>' + ''.join(li(d, False) for d in main[:5]) + '</ol>' if main else ''
    if other:
        out += '<ul class="also">' + ''.join(li(d, True) for d in other[:3]) + '</ul>'
    first = (main or other)[:1]
    return out, (first[0]['gloss'] if first else '')


def fr_tense(t):
    if 'imperative' in t:
        return 'imperative'
    if 'subjunctive' in t:
        return 'subjunctive' if 'present' in t and 'imperfect' not in t else None
    if 'conditional' in t:
        return None if 'perfect' in t else 'conditional'
    if 'indicative' not in t:
        return None
    if 'imperfect' in t:
        return 'imperfect'
    if 'future' in t:
        return None if 'perfect' in t else 'future'
    if {'historic', 'past'} <= t and 'anterior' not in t:
        return 'passe_simple'
    return 'present' if 'present' in t and 'perfect' not in t else None


def verb_values(verbs):
    """{field: [forms]} from the conjugation table (the lexicon adapter's form_field rule for French verbs)."""
    v = {}
    for x in verbs:
        for fo in x.get('forms', []):
            t, form = set(fo.get('tags') or []), (fo.get('form') or '').strip()
            m = re.match(r'(avoir|être)\s*\+', form)
            if m and {'infinitive', 'multiword-construction'} <= t:
                if m[1] not in v.setdefault('fr_auxiliary', []):
                    v['fr_auxiliary'].append(m[1])
                continue
            if not form or t & LOW_TAGS or t & FORM_SKIP or 'multiword-construction' in t or FR_NOT_SPELLING.search(form):
                continue
            if re.search(r"[\s'’-]", form):
                continue  # the pronominal table (me douche, douche-toi): the card shows the plain forms
            person = next((n for p, n in (('first-person', '1'), ('second-person', '2'), ('third-person', '3')) if p in t), None)
            number = 's' if 'singular' in t else 'p' if 'plural' in t else None
            pn = person + number if person and number else None
            f = None
            if {'participle', 'past'} <= t and not t & {'feminine', 'plural'}:
                f = 'fr_past_participle'
            elif {'participle', 'present'} <= t:
                f = 'fr_present_participle'
            else:
                tense = fr_tense(t)
                if tense == 'imperative':
                    f = 'fr_imperative_' + pn if pn in ('2s', '1p', '2p') else None
                elif tense and pn:
                    f = 'fr_%s_%s' % (tense, pn)
            if f and form not in v.setdefault(f, []):
                v[f].append(form)
        if v:
            break  # the first verb entry that has a table
    return v


def conj_html(v):
    f = lambda n: ' / '.join(v.get(n, [])[:2])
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
    extra.append(('Impératif', ', '.join(x for x in (f('fr_imperative_2s'), f('fr_imperative_1p'), f('fr_imperative_2p')) if x)))
    return out + '<div class="kv">' + ' · '.join('%s : <b>%s</b>' % (a, e(x)) for a, x in extra if x) + '</div>'


def word_forms(lemma, pents, pos):
    """every spelling of this word a sentence may use (one token each)"""
    out = {lemma.lower()}
    for x in pents:
        for fo in x.get('forms', []):
            t, form = set(fo.get('tags') or []), (fo.get('form') or '').strip().lower()
            if (len(form) > 1 and ' ' not in form and "'" not in form and '’' not in form and not t & LOW_TAGS and not t & FORM_SKIP
                    and 'multiword-construction' not in t and not FR_NOT_SPELLING.search(form)):
                out.add(form)
    return out


def rel_words(pents, key, limit):
    seen = {}
    for x in pents:
        for it in list(x.get(key) or []) + [i for s in x.get('senses', []) for i in (s.get(key) or [])]:
            w = (it.get('word') or '').strip()
            if w and not set(it.get('tags') or []) & LOW_TAGS:
                seen.setdefault(w)
    return list(seen)[:limit]


def merge(a, b, limit, lemma=''):
    seen = dict.fromkeys(x for x in list(a or []) + list(b or []) if x and x.lower() != lemma.lower() and x.lower() not in LABELS_FR)
    single = [x for x in seen if ' ' not in x]
    return (single + [x for x in seen if ' ' in x])[:limit]


def shorten(g, n=50):
    g = re.sub(r'\s*\([^)]*\)', '', g).strip().rstrip('.')
    if len(g) <= n:
        return g
    g = re.split(r';|\.\s', g)[0]
    out = ''
    for p in g.split(', '):
        if out and len(out) + len(p) + 2 > n:
            break
        out = (out + ', ' if out else '') + p
    return out if len(out) <= n + 10 else ''


def kaikki_gloss(K, w):
    """first sense of the related word's own entry, <= 50 chars (gloss_kaikki.py's rule)"""
    for x in K.entries(w):
        for s in x.get('senses', []):
            if s.get('form_of') or 'form-of' in (s.get('tags') or []):
                continue
            if s.get('glosses'):
                g = shorten(s['glosses'][-1])
                if g:
                    return g
                break
    return ''


def clean_ety(text):
    lines = [ln.strip() for ln in (text or '').strip().split('\n') if ln.strip()]
    if lines and lines[0] == 'PIE word':
        lines = lines[2:] if len(lines) > 1 and lines[1].startswith('*') else lines[1:]
    if lines and lines[0] == 'Etymology tree':
        i = next((j for j, ln in enumerate(lines[1:], 1) if len(ln.split()) > 6 or ln.endswith('.')), len(lines))
        lines = lines[i:]
    # wiktextract puts the etymology tree's nodes before the text ("Latin thēsaurus", "Old French tresor", "French trésor"):
    # short lines that end with the headword's own node. The text starts after it.
    for j, ln in enumerate(lines[:12]):
        if len(ln.split()) > 6:
            break
        if ln.startswith('French ') and not ln.endswith(('.', ',')):
            lines = lines[j + 1:]
            break
    t = ' '.join(lines)
    return '' if re.fullmatch(r'(?i)abbreviations?\.?|pie word|etymology tree|non-lemma form\.?', t) else t


# ---------------------------------------------------------------- recordings (planned, not downloaded)
def named_for(title, l):
    """a Commons file that is a recording of exactly this word (find_audio2_fast.named_for)"""
    base = re.sub(r'\.(wav|ogg|oga|mp3|flac)$', '', title.replace('_', ' '), flags=re.I)
    if base.startswith('LL-'):
        rest = re.sub(r'^LL-Q\d+ \([a-z]+\)-', '', base)
        if not nz(rest).endswith('-' + nz(l)):
            return False
        speaker = rest[:len(rest) - len(l) - 1]
        return bool(speaker) and not re.fullmatch(r'[a-zà-ÿœæ]+', speaker.split('-')[-1])
    return nz(re.sub(r'^(Fr|Qc)-', '', base)) == nz(l)


def speaker_of(title, l):
    base = re.sub(r'\.(wav|ogg|oga|mp3|flac)$', '', title.replace('_', ' '), flags=re.I)
    if base.startswith('LL-'):
        rest = re.sub(r'^LL-Q\d+ \([a-z]+\)-', '', base)
        return rest[:len(rest) - len(l) - 1]
    return 'Shtooka (Fr-)' if base.startswith('Fr-') else base.split('-')[0]


def recordings(ents, pents, lemma):
    out, seen = [], set()
    for x in list(pents) + [x for x in ents if x not in pents]:
        for s in x.get('sounds', []):
            f = s.get('audio')
            if not f or f in seen or not s.get('mp3_url') or not named_for(f, lemma):
                continue
            seen.add(f)
            out.append({'commons_file': f, 'url': s['mp3_url'], 'speaker': speaker_of(f, lemma), 'tags': s.get('tags') or [],
                        'source_page': 'https://commons.wikimedia.org/wiki/File:' + f.replace(' ', '_')})
    return out


# ---------------------------------------------------------------- French Wiktionnaire extract (index from build_frwikt_index.py)
FR_INDEX = os.path.join(RAW, 'kaikki-frwiktionary', 'frwiktionary-index.sqlite3')
FR_LABELS = os.path.join(HERE, 'fr_label_map.json')   # dump tag -> the label the page shows (learn_fr_labels.py)
FR_HEAD = {'noun': ('Nom commun',), 'verb': ('Verbe',), 'adj': ('Adjectif',), 'adv': ('Adverbe',), 'pron': ('Pronom',),
           'prep': ('Préposition',), 'det': ('Article', 'Déterminant', 'Adjectif possessif', 'Adjectif démonstratif', 'Adjectif indéfini'),
           'conj': ('Conjonction',), 'num': ('Adjectif numéral', 'Numéral'), 'intj': ('Interjection',), 'particle': ('Adverbe', 'Particule')}
FR_OTHER = ('Particule', 'Locution', 'Nom propre')
FR_OLD_TAGS = {'dated', 'obsolete', 'archaic', 'rare'}   # Vieilli, Désuet, Archaïsme, Rare: the senses build_1500 moves down
UNSUP = str.maketrans({'ᵉ': 'e', 'ʳ': 'r', 'ᵈ': 'd', 'ˢ': 's', 'ᵗ': 't', 'ᵐ': 'm'})   # XIᵉ -> XIe, as the cards made from pages show it


class FrWikt:
    """Read-only view of the index. Everything in it is downloaded text: it is only ever json-decoded and html-escaped."""

    def __init__(self, path=FR_INDEX):
        self.c = sqlite3.connect('file:%s?mode=ro' % path.replace('\\', '/'), uri=True)
        self.memo = {}
        self.labels = json.load(open(FR_LABELS, encoding='utf-8')).get('map', {}) if os.path.exists(FR_LABELS) else {}

    def entries(self, w):
        if w not in self.memo:
            self.memo[w] = [json.loads(p) for (p,) in self.c.execute('select payload from entries where word=? order by n', (w,))]
        return self.memo[w]

    def exists(self, w):
        return bool(self.entries(w))

    def block(self, lemma, pos):
        """the entries of the card's part of speech, in page order (Nom commun 1, Nom commun 2 ...), as build_1500.frwikt picks"""
        es = [x for x in self.entries(lemma) if x.get('senses') and not str(x.get('pos_title') or '').startswith('Forme')]
        for pre in list(FR_HEAD.get(pos, ())) + list(FR_OTHER):
            hit = [x for x in es if str(x.get('pos_title') or '').startswith(pre)]
            if hit:
                first = re.sub(r'\s*\d+$', '', hit[0]['pos_title'])
                return [x for x in hit if re.sub(r'\s*\d+$', '', x['pos_title']) == first]
        return []

    def label(self, s):
        out = [self.labels[t] for t in list(s.get('t') or []) + list(s.get('o') or []) if t in self.labels]
        out += [r for r in s.get('r') or [] if isinstance(r, str) and len(r) < 40]
        return ''.join('(%s) ' % x for x in dict.fromkeys(out))

    def card(self, lemma, pos):
        """(definitions, etymology, {Synonymes/Antonymes/Dérivés: [words]}) for the card's part of speech"""
        blk = self.block(lemma, pos)
        if not blk:
            return [], '', {}
        old = lambda s: bool(set(s.get('t') or []) & FR_OLD_TAGS or re.match(OLDRX, self.label(s)))
        tops = lambda x: [s for s in x['senses'] if len(s['g']) == 1 and not s.get('f')] or [s for s in x['senses'] if len(s['g']) == 1]
        use = blk[0]
        senses = tops(use)
        if senses and all(old(s) for s in senses):       # cravate: the first block is only dated senses
            alt = [x for x in blk[1:] if tops(x) and not all(old(s) for s in tops(x))]
            if alt:
                senses = tops(alt[0]) + senses
        senses = sorted(senses, key=old)
        defs = [(self.label(s) + s['g'][0]).translate(UNSUP).strip() for s in senses]
        def ety_of(x):
            t = ' '.join(t for t in x.get('ety') or [] if isinstance(t, str)).translate(UNSUP)
            t = re.sub(r'\s+', ' ', t).replace(' Si vous la connaissez, vous pouvez l’ajouter en cliquant ici.', '').strip()
            return '' if re.fullmatch(r'Étymologie manquante ou incomplète\.?', t) else t
        ety = ety_of(use)
        # a page with several origins (mine: Nom commun 1-4) shows them all under their headings; so did the delivered cards
        parts = []
        for x in self.entries(lemma):
            t = ety_of(x)
            if t and not str(x.get('pos_title') or '').startswith('Forme') and t not in [b for _, b in parts]:
                parts.append((x['pos_title'], t))
        if ety and len(parts) > 1 and not ety.startswith('('):
            parts.sort(key=lambda ab: ab[1] != ety)          # the card's own part of speech first
            ety = ' '.join('(%s) %s' % ab for ab in parts)
        keep = lambda ws: [w for w in ws or [] if isinstance(w, str) and self.exists(w)]   # the page parser skipped red links too
        return defs, ety, {'Synonymes': keep(use.get('syn')), 'Antonymes': keep(use.get('ant')), 'Dérivés': keep(use.get('der'))}

    def en_gloss(self, w, n=50):
        """English for a related word from Wiktionnaire's own translation table of that word (first entry that has one)"""
        for x in self.entries(w):
            if str(x.get('pos_title') or '').startswith('Forme'):
                continue
            ws = list(dict.fromkeys(t['w'].strip() for t in x.get('en') or [] if isinstance(t.get('w'), str) and t['w'].strip()))
            out = ''
            for t in ws[:3]:
                if out and len(out) + len(t) + 2 > n:
                    break
                out = (out + ', ' if out else '') + t
            if out and len(out) <= n + 10:
                return out
        return ''

    def recordings(self, lemma, pos):
        blk = self.block(lemma, pos)
        out, seen = [], set()
        for x in blk + [x for x in self.entries(lemma) if x not in blk]:
            for s in x.get('sounds') or []:
                f = s.get('audio')
                if (isinstance(f, str) and f not in seen and isinstance(s.get('mp3_url'), str)
                        and s['mp3_url'].startswith('https://upload.wikimedia.org/') and named_for(f, lemma)):
                    seen.add(f)
                    out.append({'commons_file': f, 'url': s['mp3_url'], 'speaker': speaker_of(f, lemma), 'tags': [],
                                'source_page': 'https://commons.wikimedia.org/wiki/File:' + f.replace(' ', '_'), 'from': 'frwiktionary'})
        return out


# ---------------------------------------------------------------- Wiktionnaire pages already on disk (optional)
HEAD = {'noun': ('Nom_commun',), 'verb': ('Verbe',), 'adj': ('Adjectif',), 'adv': ('Adverbe',), 'pron': ('Pronom',),
        'prep': ('Préposition',), 'det': ('Article', 'Déterminant', 'Adjectif_possessif', 'Adjectif_démonstratif', 'Adjectif_indéfini'),
        'conj': ('Conjonction',), 'num': ('Adjectif_numéral', 'Numéral'), 'intj': ('Interjection',), 'particle': ('Adverbe', 'Particule')}
OTHER = ('Particule', 'Locution', 'Nom_propre')
OLDRX = r'(?:\([^)]*\)\s*)*\((?:Vieilli|Désuet|Archaïsme|Archaïque|Obsolète|Vieux|Très rare|Rare|Histoire|Antiquité)\)'
SUPT = str.maketrans('0123456789-+n', '⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺ⁿ')


def frwikt(path, pos):
    """(French definitions of the card's part of speech, etymology, {Synonymes/Antonymes/Dérivés: [words]}) from a saved
    fr.wiktionary page - the parser of build_1500.frwikt, unchanged in what it keeps."""
    if not path or not os.path.exists(path):
        return [], '', {}
    raw = open(path, encoding='utf-8').read()
    if not raw:
        return [], '', {}
    from lxml import html as LH

    def text_of(el):
        el = LH.fromstring(LH.tostring(el, with_tail=False))
        for s in el.xpath('.//sup[not(contains(@class,"reference"))]'):
            t, tail = s.text_content(), s.tail or ''
            new = t.translate(SUPT) if t.strip().lstrip('-').isdigit() else t
            prev, par = s.getprevious(), s.getparent()
            if prev is not None:
                prev.tail = (prev.tail or '') + new + tail
            else:
                par.text = (par.text or '') + new + tail
            par.remove(s)
        for bad in el.xpath('.//ul|.//ol|.//dl|.//style|.//sup[contains(@class,"reference")]|.//figure|.//table'
                            '|.//*[contains(@style,"display:none")]|.//span[contains(@class,"ébauche")]'):
            bad.drop_tree()
        t = ' '.join(el.text_content().split())
        return re.sub(r'\s*\((?:Siècle|Date) à préciser\)\s*', ' ', t).strip()

    root = LH.document_fromstring(raw.encode('utf-8'), parser=LH.HTMLParser(encoding='utf-8'))
    lang = sec = blk = None
    ols, ety, rel = {}, [], {}
    posids = tuple(x for v in HEAD.values() for x in v) + OTHER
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
    defs = ols.get(key, [])
    if key and defs and all(re.match(OLDRX, x) for x in defs):
        head = re.sub(r'_\d+$', '', key)
        alt = [k for k in ols if k != key and re.sub(r'_\d+$', '', k) == head and not all(re.match(OLDRX, x) for x in ols[k])]
        if alt:
            defs = ols[alt[0]] + defs
    defs = sorted(defs, key=lambda x: bool(re.match(OLDRX, x)))
    ety = ' '.join(ety).replace(' Si vous la connaissez, vous pouvez l’ajouter en cliquant ici.', '')
    return defs, ety, {rk: v for (b, rk), v in rel.items() if b == key}


# ---------------------------------------------------------------- Tatoeba export
def tatoeba_dir():
    ds = sorted(d for d in glob.glob(os.path.join(RAW, 'tatoeba', 'fr-en', '*')) if os.path.exists(os.path.join(d, 'fra_sentences_detailed.tsv.bz2')))
    return ds[-1] if ds else None


def tatoeba(forms_by_lemma):
    """{lemma: [{id, text, tr}]} - French sentences that use a form of the word and have an English translation."""
    d = tatoeba_dir()
    if not d:
        return {}, None
    need = {}
    for l, fs in forms_by_lemma.items():
        for f in fs:
            need.setdefault(f, []).append(l)
    tok = re.compile(r"[\w-]+")
    hits, by = {}, {}
    with bz2.open(os.path.join(d, 'fra_sentences_detailed.tsv.bz2'), 'rt', encoding='utf-8', newline='') as fh:
        for ln in fh:
            p = ln.split('\t', 3)
            if len(p) < 3 or len(p[2]) > 150:
                continue
            ls = {l for t in tok.findall(p[2].lower()) if t in need for l in need[t]}
            if ls:
                hits[int(p[0])] = (p[2], ls)
    links = {}
    with bz2.open(os.path.join(d, 'fra-eng_links.tsv.bz2'), 'rt', encoding='utf-8') as fh:
        for ln in fh:
            a, _, b = ln.strip().partition('\t')
            if a.isdigit() and int(a) in hits:
                links.setdefault(int(a), []).append(int(b))
    want = {b for v in links.values() for b in v}
    eng = {}
    with bz2.open(os.path.join(d, 'eng_sentences_detailed.tsv.bz2'), 'rt', encoding='utf-8', newline='') as fh:
        for ln in fh:
            i = ln[:ln.find('\t')]
            if i.isdigit() and int(i) in want:
                eng[int(i)] = ln.split('\t', 3)[2]
    for i, (text, ls) in hits.items():
        trs = sorted(b for b in links.get(i, []) if b in eng)
        if trs:
            for l in ls:
                by.setdefault(l, []).append({'id': i, 'text': text, 'tr': eng[trs[0]], 'tr_id': trs[0]})
    return by, os.path.basename(d)


def length_level(text):
    n = len(text.split()) or len(text)
    return 'A1' if n <= 6 else 'A2' if n <= 10 else 'B1' if n <= 15 else 'B2' if n <= 22 else 'C1' if n <= 30 else 'C2'


def pick_examples(lemma, pos, forms, cands, extra):
    """up to 10: the lexicon's per-level choice (5 a level, nearest 45 characters), then build_1500's order."""
    rx = re.compile(r'(?<![\w-])(%s)(?![\w-])' % '|'.join(sorted(map(re.escape, forms), key=len, reverse=True)), re.I)
    ok = []
    for x in cands:
        t = x['text']
        if len(t.split()) > 20 or not rx.search(t) or not re.search(r'[.!?…»"]\s*$', t):
            continue
        if pos in ('noun', 'adj') and any(CLITIC.search(t[:m.start()]) for m in rx.finditer(t)):
            continue  # 'je me demande' on a noun card
        ok.append(dict(x, level=length_level(t)))
    odd = lambda x: bool(re.search(r'\b(?:Tom|Mary|Marie)\b', x['text']))
    chosen, rest = [], []
    for lv in ('A1', 'A2', 'B1', 'B2', 'C1', 'C2'):
        g = sorted((x for x in ok if x['level'] == lv), key=lambda x: (odd(x), abs(len(x['text']) - 45), x['id']))
        chosen += g[:5]
        rest += g[5:]
    order = lambda x: (not 12 <= len(x['text']) <= 60, x['level'], len(x['text']))
    out = sorted(chosen, key=order)[:10]
    out += sorted(rest, key=order)[:10 - len(out)]
    out = [dict(x, ai=False) for x in out] + [dict(x, ai=True) for x in extra][:max(0, 10 - len(out))]
    htmls = []
    for x in out:
        marked = rx.sub(lambda m: '\x01%s\x02' % m.group(1), x['text'])
        htmls.append('<div class="ex"><div class="fr">%s %s</div><div class="tr">%s</div></div>' % (
            e(marked).replace('\x01', '<b>').replace('\x02', '</b>'), PLAYER % ('frtop_piper_%s.mp3' % h16(x['text'])),
            e(x['tr']) + (AIB if x['ai'] else '')))
    return ''.join(htmls), out


# ---------------------------------------------------------------- build
def build(words, out_dir, frhtml=None, ai_done=None, tag=None, use_frdump=True):
    t0 = time.time()
    T = {}
    os.makedirs(out_dir, exist_ok=True)
    cwd = os.getcwd()
    os.chdir(out_dir)               # forms_1692 reads forms_ai.json from the work dir
    sys.path.insert(0, HERE)
    import forms_1692
    os.chdir(cwd)
    done = dict(ai_done or {})
    forms_1692.AI.update({k[6:]: v for k, v in done.items() if k.startswith('forms:') and isinstance(v, dict)})
    K = Kaikki()
    FR = FrWikt() if use_frdump and os.path.exists(FR_INDEX) else None
    info = {}
    for o in words:
        ents = K.entries(o['lemma'])
        pents = of_pos(ents, o['pos'])
        info[o['lemma']] = (ents, pents, word_forms(o['lemma'], pents or ents, o['pos']))
    T['kaikki'] = round(time.time() - t0, 1)
    t1 = time.time()
    tat, snap = tatoeba({l: v[2] for l, v in info.items()})
    T['tatoeba'] = round(time.time() - t1, 1)
    t1 = time.time()
    notes, plan, piper, todo, src, stats = [], {}, {}, [], {}, Counter()

    def rel_html(ws, lemma, kind, field):
        out = []
        for w in ws:
            g, ai = kaikki_gloss(K, w), False
            if not g and FR:
                g = FR.en_gloss(w)          # Wiktionnaire's own English translation of that word
                stats['rel_frwikt_translation'] += bool(g)
            elif g:
                stats['rel_kaikki_gloss'] += 1
            if not g:
                k = 'gloss:%s:%s:%s' % (kind, lemma, w)
                if k in done:
                    if not done[k]:
                        continue            # the reviewer dropped it (label, name, junk)
                    g, ai = done[k], True
                else:
                    todo.append({'id': k, 'kind': 'gloss', 'word': w, 'of': lemma, 'field': field})
                    stats['rel_left_out'] += 1
                    continue
            stats['rel_ai' if ai else 'rel_sourced'] += 1
            out.append('<div>%s <span class="gloss">— %s</span>%s</div>' % (e(w), e(g), AIB if ai else ''))
        return ''.join(out)

    for o in words:
        lemma, pos = o['lemma'], o['pos']
        ents, pents, forms = info[lemma]
        S = src.setdefault(lemma, {})
        if not ents:
            todo.append({'id': 'entry:' + lemma, 'kind': 'needs_source', 'field': '*', 'why': 'no kaikki entry'})
        gender = fr_gender(pents) if pos == 'noun' else None
        article = {'m': 'un', 'f': 'une', 'm/f': 'un / une'}.get(gender, '') if pos == 'noun' else ''
        posfr = POS_FR.get(pos, pos) + ({'m': ' · masculin', 'f': ' · féminin'}.get(gender, '') if pos == 'noun' else '')
        ipa = next((s['ipa'] for x in (pents or ents) for s in x.get('sounds', []) if s.get('ipa')), '')
        eng, meaning = english(ents, pos)
        if frhtml:
            frdefs, frety, wrel = frwikt(os.path.join(frhtml, lemma + '.html'), pos)
        elif FR:
            frdefs, frety, wrel = FR.card(lemma, pos)
        else:
            frdefs, frety, wrel = [], '', {}
        S['French'] = ('wiktionnaire page on disk' if frhtml else 'frwiktionary extract') if frdefs else ''
        if not frdefs:
            todo.append({'id': 'french:' + lemma, 'kind': 'needs_source', 'field': 'French',
                         'why': 'no entry of this part of speech in the French Wiktionnaire extract' if FR else
                                'no French Wiktionnaire index (run build_frwikt_index.py) and no --frhtml'})
        # forms
        fh = forms_1692.forms_html(lemma, POS_FR.get(pos, pos), article)
        if isinstance(fh, dict):
            todo.append({'id': 'forms:' + lemma, 'kind': 'forms', 'word': lemma, 'pos': pos, 'unsure': fh['unsure'], 'have': fh['have']})
            fh = ''
        elif not fh and pos != 'verb':
            fh = '<i>invariable</i>'
        vv = verb_values(pents) if pos == 'verb' else {}
        # examples
        k = 'examples:' + lemma
        extra = [{'text': x['text'], 'tr': x['translation']} for x in done.get(k) or [] if x.get('text') and x.get('translation')]
        ex, used = pick_examples(lemma, pos, forms, tat.get(lemma, []), extra)
        if len(used) < 10 and k not in done:
            todo.append({'id': k, 'kind': 'examples', 'word': lemma, 'pos': pos, 'have': len(used), 'need': 10 - len(used),
                         'existing': [x['text'] for x in used]})
        for x in used:
            h = h16(x['text'])
            piper['frtop_piper_%s.mp3' % h] = {'text_hash': h, 'text': x['text']}
        stats['examples'] += len(used)
        stats['examples_ai'] += sum(x['ai'] for x in used)
        # recordings
        rec = recordings(ents, pents, lemma)
        if FR:   # the French edition lists more recordings of the same word (other speakers)
            have = {nz(r['commons_file']) for r in rec}
            rec += [r for r in FR.recordings(lemma, pos) if nz(r['commons_file']) not in have]
        a1 = rec[0] if rec else None
        a2 = next((r for r in rec[1:] if r['speaker'] != a1['speaker']), None) if a1 else None
        n1 = 'frtop_' + h16(a1['commons_file']) + '.mp3' if a1 else ''
        if a1:
            plan[n1] = dict(a1, lemma=lemma, field='Audio', kind='download')
        else:
            todo.append({'id': 'audio:' + lemma, 'kind': 'needs_source', 'field': 'Audio', 'why': 'no recording of this word in kaikki'})
        if a2:
            n2 = 'frtop2_wm_' + h16(a2['commons_file']) + '.mp3'
            plan[n2] = dict(a2, lemma=lemma, field='Audio2', kind='download')
        else:
            n2 = 'frtop2_pp_' + h16(lemma) + '.mp3'
            plan[n2] = {'lemma': lemma, 'field': 'Audio2', 'kind': 'piper', 'text_hash': 'w2_' + h16(lemma), 'text': lemma,
                        'why': 'no second speaker in kaikki; Piper stands in (same as run.py)'}
        stats['audio1'] += bool(a1)
        stats['audio2_real'] += bool(a2)
        # etymology
        # owner 12/23: the delivered format stays - French text, then its English translation. The translation is AI work
        # (ai_todo 'ety', marked AI); English Wiktionary's own etymology is a different text and never goes in that slot.
        # Only a word with no French etymology at all shows English Wiktionary's text, as the etymology itself (not marked AI).
        ety_en = clean_ety(next((x.get('etymology_text') for x in (pents or ents) if x.get('etymology_text')), ''))
        cut = lambda t: e(t[:600] + ('…' if len(t) > 600 else ''))
        if frety:
            tr = done.get('ety:' + lemma)
            ety = cut(frety) + ('<div class="tr" style="margin-top:4px">%s%s</div>' % (e(tr), AIB) if tr else '')
            if not tr:
                todo.append({'id': 'ety:' + lemma, 'kind': 'ety', 'field': 'Etymology', 'word': lemma, 'french': frety[:600]})
            S['Etymology'] = 'frwiktionary' + (' + AI translation' if tr else ' (translation waits in ai_todo)')
        else:
            ety = cut(ety_en)
            S['Etymology'] = 'kaikki (English Wiktionary text)' if ety_en else ''
            stats['ety_english_wiktionary_only'] += bool(ety_en)
            if not ety_en:
                todo.append({'id': 'ety:' + lemma, 'kind': 'needs_source', 'field': 'Etymology', 'word': lemma,
                             'why': 'no etymology in either dump'})
        v = {
            'Rank': str(o['rank']), 'Word': e(lemma), 'Article': article, 'POS': posfr, 'IPA': e(ipa),
            'Audio': '[sound:%s]' % n1 if n1 else '', 'Audio2': '[sound:%s]' % n2, 'Animation': '', 'Meaning': e(meaning), 'English': eng,
            'French': '<ol>' + ''.join('<li>%s</li>' % e(x) for x in frdefs[:4]) + '</ol>' if frdefs else '',
            'Conjugation': conj_html(vv) if pos == 'verb' else '', 'Forms': fh or '', 'Examples': ex,
            'Synonyms': rel_html(merge(wrel.get('Synonymes'), rel_words(pents, 'synonyms', 20), 12), lemma, 'syn', 'Synonyms'),
            'Antonyms': rel_html(merge(wrel.get('Antonymes'), rel_words(pents, 'antonyms', 20), 8), lemma, 'ant', 'Antonyms'),
            'Homophones': '<br>'.join(e(x) for x in list(dict.fromkeys(
                s['homophone'] for x in pents for s in x.get('sounds', []) if s.get('homophone') and s['homophone'] != lemma))[:6]),
            'Derived': rel_html(merge(wrel.get('Dérivés'), rel_words(pents, 'derived', 30), 12, lemma), lemma, 'der', 'Derived'),
            'Etymology': ety,
        }
        for f in FIELDS:
            stats['filled_' + f] += bool(v[f])
        notes.append({'guid': o.get('guid') or 'frt' + hashlib.sha1(lemma.encode()).hexdigest()[:12], 'lemma': lemma,
                      'fields': {f: v[f] for f in FIELDS}})
    T['build'] = round(time.time() - t1, 1)
    T['total'] = round(time.time() - t0, 1)
    tag = tag or '%d_%d' % (min(o['rank'] for o in words), max(o['rank'] for o in words))
    dump = lambda obj, name: json.dump(obj, open(os.path.join(out_dir, name), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    dump(notes, 'notes_%s.json' % tag)
    dump(plan, 'audio_plan_%s.json' % tag)
    dump(list(piper.values()), 'piper_todo_%s.json' % tag)
    dump([{k: o.get(k) for k in ('rank', 'lemma', 'pos', 'guid', 'meaning_en', 'concrete')} for o in words], 'list_%s.json' % tag)
    ai = [x for x in todo if x['kind'] != 'needs_source']
    dump({'range': tag, 'answers_file': 'ai_done.json',
          'how': {'gloss': 'ONE English gloss (<= 50 chars) for `word`, a related word on the card of `of`; null = drop it (label, name, junk). '
                           'ai_done.json: {id: "gloss" | null}',
                  'examples': '`need` NEW everyday French sentences (6-14 words) using `word`, not in `existing`. '
                              'ai_done.json: {id: [{"text": French, "translation": English}]}',
                  'forms': 'the cells listed in `unsure` (ms mp fs fp / sg pl). ai_done.json: {id: {cell: form}}',
                  'ety': 'faithful English translation (<= 300 chars) of `french`. ai_done.json: {id: "English"}'},
          'note': 'everything from ai_done.json is marked AI on the card. needs_source items cannot be written by AI: they need a source file.',
          'items': ai, 'needs_source': [x for x in todo if x['kind'] == 'needs_source']}, 'ai_todo.json')
    res = {'range': tag, 'words': len(words), 'seconds': T, 'network_requests': 0, 'ai_calls': 0, 'tatoeba_snapshot': snap,
           'frhtml': frhtml, 'frdump': bool(FR), 'fr_labels': len(FR.labels) if FR else 0, 'counts': dict(stats), 'ai_todo': dict(Counter(x['kind'] for x in todo)),
           'downloads_planned': sum(1 for x in plan.values() if x['kind'] == 'download'), 'piper_sentences': len(piper),
           'piper_words': sum(1 for x in plan.values() if x['kind'] == 'piper')}
    dump(res, 'offline_stats_%s.json' % tag)
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--words', required=True)
    ap.add_argument('--range', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--frhtml', help='folder of fr.wiktionary pages already on disk (<lemma>.html); never fetched')
    ap.add_argument('--no-frdump', action='store_true', help='ignore the French Wiktionnaire index (to measure what it adds)')
    a = ap.parse_args(argv)
    lo, hi = map(int, a.range.split('-'))
    words = sorted((o for o in json.load(open(a.words, encoding='utf-8')) if lo <= o['rank'] <= hi), key=lambda o: o['rank'])
    if not words:
        print('no words in that range')
        return 2
    out = os.path.abspath(a.out)
    dp = os.path.join(out, 'ai_done.json')
    done = json.load(open(dp, encoding='utf-8')) if os.path.exists(dp) else {}
    res = build(words, out, frhtml=os.path.abspath(a.frhtml) if a.frhtml else None, ai_done=done, tag='%d_%d' % (lo, hi),
                use_frdump=not a.no_frdump)
    print(json.dumps(res, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
