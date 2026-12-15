"""Subscription deck packager (card #1646): French → 中文（zh-TW）Anki deck from the lexicon DB.

    python lexicon/tools/deck/build_deck.py [--out DIR] [--level A1] [--limit 100] [--sample 50] [--words a,b]

Output (default lexicon/exports/deck_build/): french_zh.apkg, CHANGELOG.md, credits.html, report.json and
manifest.json (guid → content hash / mod time / ids; keep it, the next build reads it).
--sample N writes the first N notes to <out>/sample/ (same note type, deck and GUIDs, so a subscriber who
imports the full deck later keeps their progress); release.py only looks at <out>/*.apkg.

Rules (lexicon/docs/research/subscription_setup.md §3–4, deck_licensing.md; owner #1950 乙案):
- GUID = sha1("fr" + lemma + pos + sense ordinal); model / deck ids fixed. A GUID once released must not change.
- A note whose fields did not change keeps its old mod time (Anki then leaves it alone on re-import).
- Word audio: only files with a clear licence (CC0 / CC BY / CC BY-SA / public domain / Azure synthesis).
- Example sentences: Tatoeba only (CC BY 2.0 FR), author and sentence id in Credit and credits.html.
- Wiktionnaire definitions, etymology, synonyms / antonyms / derived words are included; the deck text is
  CC BY-SA 4.0. Chinese text made by AI carries the AI badge. GIFs (card #1647) are labelled AI-generated.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import sqlite3
import sys
import tempfile
import time
import zipfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEXICON = HERE.parents[1]
sys.path.insert(0, str(LEXICON / "backend"))
sys.path.insert(0, str(HERE))

OUT_DEFAULT = LEXICON / "exports" / "deck_build"
APKG_NAME = "french_zh.apkg"
NOTETYPE_DIR = HERE / "notetype_zh"

MID = 1796342401646          # note type id: fixed forever
DID = 1796342401647          # deck id: fixed forever
MODEL_NAME = "法語單字 中文版 (card1646)"
DECK_NAME = "法語單字 A1–A2（中文版）"
FIELDS = ['Word', 'Article', 'POS', 'IPA', 'Audio', 'Meaning', 'Chinese', 'Usage', 'Image', 'French', 'English',
          'Examples', 'Conjugation', 'Forms', 'Synonyms', 'Antonyms', 'Homophones', 'Derived', 'Etymology',
          'Credit', 'Rank', 'Level']

CC_BYSA = "https://creativecommons.org/licenses/by-sa/4.0/deed.zh-hant"
CC_BY_FR = "https://creativecommons.org/licenses/by/2.0/fr/"
DESC = (
    "給台灣人的法語單字卡（法文→中文），適用 DELF A1–A2 程度。<br>"
    "中文詞義、部分例句翻譯與 GIF 動畫由 AI 生成，經人工抽查，卡上標有「AI」。<br>"
    "釋義與詞源取自 Wiktionary 與 Wiktionnaire 貢獻者，依 CC BY-SA 4.0 授權；本牌組的文字內容同樣以 "
    f"<a href=\"{CC_BYSA}\">CC BY-SA 4.0</a> 釋出。GIF 動畫為 AI 生成。<br>"
    f"例句：Tatoeba（tatoeba.org），<a href=\"{CC_BY_FR}\">CC BY 2.0 FR</a>，句子編號與作者見每張卡的出處欄與 credits.html。<br>"
    "發音：Wikimedia Commons／Lingua Libre 錄音（作者與授權見每張卡的出處欄）；其餘為 Azure 合成語音。<br>"
    "詞形、音標與英文釋義：Wiktionary（Kaikki.org 整理）。<br>"
    "本牌組為 DELF A1–A2 備考用的自製教材，與 France Éducation international 無關，非官方教材。"
)

AIB = '<span class="aib">AI</span>'
POS_ZH = {'noun': '名詞', 'verb': '動詞', 'adj': '形容詞', 'adv': '副詞', 'pron': '代名詞', 'prep': '介系詞',
          'det': '限定詞', 'conj': '連接詞', 'num': '數詞', 'intj': '感嘆詞', 'particle': '小品詞'}
POS_FR = {'noun': 'nom', 'verb': 'verbe', 'adj': 'adjectif', 'adv': 'adverbe', 'pron': 'pronom', 'prep': 'préposition',
          'det': 'déterminant', 'conj': 'conjonction', 'num': 'numéral', 'intj': 'interjection', 'particle': 'particule'}
# the lexicon lists a minor part of speech first for these very common words (old build_french_deck.py)
POS_FIX = {'ce': 'det', 'son': 'det', 'pendant': 'prep', 'ne': 'particle', 'parti': 'noun', 'bonne': 'adj',
           'mal': 'adv', 'sauf': 'prep',
           # Lexique tags 「un peu」「de nouveau」 as nouns, which outweighs the adverb / adjective
           'peu': 'adv', 'nouveau': 'adj'}
LABELS = {x.lower() for x in (
    'Familier', 'Québec', 'Vieilli', 'Argot', 'Désuet', 'Vulgaire', 'Anglicisme', 'Rare', 'Populaire', 'Louisiane',
    'Péjoratif', 'Courant', 'Soutenu', 'Très rare', 'Archaïsme', 'Ironique', 'Lorraine', 'Littéraire', 'Belgique',
    'Suisse', 'Acadie', 'Canada', 'Afrique', 'Neutre', 'Plaisant', 'Technique', 'Moderne', 'Régional', 'Antiphrase',
    'Euphémisme', 'Enfantin', 'Injurieux', 'Raciste', 'Vieux', 'Sens figuré', 'Figuré', 'Par extension',
    'Néologisme', 'Poétique', 'Ancien', 'Familièrement', 'Informel', 'Langage enfantin', 'France', 'Maghreb',
    'Antilles', 'Réunion')}

e = lambda s: html.escape(str(s), quote=False)
ea = lambda s: html.escape(str(s), quote=True)


# ---------------------------------------------------------------- pure helpers (tested)

def note_guid(lemma: str, pos: str, sense: int = 1) -> str:
    """Stable note GUID: sha1("fr" + lemma + pos + sense ordinal). Never change this formula."""
    return hashlib.sha1("\x1f".join(("fr", lemma, pos, str(sense))).encode("utf-8")).hexdigest()[:20]


LICENSE_RX = re.compile(r'^(?:CC0(?: 1\.0)?|Public domain|CC (?:BY|BY-SA|SA) \d\.\d(?: fr)?|Azure Speech 合成語音)$', re.I)


def audio_license_ok(row: dict) -> bool:
    """A recording may go into the paid deck: licence present and known; CC BY* needs someone to credit
    (speaker, or the Commons / Lingua Libre file page that names the author)."""
    lic = (row.get("license") or "").strip()
    if not lic or not LICENSE_RX.match(lic):
        return False
    if re.match(r'CC (BY|SA)', lic, re.I):
        return bool((row.get("speaker") or "").strip() or (row.get("source_page") or "").strip())
    return True


def speaker_name(row: dict) -> str:
    """Commons' machine-made author text → a name ('Speaker: X Recorder: Y' → X; 'No machine-readable
    author provided. X assumed (…)' → X); empty when there is no name (the file page link credits then)."""
    s = ' '.join((row.get("speaker") or "").split())
    s = re.sub(r'^No machine-readable author provided\.\s*', '', s)
    s = re.sub(r'\s*assumed \(based on copyright claims\)\.?$', '', s)
    m_ = re.match(r'Speaker:\s*(.+?)(?:\s+Recorder:.*)?$', s)
    s = m_.group(1) if m_ else s
    return '' if s.lower().startswith('no machine-readable') else s[:80]


