"""#1692 owner 「formes 形容詞變化都要完整」: fixed Forms for adjectives (4 cells), nouns (singulier / pluriel (+ féminin)),
determiners and numerals. Source: kaikki (English Wiktionary) inflection forms + head template (invariable), then the
lexicon's own form fields; whatever is still unsure goes to forms_ai.json (filled by Claude, marked AI).
    python forms_1692.py cur.json -> guid_fields.json, unsure.json"""
import json, sqlite3, re, sys, html, os
K = sqlite3.connect('D:/vibe_coding/english_card/lexicon/raw-data/kaikki-index.fr.sqlite3')
AIB = '<span class="aib">AI</span>'
AI = json.load(open('forms_ai.json', encoding='utf-8')) if os.path.exists('forms_ai.json') else {}  # in the work dir  # lemma -> {cell: form}
e = lambda s: html.escape(s, quote=False)
KPOS = {'adjectif': ('adj',), 'nom': ('noun',), 'déterminant': ('det', 'adj', 'article'), 'article': ('article', 'det'),
        'numéral': ('num', 'adj')}


def entries(w, poses):
    out = []
    for (p,) in K.execute("select payload from entries where language='fr' and normalized=?", (w,)):
        x = json.loads(p)
        if x.get('pos') in poses:
            out.append(x)
    out.sort(key=lambda x: poses.index(x['pos']))
    return out


def forms_of(x):
    fs = []
    for f in x.get('forms', []):
        t = set(f.get('tags') or [])
        if t & {'table-tags', 'inflection-template', 'alternative', 'obsolete', 'archaic', 'dated', 'rare', 'nonstandard', 'misspelling'}:
            continue
        fs.append((f['form'].replace('sound ', ''), t))
    return fs


def invariable(x):
    return any('invariable' in (h.get('expansion') or '') or (h.get('args') or {}).get('inv') or (h.get('args') or {}).get('2') == 'inv'
               for h in x.get('head_templates') or [])


def pick(fs, need, avoid=()):
    for f, t in fs:
        if need <= t and not (t & set(avoid)):
            return f
    return None


def cells_adj(w, xs, det=False):
    """masculin singulier / masculin pluriel / féminin singulier / féminin pluriel (+ before-vowel form)"""
    if any(invariable(x) for x in xs):
        return {'ms': w, 'mp': w, 'fs': w, 'fp': w, 'inv': True}, None
    fs = [f for x in xs for f in forms_of(x)]
    mp = pick(fs, {'masculine', 'plural'}) or pick(fs, {'plural'}, ('feminine',))
    fsg = pick(fs, {'feminine'}, ('plural',))
    fp = pick(fs, {'feminine', 'plural'})
    bv = pick(fs, {'before-vowel'})
    unsure = []
    if fsg is None:
        if w.endswith('e'):
            fsg = w
        else:
            unsure.append('fs')
    if mp is None:
        if re.search(r'[sxz]$', w):
            mp = w
        else:
            unsure.append('mp')
    if fp is None and det and mp:
        fp = mp  # (Manager 12/22) determiners: ces, mes, des — never cette+s / ma+s
    if fp is None:
        if fsg == w and mp:
            fp = mp
        elif fsg:
            fp = fsg + 's'
        else:
            unsure.append('fp')
    return {'ms': w, 'mp': mp, 'fs': fsg, 'fp': fp, 'bv': bv}, unsure or None


def cells_noun(w, xs, article):
    # (Manager 12/22) the headword is itself a plural (affaires, travaux, armes): singulier = its singular. Only when the
    # FIRST sense of the FIRST noun entry is "plural of X" — média, cas, fils, cours are singular words that also happen
    # to be plurals of médium, CA, fil, cour.
    s0 = (xs[0].get('senses') or [{}])[0] if xs else {}
    if 'plural' in (s0.get('tags') or []) and s0.get('form_of'):
        return {'sg': s0['form_of'][0]['word'], 'pl': w}, None
    fs = [f for x in xs[:1] for f in forms_of(x)]  # the first noun entry only (fait: no participle feminine)
    pl = pick(fs, {'plural'}, ('feminine',))
    fem = pick(fs, {'feminine'}, ('plural',))
    fempl = pick(fs, {'feminine', 'plural'})
    unsure = []
    if pl is None:
        if re.search(r'[sxz]$', w) or any(invariable(x) for x in xs[:1]):
            pl = w
        else:
            unsure.append('pl')
    c = {'sg': w, 'pl': pl}
    if fem:
        c['fsg'] = fem
        c['fpl'] = fempl or (fem if re.search(r'[sxz]$', fem) else fem + 's')
    return c, unsure or None


