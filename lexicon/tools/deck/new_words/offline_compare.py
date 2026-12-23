"""Verification A (card #1701): notes from offline_build.py against the delivered notes, field by field.

    python offline_compare.py --delivered notes_D.json --offline notes_O.json [--label "..."] [--guid-fields guid_fields.json]
                              [--todo ai_todo.json] [--lexicon-cache words.json --audio2 audio2.json --plan audio_plan.json]
                              [--json out.json]

Verdict per field and word (rules fixed before looking at the numbers; the two marked 12/23b came with the French extract):
  identical   same text after removing markup differences that do not show (audio file names, spaces)
  richer      every delivered item is there and there is more (lists), or delivered was empty and offline has something
  equivalent  recordings / example sentences: another recording of the same word by a person, or the same number of
              Tatoeba sentences (none written by AI) but not the same ones.
              French (12/23b): the same definitions in the same order, only the label in brackets before a definition is
              missing or worded / grouped differently ("(Bible, Religion)" against "(Bible) (Religion)").
  pending_ai  (12/23b) what comes from sources is the same, the rest is an open item in ai_todo.json:
              Etymology = the French text is there, its English translation is not written yet;
              lists = every delivered word that is missing waits for its English gloss; Examples = sentences AI has to add.
  poorer      fewer items than delivered, or a person's recording replaced by Piper
  different   both have content, neither contains the other (shown, counted as not passing)
  missing     delivered has it, offline has nothing
Pass = identical + richer + equivalent. pending_ai is NOT a pass; it is reported separately as "after the AI items".
Etymology also records how the French text compares: fr_same / fr_part (the page text had more: a date or heading in
brackets, other parts of speech) / fr_other.
"""
import argparse, html, json, re, sys, unicodedata, urllib.parse
from collections import Counter, OrderedDict

TAG = re.compile(r'<[^>]+>')
FIELDS = ['Rank', 'Word', 'Article', 'POS', 'IPA', 'Audio', 'Audio2', 'Meaning', 'English', 'French', 'Conjugation', 'Forms',
          'Examples', 'Synonyms', 'Antonyms', 'Homophones', 'Derived', 'Etymology', 'Animation']
CATS = ['identical', 'richer', 'equivalent', 'pending_ai', 'different', 'poorer', 'missing']
PASS = ('identical', 'richer', 'equivalent')
LABELS = re.compile(r'^(?:\([^)]*\)\s*)+')
nz = lambda t: ''.join(c for c in unicodedata.normalize('NFD', urllib.parse.unquote(t or '').lower().replace('_', ' '))
                       if unicodedata.category(c) != 'Mn')


def txt(s):
    return ' '.join(html.unescape(TAG.sub(' ', s or '')).split())


def items(field, s):
    if field in ('English', 'French'):
        return [txt(x) for x in re.findall(r'<li>(.*?)</li>', s or '', re.S)]
    if field in ('Synonyms', 'Antonyms', 'Derived'):
        return [txt(re.sub(r'<span class="(?:gloss|aib)".*', '', x, flags=re.S)) for x in re.findall(r'<div(?![^>]*class="lab")[^>]*>(.*?)</div>', s or '', re.S)]
    if field == 'Homophones':
        return [txt(x) for x in re.split(r'<br\s*/?>', s or '') if txt(x)]
    if field == 'Examples':
        return [txt(re.sub(r'<audio.*?</audio>', '', x, flags=re.S)) for x in re.findall(r'<div class="fr">(.*?)</div>', s or '', re.S)]
    return None


def ety_parts(s):
    """(French text, English translation) of an Etymology field"""
    m = re.search(r'<div class="tr"[^>]*>(.*?)</div>', s or '', re.S)
    return txt((s or '')[:m.start()] if m else s), txt(re.sub(r'<span class="aib">AI</span>', '', m.group(1))) if m else ''