def clean_related(words: list[str]) -> list[str]:
    """Drop Wiktionnaire list headings that come through as links (« Locutions en français utilisant … »)."""
    return [w for w in words if not re.match(r'(Locutions|Catégorie|Annexe|Liste|Wiktionnaire)\b', w) and len(w.split()) <= 4]


LEXIQUE = LEXICON / "raw-data" / "lexique" / "Lexique383.tsv"
CGRAM = {'NOM': 'noun', 'VER': 'verb', 'AUX': 'verb', 'ADJ': 'adj', 'ADV': 'adv', 'PRE': 'prep', 'CON': 'conj',
         'ONO': 'intj', 'ADJ:num': 'num', 'ADJ:pos': 'det', 'ADJ:dem': 'det', 'ADJ:ind': 'det', 'ADJ:int': 'det',
         'ART:def': 'det', 'ART:ind': 'det'}
_POSFREQ: dict = {}


def pos_freq() -> dict:
    """{lemma: {pos: films+books lemma frequency}} from Lexique 3.83 (frequency is per part of speech)."""
    if not _POSFREQ and LEXIQUE.exists():
        with open(LEXIQUE, encoding="utf-8") as f:
            next(f)
            for line in f:
                c = line.split("\t")
                p = CGRAM.get(c[3]) or ('pron' if c[3].startswith('PRO') else None)
                if p:
                    d = _POSFREQ.setdefault(c[2], {})
                    d[p] = max(d.get(p, 0.0), float(c[6] or 0) + float(c[7] or 0))
    return _POSFREQ


def main_pos(lemma: str, defs: list[dict], freq: dict | None = None) -> str:
    """The part of speech a learner meets first: of the lexicon's parts of speech, the most frequent one in
    Lexique 3.83 (devoir → verb, not noun 'homework'); no Lexique row → the first definition's
    (Kaikki order is not frequency order)."""
    have = list(dict.fromkeys(d.get('pos') for d in defs if d.get('pos')))
    f = (pos_freq() if freq is None else freq).get(lemma) or {}
    scored = [p for p in have if f.get(p)]
    return max(scored, key=lambda p: f[p]) if scored else (have[0] if have else '')


def content_hash(values: dict) -> str:
    return hashlib.sha1("\x1f".join(values[f] for f in FIELDS).encode("utf-8")).hexdigest()


def keep_mod(prev: dict | None, h: str, now: int) -> int:
    """Old mod time when the note's content is unchanged, else now."""
    return prev["mod"] if prev and prev.get("hash") == h else now


def merge_words(a, b, limit, lemma=''):
    seen = dict.fromkeys(x for x in list(a or []) + list(b or [])
                         if x and x.lower() != lemma.lower() and x.lower() not in LABELS)
    single = [x for x in seen if ' ' not in x]
    return (single + [x for x in seen if ' ' in x])[:limit]