def render(kind, c, ai_cells=()):
    mark = lambda k: '<b>%s</b>%s' % (e(c[k]), '') if k not in ai_cells else '<b>%s</b>' % e(c[k])
    if kind == 'adj':
        parts = ['masculin singulier : %s' % mark('ms'), 'masculin pluriel : %s' % mark('mp'),
                 'féminin singulier : %s' % mark('fs'), 'féminin pluriel : %s' % mark('fp')]
        s = ' · '.join(parts)
        if c.get('bv'):
            s += ' · devant voyelle : <b>%s</b>' % e(c['bv'])
        if c.get('inv'):
            s += ' · <i>invariable</i>'
    else:
        parts = ['singulier : %s' % mark('sg'), 'pluriel : %s' % mark('pl')]
        if c.get('fsg'):
            parts += ['féminin singulier : %s' % mark('fsg'), 'féminin pluriel : %s' % mark('fpl')]
        s = ' · '.join(parts)
    return s + (AIB if ai_cells else '')


# Claude (12/22, marked AI): words kaikki leaves unsure — possessives, numerals, a few nouns
A4 = lambda ms, mp, fs, fp, extra='': ('masculin singulier : <b>%s</b> · masculin pluriel : <b>%s</b> · féminin singulier : <b>%s</b> · '
                                      'féminin pluriel : <b>%s</b>%s' % (ms, mp, fs, fp, extra)) + AIB
PR = lambda su, cod, coi, ton, extra='': ('sujet : <b>%s</b> · objet direct : <b>%s</b> · objet indirect : <b>%s</b> · tonique : <b>%s</b>%s' % (su, cod, coi, ton, extra)) + AIB
INV = lambda w: A4(w, w, w, w, ' · <i>invariable</i>')
MANUAL = {'la': A4('le', 'les', 'la', 'les', ' · devant voyelle : <b>l’</b>'), 'sa': A4('son', 'ses', 'sa', 'ses', ' · devant voyelle : <b>son</b>'),
          'ses': A4('son', 'ses', 'sa', 'ses', ' · devant voyelle : <b>son</b>'), 'leur': A4('leur', 'leurs', 'leur', 'leurs'),
          'votre': A4('votre', 'vos', 'votre', 'vos'), 'mes': A4('mon', 'mes', 'ma', 'mes', ' · devant voyelle : <b>mon</b>'),
          'cet': A4('ce', 'ces', 'cette', 'ces', ' · devant voyelle : <b>cet</b>'), 'ta': A4('ton', 'tes', 'ta', 'tes', ' · devant voyelle : <b>ton</b>'),
          'bonne': A4('bon', 'bons', 'bonne', 'bonnes'), 'attention': 'singulier : <b>attention</b> · pluriel : <b>attentions</b>' + AIB,
          'plupart': 'singulier : <b>plupart</b> · pas de pluriel' + AIB, 'gens': 'pluriel : <b>gens</b> · toujours au pluriel' + AIB, 'million': 'singulier : <b>million</b> · pluriel : <b>millions</b>' + AIB, 'milliard': 'singulier : <b>milliard</b> · pluriel : <b>milliards</b>' + AIB}