def ety_french(d, o):
    a, b = ety_parts(d)[0], ety_parts(o)[0]
    sq = lambda t: re.sub(r'[\s…]+', ' ', t).strip()
    if sq(a) == sq(b):
        return 'fr_same'
    core = lambda t: sq(LABELS.sub('', t))
    if b and (core(b) == core(a) or core(b).rstrip('. ') in a or (a.endswith('…') and core(b).startswith(core(a)[:200]))):
        return 'fr_part'
    return 'fr_other'


def sets(field, d, o, pending=()):
    D, O = items(field, d), items(field, o)
    if D == O:
        return 'identical'
    lost = [x for x in D if x not in O]
    if lost and set(O) <= set(D) and all(x in pending for x in lost):
        return 'pending_ai'
    if not O:
        return 'missing' if D else 'identical'
    if not D:
        return 'richer'
    if set(D) <= set(O):
        return 'richer' if set(D) < set(O) else 'identical'
    if set(O) < set(D):
        return 'poorer'
    return 'different'


def verdict(field, d, o, ctx):
    if field in ('Audio', 'Audio2'):
        dd, oo = ctx['d_' + field.lower()], ctx['o_' + field.lower()]   # ('person', commons file) | ('piper', None) | (None, None)
        if not oo[0]:
            return 'missing' if dd[0] else 'identical'
        if not dd[0]:
            return 'richer'
        if dd[0] == oo[0] == 'piper':
            return 'identical'
        if dd[0] == 'person' and oo[0] == 'piper':
            return 'poorer'
        if dd[0] == 'piper':
            return 'richer'
        return 'identical' if dd[1] and nz(dd[1]) == nz(oo[1]) else 'equivalent'
    if field == 'Etymology':
        if txt(d) == txt(o):
            return 'identical'
        if not txt(o):
            return 'missing' if txt(d) else 'identical'
        if not txt(d):
            return 'richer'
        fr = ety_french(d, o)
        ctx['ety_fr'] = fr
        (df, de), (of, oe) = ety_parts(d), ety_parts(o)
        if fr in ('fr_same', 'fr_part') and de and not oe and 'ety' in ctx['pending']:
            return 'pending_ai'
        return 'different'
    if field == 'Examples':
        D, O = items(field, d), items(field, o)
        if D == O:
            return 'identical'
        if not O:
            return 'missing'
        if len(O) < len(D) or (o or '').count('class="aib"') > (d or '').count('class="aib"'):
            return 'pending_ai' if 'examples' in ctx['pending'] else 'poorer'
        return 'richer' if set(D) < set(O) else 'equivalent'
    if field == 'French':
        v = sets(field, d, o)
        if v != 'identical' and items(field, o):
            strip = lambda xs: [LABELS.sub('', x).strip() for x in xs]
            if strip(items(field, d)) == strip(items(field, o)):
                return 'equivalent'
        return v
    if field in ('English', 'Homophones'):
        return sets(field, d, o)
    if field in ('Synonyms', 'Antonyms', 'Derived'):
        return sets(field, d, o, ctx['pending'].get(field, ()))
    a, b = txt(d), txt(o)
    if a == b:
        return 'identical'
    if not b:
        return 'missing'
    if not a:
        return 'richer'
    return 'different'


def audio_ctx(lemma, pos, dfields, lex, audio2, plan):
    """which recording each side uses (delivered: from the earlier run's own files, read only)"""
    c = {'d_audio': (None, None), 'd_audio2': (None, None), 'o_audio': (None, None), 'o_audio2': (None, None)}
    snd = lambda f: (re.search(r'\[sound:([^\]]+)\]', f or '') or [None, None])[1]
    if snd(dfields.get('Audio')):
        f = None
        d = (lex.get(lemma) or {}).get('data')
        if d:
            lx = {x['id']: x['pos'] for x in d['lexemes']}
            ready = sorted((a for a in d['audio'] if a.get('on_disk')), key=lambda a: (lx.get(a['lexeme_id']) != pos, not a.get('default')))
            if ready:
                f = (ready[0].get('source_page') or '').split('File:')[-1]
        c['d_audio'] = ('person', f)
    s2 = snd(dfields.get('Audio2'))
    if s2:
        if s2.startswith('frtop2_pp_'):
            c['d_audio2'] = ('piper', None)
        else:
            c['d_audio2'] = ('person', ((audio2.get(lemma) or {}).get('source_page') or '').split('File:')[-1])
    for name, p in plan.items():
        if p.get('lemma') == lemma:
            c['o_' + p['field'].lower()] = ('piper', None) if p['kind'] == 'piper' else ('person', p['commons_file'])
    return c