# ---------------------------------------------------------------- data from the lexicon

def word_list(level: str, limit: int, words: list[str] | None) -> list[tuple[str, str]]:
    """[(lemma, cefr)] in the reviewed list's frequency order (fr_cefr_reviewed.json, card #335)."""
    cefr = json.loads((LEXICON / "backend" / "app" / "fr_cefr_reviewed.json").read_text(encoding="utf-8"))["words"]
    if words:
        return [(w, cefr.get(w, '')) for w in words]
    levels = level.split(",")
    return [(w, l) for w, l in cefr.items() if l in levels][:limit * 2]  # spare: some may lack data


class Builder:
    def __init__(self, s, zh_content: dict | None = None):
        self.s = s
        self.zc = zh_content or {}            # (lemma, pos) -> card #1649 entry
        self.media: dict[str, Path] = {}      # media name -> file
        self.media_lic: dict[str, str] = {}   # media name -> licence (checked at the end)
        self.credits: list[dict] = []
        self.stats = Counter()
        self.unclear = Counter()
        from app import config
        self.MEDIA_ROOT = Path(config.MEDIA)

    def asset(self, aid: int) -> dict | None:
        from app import models as m
        a = self.s.get(m.AudioAsset, aid)
        return None if a is None else {"id": a.id, "path": a.path, "license": a.license, "speaker": a.speaker,
                                       "attribution": a.attribution, "source": a.source,
                                       "source_page": a.source_page}

    def add_media(self, rel: str, lic: str) -> str | None:
        p = self.MEDIA_ROOT / rel
        if not p.is_file():
            return None
        h = hashlib.sha1(p.read_bytes()).hexdigest()[:16]
        name = f"frzh_{h}{p.suffix.lower()}"
        self.media[name] = p
        self.media_lic[name] = lic
        return name

    # -- word audio
    def word_audio(self, w: dict, pos: str) -> tuple[str, dict | None]:
        lex = {x['id']: x['pos'] for x in w['lexemes']}
        cands = sorted((a for a in w['audio'] if a.get('on_disk')),
                       key=lambda a: (lex.get(a['lexeme_id']) != pos, not a.get('default')))
        for a in cands:
            row = self.asset(a['id'])
            if row and row['path'] and audio_license_ok(row):
                name = self.add_media(row['path'], row['license'])
                if name:
                    return f'[sound:{name}]', row
            elif row:
                self.unclear['word_audio_skipped'] += 1
        return '', None

    # -- examples
    def examples(self, en: dict, zh: dict | None, lemma: str, F: dict, zex: dict | None = None) -> tuple[str, list[dict], bool]:
        forms = {lemma.lower()}
        for k, v in F.items():
            if k.startswith('fr_') or k == 'inflections':
                forms |= {x['form'].lower() for x in v.get('items') or [] if len(x.get('form') or '') > 1}
        rx = re.compile(r'(?<![\w-])(%s)(?![\w-])' % '|'.join(sorted(map(re.escape, forms), key=len, reverse=True)), re.I)
        meta = {}
        for src in (en, zh):
            if src:
                for i in {f['field']: f for f in src['fields']}.get('example_sentences', {}).get('items') or []:
                    meta.setdefault(i.get('key'), i)
        cand, seen = [], set()
        # Chinese pairs first (zh-TW data), then English pairs from the fr→en data
        for rank, src in ((0, zh), (1, en)):
            for x in (src or {}).get('examples') or []:
                t, tr, mi = x.get('text') or '', x.get('translation') or {}, meta.get(x.get('key')) or {}
                if t in seen or x.get('source') != 'tatoeba' or not mi.get('tatoeba_id'):
                    if x.get('source') != 'tatoeba':
                        self.unclear['example_not_tatoeba'] += 1
                    continue
                ztr = (zex or {}).get(t)
                if ztr:  # card #1649's Chinese translation of this sentence
                    tr, is_zh = ztr, True
                else:
                    is_zh = rank == 0
                if not tr.get('text') or tr.get('source') not in ('tatoeba', 'ai_translate'):
                    continue
                seen.add(t)
                cand.append(((not is_zh, not rx.search(t), not 12 <= len(t) <= 60, x.get('level') or 'Z', len(t)),
                             x, tr, mi, is_zh))
        cand.sort(key=lambda c: c[0])
        out, cred, ai = [], [], False
        for k, (_, x, tr, mi, is_zh) in enumerate(cand[:10]):
            marked = rx.sub(lambda m_: '\x01%s\x02' % m_.group(1), x['text'])
            player = ''
            if k < 3 and x.get('audio') and x['audio'].get('path'):
                row = self.asset(x['audio']['id'])
                if row and audio_license_ok(row):
                    name = self.add_media(row['path'], row['license'])
                    if name:
                        player = f'<audio controls preload="none" src="{name}" style="height:26px;vertical-align:middle"></audio>'
            tr_ai = tr.get('source') == 'ai_translate'
            ai |= tr_ai
            out.append('<div class="ex"><div class="fr">%s %s</div><div class="%s">%s%s</div></div>' % (
                e(marked).replace('\x01', '<b>').replace('\x02', '</b>'), player, 'zt' if is_zh else 'tr',
                e(tr['text']), AIB if tr_ai else ''))
            cred.append({"id": mi['tatoeba_id'], "owner": mi.get('owner') or '', "text": x['text'],
                         "tr_id": tr.get('tatoeba_id'), "tr_lang": 'zh' if is_zh else 'en', "tr_ai": tr_ai})
            self.stats['ex_zh' if is_zh else 'ex_en'] += 1
        return ''.join(out), cred, ai

    def build_note(self, lemma: str, level: str, rank: int) -> dict | None:
        from app import views
        try:
            en = views.word(self.s, 'fr', 'en', lemma)
        except KeyError:
            return None
        try:
            zh = views.word(self.s, 'fr', 'zh-TW', lemma)
        except KeyError:
            zh = None
        F = {f['field']: f for f in en['fields']}
        Z = {f['field']: f for f in zh['fields']} if zh else {}
        it = lambda D, n: (D.get(n) or {}).get('items') or []
        defs = [x for x in it(F, 'definition') if x.get('gloss')]
        if not defs:
            return None
        pos = POS_FIX.get(lemma) or main_pos(lemma, defs)
        sense = 1  # one note per (lemma, pos) for now; further senses would get 2, 3 …
        gender = [x['form'] for x in it(F, 'fr_gender')]
        article = ''
        if pos == 'noun':
            article = {'m': 'un', 'f': 'une'}.get(gender[0], '') if len(set(gender)) == 1 else ('un / une' if set(gender) >= {'m', 'f'} else '')
        ipas = it(F, 'ipa')
        ipa = next((x['ipa'] for x in ipas if x.get('pos') == pos), ipas[0]['ipa'] if ipas else '')
        audio, arow = self.word_audio(en, pos)

        # Chinese senses of this part of speech (zh-TW data, AI marked)
        zsen = [x for x in (zh or {}).get('senses') or [] if x.get('pos') == pos and (x.get('native') or {}).get('text')]
        chinese = ''.join('<li>%s%s</li>' % (e(x['native']['text']), AIB if x['native'].get('ai') else '') for x in zsen[:5])
        meaning = (e(zsen[0]['native']['text']) + (AIB if zsen[0]['native'].get('ai') else '')) if zsen else ''
        zh_ai = any(x['native'].get('ai') for x in zsen[:5])
        usage, zex = '', {}
        zc = self.zc.get((lemma, pos))
        if zc:  # card #1649 (short Chinese equivalents, usage note, sentence translations) beats the DB's
            zs = [x for x in zc.get('senses') or [] if x.get('zh_short')]
            zs = sorted(zs, key=lambda x: not x.get('common'))
            if zs:
                chinese = ''.join('<li>%s%s</li>' % (e(x['zh_short']), AIB if x.get('ai', True) else '') for x in zs[:5])
                meaning = e(zs[0]['zh_short']) + (AIB if zs[0].get('ai', True) else '')
                zh_ai = any(x.get('ai', True) for x in zs[:5])
                self.stats['zh_from_1649'] += 1
            if zc.get('usage_zh'):
                usage = e(zc['usage_zh']) + (AIB if zc.get('usage_ai', True) else '')
            zex = {x['fr']: {'text': x['zh'], 'source': 'tatoeba' if x.get('zh_source') == 'tatoeba' else 'ai_translate'}
                   for x in zc.get('examples') or [] if x.get('fr') and x.get('zh')}

        rare = lambda x: bool({'archaic', 'obsolete', 'rare', 'dated', 'vulgar', 'historical'} & set(x.get('labels') or []))
        main = sorted((x for x in defs if x.get('pos') == pos), key=rare)[:5]
        english = ''.join('<li>%s%s</li>' % ('<span class="lab">(%s)</span> ' % e(', '.join(x['labels'][:2])) if x.get('labels') else '',
                                              e(x['gloss'])) for x in main)

        import frwiktionnaire as fw
        page = fw.fetch(lemma)
        wk = fw.parse(page['html'] if page else '', pos)
        wk.update(syn=clean_related(wk['syn']), ant=clean_related(wk['ant']), der=clean_related(wk['der']))
        if page is None:
            self.stats['wiktionnaire_unreachable'] += 1

        # conjugation / forms
        f2 = lambda n: ' / '.join(x['form'] for x in it(F, n)[:2])
        conj = ''
        if pos == 'verb':
            people = ['1s', '2s', '3s', '1p', '2p', '3p']
            tenses = [('Présent', 'present'), ('Imparfait', 'imperfect'), ('Futur', 'future'), ('Conditionnel', 'conditional'), ('Subjonctif', 'subjunctive')]
            cols = [(t, k) for t, k in tenses if any(f2('fr_%s_%s' % (k, p)) for p in people)]
            if cols:
                conj = '<div class="scroll"><table><tr><th></th>' + ''.join('<th>%s</th>' % t for t, _ in cols) + '</tr>'
                for p, who in zip(people, ['je', 'tu', 'il / elle', 'nous', 'vous', 'ils / elles']):
                    conj += '<tr><th>%s</th>' % who + ''.join('<td>%s</td>' % (e(f2('fr_%s_%s' % (k, p))) or '—') for _, k in cols) + '</tr>'
                conj += '</table></div>'
                extra = [(a, f2(b)) for a, b in [('Participe passé', 'fr_past_participle'), ('Participe présent', 'fr_present_participle'), ('Auxiliaire', 'fr_auxiliary')]]
                imp = ', '.join(x for x in (f2('fr_imperative_2s'), f2('fr_imperative_1p'), f2('fr_imperative_2p')) if x)
                extra.append(('Impératif', imp))
                conj += '<div class="kv">' + ' · '.join('%s : <b>%s</b>' % (a, e(v)) for a, v in extra if v) + '</div>'
        forms = []
        if it(F, 'fr_plural') and pos in ('noun', 'adj'):
            forms.append('複數 pluriel : <b>%s</b>' % e(it(F, 'fr_plural')[0]['form']))
        for k, lab in (('fr_feminine', '陰性 féminin'), ('fr_feminine_singular', '陰性 féminin'), ('fr_masculine_plural', '陽性複數 masculin pluriel'), ('fr_feminine_plural', '陰性複數 féminin pluriel')):
            if pos in ('adj', 'det', 'noun') and it(F, k):
                forms.append('%s : <b>%s</b>' % (lab, e(it(F, k)[0]['form'])))

        # relation words: Wiktionnaire first, then the lexicon; Chinese gloss when the zh-TW data has one
        zrel = {k: {(r['word'] or '').lower(): r.get('native') for r in v['items']} for k, v in ((zh or {}).get('relations') or {}).items()}
        erel = {k: [r['word'] for r in v['items'] if not r.get('hide_by_default')] for k, v in (en.get('relations') or {}).items()}

        def rel_html(words, kind):
            out = []
            for w in words:
                g = (zrel.get(kind) or {}).get(w.lower())
                out.append('<div>%s%s</div>' % (e(w), (' <span class="gloss">— %s</span>%s' % (e(g['text']), AIB if g.get('ai') else '')) if g and g.get('text') else ''))
            return ''.join(out)

        ex, ex_cred, ex_ai = self.examples(en, zh, lemma, F, zex)
        ety = wk['ety'][:600] + ('…' if len(wk['ety']) > 600 else '')
        zety = next((x for x in it(Z, 'etymology_native') if x.get('text')), None)
        etymology = e(ety) + ('<div class="zt" style="margin-top:4px">%s%s</div>' % (e(zety['text']), AIB if zety.get('ai', True) else '') if zety else '')

        # Credit line (small print at the bottom of the back)
        parts = [f'#{rank}']
        if arow:
            if arow['license'].startswith('Azure'):
                parts.append('發音：Azure 合成語音')
            else:
                who = speaker_name(arow) or '作者見檔案頁'
                src = 'Lingua Libre' if arow['source'] == 'lingualibre' else 'Wikimedia Commons'
                link = arow.get('source_page') or ''
                parts.append('發音：%s／%s（%s）' % (src, f'<a href="{ea(link)}">{e(who)}</a>' if link else e(who), e(arow['license'])))
        if ex_cred:
            parts.append('例句：Tatoeba（CC BY 2.0 FR）' + '、'.join(
                f'<a href="https://tatoeba.org/sentences/show/{c["id"]}">#{c["id"]}</a> {e(c["owner"])}' for c in ex_cred))
        if wk['defs'] or wk['ety'] or wk['syn'] or wk['ant'] or wk['der']:
            parts.append('釋義與詞源：<a href="%s">Wiktionnaire</a>／Wiktionary 貢獻者，<a href="%s">CC BY-SA 4.0</a>' % (ea(fw.page_url(page)), CC_BYSA))
        else:
            parts.append('英文釋義與詞形：Wiktionary 貢獻者（Kaikki.org），<a href="%s">CC BY-SA 4.0</a>' % CC_BYSA)
        if zh_ai or ex_ai or usage or AIB in etymology:
            parts.append('中文詞義與部分翻譯：AI 生成')

        pos_label = POS_ZH.get(pos, pos) + ' ' + POS_FR.get(pos, pos)
        if pos == 'noun' and gender:
            pos_label += {'m': ' · 陽性', 'f': ' · 陰性'}.get(gender[0], '')
        v = {
            'Word': e(en.get('display') or lemma), 'Article': article, 'POS': pos_label, 'IPA': e(ipa), 'Audio': audio,
            'Meaning': meaning, 'Chinese': '<ol>' + chinese + '</ol>' if chinese else '', 'Usage': usage, 'Image': '',
            'French': '<ol>' + ''.join('<li>%s</li>' % e(x) for x in wk['defs'][:4]) + '</ol>' if wk['defs'] else '',
            'English': '<ol>' + english + '</ol>' if english else '',
            'Examples': ex, 'Conjugation': conj, 'Forms': ' · '.join(dict.fromkeys(forms)),
            'Synonyms': rel_html(merge_words(wk['syn'], erel.get('synonyms', [])[:20], 12, lemma), 'synonyms'),
            'Antonyms': rel_html(merge_words(wk['ant'], erel.get('antonyms', [])[:20], 8, lemma), 'antonyms'),
            'Homophones': '<br>'.join(e(x.get('word') or x.get('form')) for x in it(F, 'homophones')[:6] if x.get('word') or x.get('form')),
            'Derived': rel_html(merge_words(wk['der'], erel.get('derived_terms', [])[:30], 12, lemma), 'derived_terms'),
            'Etymology': etymology, 'Credit': ' · '.join(parts), 'Rank': str(rank), 'Level': level,
        }
        self.credits.append({"rank": rank, "lemma": lemma, "pos": pos, "audio": arow, "examples": ex_cred,
                             "wiktionnaire": fw.page_url(page) if page and page.get('revid') else None,
                             "wiktionnaire_history": fw.history_url(page) if page and page.get('revid') else None})
        return {"lemma": lemma, "pos": pos, "sense": sense, "guid": note_guid(lemma, pos, sense), "level": level,
                "values": v}


