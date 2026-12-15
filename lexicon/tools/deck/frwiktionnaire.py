"""French Wiktionnaire pages for the deck (card #1646): definitions, etymology, synonyms / antonyms /
derived words of one part of speech. Ported from the Anki side session's build_french_deck.py.

Pages are cached gzipped in lexicon/raw-data/frwiktionnaire_html/ with their revision id (credits link
to that revision). Every request waits its turn in the machine-wide wikimedia_gate (1 req/s).
"""
from __future__ import annotations

import gzip
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from lxml import html as LH

LEXICON = Path(__file__).resolve().parents[2]
CACHE = LEXICON / "raw-data" / "frwiktionnaire_html"
sys.path.insert(0, str(LEXICON / "backend"))

UA = "EnglishCardBot/1.0 (card1646 deck credits; fr.wiktionary read-only)"
API = "https://fr.wiktionary.org/w/api.php?action=parse&prop=text|revid&format=json&formatversion=2&disableeditsection=1&redirects=1&page="

HEAD = {'noun': ('Nom_commun',), 'verb': ('Verbe',), 'adj': ('Adjectif',), 'adv': ('Adverbe',), 'pron': ('Pronom',),
        'prep': ('Préposition',), 'det': ('Article', 'Déterminant', 'Adjectif_possessif', 'Adjectif_démonstratif', 'Adjectif_indéfini'),
        'conj': ('Conjonction',), 'num': ('Adjectif_numéral', 'Numéral'), 'intj': ('Interjection',),
        'particle': ('Adverbe', 'Particule')}
OTHER = ('Particule', 'Locution', 'Nom_propre')
BOILERPLATE = (' Si vous la connaissez, vous pouvez l’ajouter en cliquant ici.',)


def _file(word: str) -> Path:
    safe = re.sub(r'[^\w\-]', lambda m: '%%%02X' % ord(m.group()) if ord(m.group()) < 256 else '_%x' % ord(m.group()), word)
    return CACHE / f"{safe}.json.gz"


def fetch(word: str, refresh: bool = False) -> dict | None:
    """{'title', 'revid', 'html'} from the cache or the API; None when the page does not exist
    or Wikimedia stayed unreachable (the caller marks the fields '—')."""
    p = _file(word)
    if p.exists() and not refresh:
        return json.loads(gzip.decompress(p.read_bytes()).decode("utf-8"))
    from app import wikimedia_gate as gate
    req = urllib.request.Request(API + urllib.parse.quote(word), headers={"User-Agent": UA})
    for _ in range(4):
        gate.wait_turn()
        try:
            data = json.load(urllib.request.urlopen(req, timeout=30))
        except urllib.error.HTTPError as e:
            if e.code in (429, 503):
                gate.penalize(e.headers.get("Retry-After"))
            continue
        except Exception:
            continue
        gate.succeeded()
        if "error" in data:  # missingtitle
            page = {"title": word, "revid": None, "html": ""}
        else:
            page = {"title": data["parse"]["title"], "revid": data["parse"]["revid"], "html": data["parse"]["text"]}
        CACHE.mkdir(parents=True, exist_ok=True)
        p.write_bytes(gzip.compress(json.dumps(page, ensure_ascii=False).encode("utf-8")))
        return page
    return None


def page_url(page: dict) -> str:
    t = urllib.parse.quote(page["title"].replace(" ", "_"))
    return (f"https://fr.wiktionary.org/w/index.php?title={t}&oldid={page['revid']}" if page.get("revid")
            else f"https://fr.wiktionary.org/wiki/{t}")


def history_url(page: dict) -> str:
    return "https://fr.wiktionary.org/w/index.php?action=history&title=" + urllib.parse.quote(page["title"].replace(" ", "_"))


def _text_of(el):
    el = LH.fromstring(LH.tostring(el, with_tail=False))
    for bad in el.xpath('.//ul|.//ol|.//dl|.//style|.//sup[contains(@class,"reference")]|.//figure|.//table'
                        '|.//*[contains(@style,"display:none")]|.//span[contains(@class,"ébauche")]'):
        bad.drop_tree()
    t = ' '.join(el.text_content().split())
    return re.sub(r'\s*\((?:Siècle|Date) à préciser\)\s*', ' ', t).strip()


def parse(raw: str, pos: str) -> dict:
    """{'defs': [...], 'ety': str, 'syn': [...], 'ant': [...], 'der': [...]} for the French section,
    part of speech `pos` (falls back to Particule / Locution / Nom propre)."""
    out = {"defs": [], "ety": "", "syn": [], "ant": [], "der": []}
    if not raw:
        return out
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
        rk = next((k for k in ('Synonymes', 'Antonymes', 'Dérivés') if sec.startswith(k) and not sec.startswith('Dérivés_dans')), None)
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
            defs = [re.sub(r'\s*\[(?:note )?\d+\]', '', _text_of(li)).strip() for li in el.xpath('./li')]
            if any(defs):
                ols[sec] = [d for d in defs if d]
    key = next((k for pre in (HEAD.get(pos, ()), OTHER) for k in ols if k.startswith(pre)), None)
    e = ' '.join(ety)
    for b in BOILERPLATE:
        e = e.replace(b, '')
    out.update(defs=ols.get(key, []), ety=e.strip(),
               syn=rel.get((key, 'Synonymes'), []), ant=rel.get((key, 'Antonymes'), []), der=rel.get((key, 'Dérivés'), []))
    return out