MANUAL.update({
    'un': A4('un', 'des', 'une', 'des'), 'du': A4('du', 'des', 'de la', 'des', ' · devant voyelle : <b>de l’</b>'),
    'ce': A4('ce', 'ces', 'cette', 'ces', ' · devant voyelle : <b>cet</b>'), 'son': A4('son', 'ses', 'sa', 'ses', ' · devant voyelle : <b>son</b>'),
    'mon': A4('mon', 'mes', 'ma', 'mes', ' · devant voyelle : <b>mon</b>'), 'ton': A4('ton', 'tes', 'ta', 'tes', ' · devant voyelle : <b>ton</b>'),
    'tes': A4('ton', 'tes', 'ta', 'tes', ' · devant voyelle : <b>ton</b>'),
    # forms_1692b: personal pronouns as sujet / objet direct / objet indirect / tonique
    'vous': PR('vous', 'vous', 'vous', 'vous', ' · <i>invariable</i>'),
    'me': PR('je', 'me', 'me', 'moi', ' · devant voyelle : <b>m’</b>'), 'te': PR('tu', 'te', 'te', 'toi', ' · devant voyelle : <b>t’</b>'),
    'toi': PR('tu', 'te', 'te', 'toi', ' · devant voyelle : <b>t’</b>'),
    'soi': 'réfléchi : <b>se</b> · tonique : <b>soi</b> · devant voyelle : <b>s’</b> · <i>invariable</i>' + AIB,
    'chacun': 'masculin singulier : <b>chacun</b> · féminin singulier : <b>chacune</b> · pas de pluriel' + AIB,
    'auquel': A4('auquel', 'auxquels', 'à laquelle', 'auxquelles'),
    'tout': A4('tout', 'tout', 'toute', 'toutes', ' · <i>adverbe : toute(s) devant un adjectif féminin commençant par une consonne</i>'),
})
MANUAL.update({  # 1001-1500 gaps (Claude 12/23, AI)
    'sympa': A4('sympa', 'sympas', 'sympa', 'sympas'),
    'cent': A4('cent', 'cents', 'cent', 'cents', ' · <i>cents seulement multiplié et en fin de nombre (deux cents, deux cent un)</i>'),
    'informatique': 'singulier : <b>informatique</b> · pas de pluriel' + AIB,
    'perso': A4('perso', 'persos', 'perso', 'persos'),
    'rock': 'singulier : <b>rock</b> · pas de pluriel' + AIB, 'foot': 'singulier : <b>foot</b> · pas de pluriel' + AIB,
    'efficacité': 'singulier : <b>efficacité</b> · pluriel : <b>efficacités</b>' + AIB, 'zéro': 'singulier : <b>zéro</b> · pluriel : <b>zéros</b>' + AIB,
})
for _n in ('deux', 'trois', 'quatre', 'cinq', 'six', 'sept', 'huit', 'dix', 'vingt', 'mille', 'douze', 'quinze', 'trente'):
    MANUAL[_n] = INV(_n)


def forms_html(w, pos_fr, article=''):
    """the Forms field for one word (pos_fr: the card's POS text, e.g. 'adjectif', 'nom · masculin'); '' for verbs etc."""
    pos = pos_fr.split(' ·')[0].strip()
    base = next((k for k in KPOS if pos.startswith(k)), None)
    if w in MANUAL:
        return MANUAL[w]
    if not base or ' ' in w:
        return None
    xs = entries(w, KPOS[base])
    c, uns = cells_noun(w, xs, article) if base == 'nom' else cells_adj(w, xs, det=base != 'adjectif')
    kind = 'noun' if base == 'nom' else 'adj'
    if uns:
        fix = AI.get(w)
        if not fix:
            return {'unsure': uns, 'have': c}
        c.update(fix)
        return render(kind, c, tuple(uns))
    return render(kind, c)


if __name__ == '__main__':
    CUR = json.load(open(sys.argv[1], encoding='utf-8'))
    OUT, UNSURE, SKIP = {}, {}, []
    for r in CUR:
        w = html.unescape(re.sub(r'<[^>]+>', '', r['Word'])).strip()
        pos = r['POS'].split(' ·')[0].strip()
        base = next((k for k in KPOS if pos.startswith(k)), None)
        if w in MANUAL:
            if MANUAL[w] != r['Forms']:
                OUT[r['guid']] = {'Forms': MANUAL[w], '_word': w, '_old': r['Forms']}
            continue
        if not base or ' ' in w:
            continue
        xs = entries(w, KPOS[base])
        if base == 'nom':
            c, uns = cells_noun(w, xs, r['Article'])
            kind = 'noun'
        else:
            c, uns = cells_adj(w, xs, det=base != 'adjectif')
            kind = 'adj'
        ai_cells = ()
        if uns:
            fix = AI.get(w)
            if fix:
                c.update(fix); ai_cells = tuple(uns)
            else:
                UNSURE[w] = {'guid': r['guid'], 'pos': pos, 'have': c, 'missing': uns, 'current': r['Forms']}; continue
        new = render(kind, c, ai_cells)
        if new != r['Forms']:
            OUT[r['guid']] = {'Forms': new, '_word': w, '_old': r['Forms']}
    json.dump({g: {'Forms': v['Forms']} for g, v in OUT.items()}, open('guid_fields.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(OUT, open('changes_debug.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(UNSURE, open('unsure.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('changed', len(OUT), 'unsure', len(UNSURE))