# ---------------------------------------------------------------- outputs

def credits_html(credits: list[dict], built: str) -> str:
    rows = []
    for c in credits:
        a = c['audio']
        if a:
            who = e(speaker_name(a) or ('Azure 合成語音' if a['license'].startswith('Azure') else '作者見檔案頁'))
            au = '%s（%s）%s' % (who, e(a['license']), f' <a href="{ea(a["source_page"])}">檔案頁</a>' if a.get('source_page') else '')
        else:
            au = '—'
        ex = '<br>'.join(
            f'<a href="https://tatoeba.org/sentences/show/{x["id"]}">#{x["id"]}</a> {e(x["owner"])}：{e(x["text"])}'
            + (f'（翻譯 <a href="https://tatoeba.org/sentences/show/{x["tr_id"]}">#{x["tr_id"]}</a>）' if x.get('tr_id') else '')
            + ('（中文翻譯 AI）' if x.get('tr_ai') else '') for x in c['examples']) or '—'
        wk = (f'<a href="{ea(c["wiktionnaire"])}">頁面版本</a>・<a href="{ea(c["wiktionnaire_history"])}">貢獻者</a>'
              if c.get('wiktionnaire') else '—')
        rows.append(f'<tr><td>{c["rank"]}</td><td>{e(c["lemma"])}</td><td>{e(c["pos"])}</td><td>{au}</td><td>{wk}</td><td>{ex}</td></tr>')
    return f"""<!doctype html><meta charset="utf-8"><title>出處與授權 · {e(DECK_NAME)}</title>
<style>body{{font:14px/1.5 sans-serif;margin:20px;max-width:1200px}}td,th{{border:1px solid #ccc;padding:4px;vertical-align:top}}table{{border-collapse:collapse}}</style>
<h1>出處與授權</h1><p>{DESC}</p><p>產生時間：{e(built)}</p>
<h2>授權</h2><ul>
<li>牌組文字內容（含 Wiktionary／Wiktionnaire 的釋義、詞源、同反義與衍生詞）：<a href="{CC_BYSA}">CC BY-SA 4.0</a>。可以自由分享、改作，但要標示出處並以相同授權釋出。</li>
<li>例句：Tatoeba 使用者，<a href="{CC_BY_FR}">CC BY 2.0 FR</a>（句子編號與作者見下表）。</li>
<li>單字發音：每個檔案的作者與授權見下表（Wikimedia Commons／Lingua Libre）；Azure 合成語音為 Microsoft Azure Speech 產生。例句發音為 Azure 合成語音。</li>
<li>中文詞義與部分例句翻譯：AI 生成（卡上標「AI」）。GIF 動畫：AI 生成。</li>
<li>本牌組與 France Éducation international 無關，非官方教材。</li></ul>
<h2>逐字出處</h2><table><tr><th>#</th><th>單字</th><th>詞性</th><th>單字發音</th><th>Wiktionnaire</th><th>例句（Tatoeba）</th></tr>
{''.join(rows)}</table>"""