def pending_of(todo, lemma):
    """what ai_todo.json still asks for this word: {'ety': 1, 'examples': 1, 'Synonyms': {words}, ...}"""
    p = {}
    for x in (todo or {}).get('items', []):
        if x['kind'] == 'gloss' and x.get('of') == lemma:
            p.setdefault(x['field'], set()).add(x['word'])
        elif x['kind'] in ('ety', 'examples') and x.get('word') == lemma:
            p[x['kind']] = 1
    return p


def compare(delivered, offline, guid_fields=None, lex=None, audio2=None, plan=None, todo=None):
    D = OrderedDict((n['lemma'], n) for n in delivered)
    O = {n['lemma']: n for n in offline}
    table = {f: Counter() for f in FIELDS}
    rows, ety = {}, Counter()
    for lemma, n in D.items():
        df = dict(n['fields'])
        df.update((guid_fields or {}).get(n['guid'], {}))
        of = (O.get(lemma) or {}).get('fields', {})
        pos = {'nom': 'noun', 'verbe': 'verb', 'adjectif': 'adj', 'numéral': 'num'}.get(df['POS'].split(' ·')[0], df['POS'])
        ctx = audio_ctx(lemma, pos, df, lex or {}, audio2 or {}, plan or {})
        ctx['pending'] = pending_of(todo, lemma)
        rows[lemma] = {}
        for f in FIELDS:
            v = verdict(f, df.get(f, ''), of.get(f, ''), ctx)
            table[f][v] += 1
            rows[lemma][f] = v
        ety[ctx.get('ety_fr', 'n/a')] += 1
        rows[lemma]['_ety_fr'] = ctx.get('ety_fr', 'n/a')
    return table, rows, ety


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--delivered', required=True); ap.add_argument('--offline', required=True)
    ap.add_argument('--guid-fields'); ap.add_argument('--lexicon-cache'); ap.add_argument('--audio2'); ap.add_argument('--plan')
    ap.add_argument('--todo'); ap.add_argument('--json'); ap.add_argument('--label', default='')
    a = ap.parse_args(argv)
    j = lambda p, d=None: json.load(open(p, encoding='utf-8')) if p else d
    table, rows, ety = compare(j(a.delivered), j(a.offline), j(a.guid_fields, {}), j(a.lexicon_cache, {}), j(a.audio2, {}),
                               j(a.plan, {}), j(a.todo, {}))
    print(a.label)
    print('%-12s' % 'field' + ''.join('%11s' % c for c in CATS))
    tot = Counter()
    for f in FIELDS:
        print('%-12s' % f + ''.join('%11d' % table[f][c] for c in CATS))
        tot.update(table[f])
    n = sum(tot.values())
    ok = sum(tot[c] for c in PASS)
    print('%-12s' % 'ALL' + ''.join('%11d' % tot[c] for c in CATS))
    print('pass (identical + richer + equivalent): %d / %d = %.1f %%;  after the open AI items are written: %.1f %%' % (
        ok, n, 100 * ok / n, 100 * (ok + tot['pending_ai']) / n))
    print('etymology French text:', dict(ety))
    if a.json:
        json.dump({'label': a.label, 'table': {f: dict(c) for f, c in table.items()}, 'rows': rows, 'total': dict(tot),
                   'pass_pct': round(100 * ok / n, 1), 'pass_pct_after_ai': round(100 * (ok + tot['pending_ai']) / n, 1),
                   'ety_french': dict(ety)}, open(a.json, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return 0


if __name__ == '__main__':
    sys.exit(main())