def write_apkg(path: Path, notes: list[dict], manifest: dict, now: int, desc: str, media: dict[str, Path]) -> dict:
    qfmt = (NOTETYPE_DIR / "front.html").read_text(encoding="utf-8")
    afmt = (NOTETYPE_DIR / "back.html").read_text(encoding="utf-8")
    css = (NOTETYPE_DIR / "style.css").read_text(encoding="utf-8")
    th = hashlib.sha1("\x1f".join([qfmt, afmt, css] + FIELDS).encode("utf-8")).hexdigest()
    model_mod = manifest.get("model_mod") if manifest.get("template_hash") == th else now
    model = {str(MID): {'id': MID, 'name': MODEL_NAME, 'type': 0, 'mod': model_mod, 'usn': -1, 'sortf': 0, 'did': DID,
                        'flds': [{'name': f, 'ord': i, 'sticky': False, 'rtl': False, 'font': 'Arial', 'size': 20, 'media': []}
                                 for i, f in enumerate(FIELDS)],
                        'tmpls': [{'name': '法文 → 中文', 'ord': 0, 'qfmt': qfmt, 'afmt': afmt, 'bqfmt': '', 'bafmt': '', 'did': None}],
                        'css': css, 'latexPre': '', 'latexPost': '', 'latexsvg': False, 'req': [[0, 'any', [0]]],
                        'tags': [], 'vers': []}}

    def deck(i, name, d=''):
        return {'id': i, 'name': name, 'mod': now, 'usn': -1, 'lrnToday': [0, 0], 'revToday': [0, 0], 'newToday': [0, 0],
                'timeToday': [0, 0], 'collapsed': False, 'browserCollapsed': False, 'desc': d, 'dyn': 0, 'conf': 1,
                'extendNew': 0, 'extendRev': 0}
    dconf = {'1': {'id': 1, 'name': 'Default', 'mod': 0, 'usn': 0, 'maxTaken': 60, 'autoplay': True, 'timer': 0, 'replayq': True,
                   'new': {'delays': [1, 10], 'ints': [1, 4, 7], 'initialFactor': 2500, 'order': 1, 'perDay': 20, 'bury': False},
                   'rev': {'perDay': 200, 'ease4': 1.3, 'ivlFct': 1, 'maxIvl': 36500, 'bury': False, 'hardFactor': 1.2},
                   'lapse': {'delays': [10], 'mult': 0, 'minInt': 1, 'leechFails': 8, 'leechAction': 1}, 'dyn': False}}
    prev_notes = manifest.get("notes") or {}
    used_ids = {n.get("nid") for n in prev_notes.values()}
    out_notes = {}
    with tempfile.TemporaryDirectory() as tmp:
        col = Path(tmp) / "collection.anki2"
        c = sqlite3.connect(col)
        c.executescript("""
CREATE TABLE col(id integer primary key,crt integer,mod integer,scm integer,ver integer,dty integer,usn integer,ls integer,conf text,models text,decks text,dconf text,tags text);
CREATE TABLE notes(id integer primary key,guid text,mid integer,mod integer,usn integer,tags text,flds text,sfld integer,csum integer,flags integer,data text);
CREATE TABLE cards(id integer primary key,nid integer,did integer,ord integer,mod integer,usn integer,type integer,queue integer,due integer,ivl integer,factor integer,reps integer,lapses integer,left integer,odue integer,odid integer,flags integer,data text);
CREATE TABLE revlog(id integer primary key,cid integer,usn integer,ease integer,ivl integer,lastIvl integer,factor integer,time integer,type integer);
CREATE TABLE graves(usn integer,oid integer,type integer);
""")
        c.execute('insert into col values(1,?,?,?,11,0,0,0,?,?,?,?,?)', (
            now, now * 1000, now * 1000, '{}', json.dumps(model),
            json.dumps({'1': deck(1, 'Default'), str(DID): deck(DID, DECK_NAME, desc)}), json.dumps(dconf), '{}'))
        next_id = now * 1000
        for i, n in enumerate(notes):
            v = n["values"]
            h = content_hash(v)
            prev = prev_notes.get(n["guid"])
            mod = keep_mod(prev, h, now)
            if prev and prev.get("nid"):
                nid = prev["nid"]
            else:
                while next_id in used_ids:
                    next_id += 1
                nid = next_id
                used_ids.add(nid)
            cid = nid + 1
            flds = '\x1f'.join(v[f] for f in FIELDS)
            sfld = re.sub('<[^>]+>', '', v['Word'])
            csum = int(hashlib.sha1(sfld.encode('utf-8')).hexdigest()[:8], 16)
            tags = ' french-zh %s %s ' % (n['level'] or 'nolevel', n['pos'])
            c.execute('insert into notes values(?,?,?,?,-1,?,?,?,?,0,"")', (nid, n["guid"], MID, mod, tags, flds, sfld, csum))
            c.execute('insert into cards values(?,?,?,0,?,-1,0,0,?,0,0,0,0,0,0,0,0,"")', (cid, nid, DID, mod, int(v['Rank'])))
            out_notes[n["guid"]] = {"lemma": n["lemma"], "pos": n["pos"], "sense": n["sense"], "hash": h, "mod": mod,
                                    "nid": nid, "status": "same" if prev and prev.get("hash") == h else ("changed" if prev else "new")}
        c.commit()
        c.close()
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp_out = path.with_suffix('.apkg.tmp')
        with zipfile.ZipFile(tmp_out, 'w', zipfile.ZIP_DEFLATED) as z:
            z.write(col, 'collection.anki2')
            mm = {}
            for i, (name, p) in enumerate(sorted(media.items())):
                if isinstance(p, Path):
                    z.write(p, str(i), compress_type=zipfile.ZIP_STORED)
                else:
                    z.writestr(str(i), p)
                mm[str(i)] = name
            z.writestr('media', json.dumps(mm))
        os.replace(tmp_out, path)
    return {"template_hash": th, "model_mod": model_mod, "notes": out_notes}


def changelog(prev: dict, new: dict, notes: list[dict], version_hint: str) -> str:
    st = Counter(x["status"] for x in new["notes"].values())
    removed = [g for g in (prev.get("notes") or {}) if g not in new["notes"]]
    byg = {n["guid"]: n["lemma"] for n in notes}
    added = [byg[g] for g, x in new["notes"].items() if x["status"] == "new"]
    changed = [byg[g] for g, x in new["notes"].items() if x["status"] == "changed"]
    s = f"{version_hint}：本版共 {len(new['notes'])} 字。"
    if not prev.get("notes"):
        s += f"第一版，收錄 {len(added)} 字（例如 {'、'.join(added[:8])}）。"
    else:
        s += f"本月新增 {st['new']} 字" + (f"（{'、'.join(added[:8])}{'…' if len(added) > 8 else ''}）" if added else "")
        s += f"，修正 {st['changed']} 字" + (f"（{'、'.join(changed[:8])}{'…' if len(changed) > 8 else ''}）" if changed else "")
        s += f"，其餘 {st['same']} 字沒有變動。"
        if removed:
            s += f"移除 {len(removed)} 張筆記。"
    s += "重新匯入時選「更新筆記」，學習進度不會不見。"
    return "# CHANGELOG\n\n" + s + "\n"


def load_zh_content(path: Path) -> dict:
    """{(lemma, pos): entry} from card #1649's file; {} when it is missing or unreadable (DB Chinese is used)."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    words = data.get("words") if isinstance(data, dict) else data
    return {(w.get("lemma"), w.get("pos")): w for w in words or [] if isinstance(w, dict) and w.get("lemma")}


def fill_report(notes: list[dict]) -> dict:
    n = len(notes) or 1
    out = {f: round(100 * sum(bool(x["values"][f]) for x in notes) / n, 1) for f in FIELDS}
    verbs = [x for x in notes if x["pos"] == "verb"]
    if verbs:
        out["Conjugation (verbs only)"] = round(100 * sum(bool(x["values"]["Conjugation"]) for x in verbs) / len(verbs), 1)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(OUT_DEFAULT))
    ap.add_argument("--level", default="A1", help="CEFR levels, comma separated (A1,A2)")
    ap.add_argument("--limit", type=int, default=100)
    ap.add_argument("--words", help="comma-separated lemmas instead of the level list")
    ap.add_argument("--zh-content", help="card #1649 Chinese content JSON (default <out>/card1649_zh_content.json if present)")
    ap.add_argument("--sample", type=int, help="also write the first N notes as a free trial deck to <out>/sample/")
    ap.add_argument("--version", default=time.strftime("v%Y.%m"), help="label for CHANGELOG.md")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    mpath = out / "manifest.json"
    manifest = json.loads(mpath.read_text(encoding="utf-8")) if mpath.exists() else {}

    from app import db
    notes = []
    with db.session_scope() as s:
        b = Builder(s, load_zh_content(Path(args.zh_content) if args.zh_content else out / "card1649_zh_content.json"))
        for lemma, level in word_list(args.level, args.limit, args.words.split(",") if args.words else None):
            if len(notes) >= (len(args.words.split(",")) if args.words else args.limit):
                break
            n = b.build_note(lemma, level, len(notes) + 1)
            if n is None:
                b.stats['skipped_no_data'] += 1
                continue
            if any(x["guid"] == n["guid"] for x in notes):
                continue
            notes.append(n)
            if len(notes) % 20 == 0:
                print(f"  {len(notes)} notes …", flush=True)

    # licence check over every media file that goes in: 0 unclear allowed
    bad = [k for k, lic in b.media_lic.items() if not audio_license_ok({"license": lic, "speaker": "x"})]
    if bad:
        print(f"STOP: {len(bad)} media files without a clear licence, e.g. {bad[:3]}")
        return 2
    now = int(time.time())
    built = time.strftime("%Y-%m-%d %H:%M")
    cred = credits_html(b.credits, built)
    (out / "credits.html").write_text(cred, encoding="utf-8")
    media = dict(b.media)
    media["_credits.html"] = cred.encode("utf-8")
    new_manifest = write_apkg(out / APKG_NAME, notes, manifest, now, DESC, media)
    (out / "CHANGELOG.md").write_text(changelog(manifest, new_manifest, notes, args.version), encoding="utf-8")
    new_manifest.update(built=built, version=args.version, count=len(notes))
    # GUIDs once built stay listed so a later build can see which disappeared
    new_manifest["retired"] = sorted(set(manifest.get("retired") or []) | {g for g in (manifest.get("notes") or {}) if g not in new_manifest["notes"]})
    mpath.write_text(json.dumps(new_manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    report = {"notes": len(notes), "media": len(media), "mb": round((out / APKG_NAME).stat().st_size / 1e6, 2),
              "unclear_media_in_deck": len(bad), "skipped": dict(b.unclear), "stats": dict(b.stats),
              "fill_pct": fill_report(notes),
              "status": dict(Counter(x["status"] for x in new_manifest["notes"].values()))}
    if args.sample:
        sm = notes[:args.sample]
        keep = {k for n in sm for k in re.findall(r'frzh_[0-9a-f]{16}\.\w+', ''.join(n["values"].values()))}
        smedia = {k: v for k, v in media.items() if k in keep or k == "_credits.html"}
        sample_desc = DESC + f"<br><b>免費試用版：前 {len(sm)} 字。</b>訂閱後匯入完整版，進度會接上。"
        sdir = out / "sample"
        write_apkg(sdir / f"french_zh_sample{len(sm)}.apkg", sm, manifest | {"notes": new_manifest["notes"],
                   "template_hash": new_manifest["template_hash"], "model_mod": new_manifest["model_mod"]}, now, sample_desc, smedia)
        report["sample"] = {"notes": len(sm), "media": len(smedia),
                            "mb": round((sdir / f"french_zh_sample{len(sm)}.apkg").stat().st_size / 1e6, 2)}
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
