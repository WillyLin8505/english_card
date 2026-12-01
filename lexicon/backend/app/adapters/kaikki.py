"""Kaikki／Wiktionary: machine-readable JSONL extracted by wiktextract.

Per-headword JSONL from kaikki.org (the same records as the bulk dump;
never HTML). Each headword's record set is cached in raw-data/cache/kaikki/
and every fetch is listed in the source's snapshot.
"""

from __future__ import annotations

import re
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

from .. import fr_conj, catalog, config, kaikki_index
from .. import morph_data as md
from ..morphology import (Evidence, Part, _prefix_meaning, expand, normalize_affix_args,
                          parts_from_affix_template,
                          template_gloss, zipf as en_zipf)
from ..text import fold, normalize_lemma, opencc, sense_key, example_key, tokens
from . import http
from .base import (Candidate, Context, SourceAdapter, by_frequency, form_bases, is_form_sense,
                   zipf)

DICT_NAME = {"en": "English", "fr": "French", "zh-TW": "Chinese"}
LANG_CODE = {"en": "en", "fr": "fr", "zh-TW": "zh"}

POS = {"noun": "noun", "verb": "verb", "adj": "adj", "adv": "adv", "prep": "prep",
       "pron": "pron", "num": "num", "intj": "intj", "conj": "conj", "det": "det",
       "article": "det", "phrase": "phrase", "prep_phrase": "phrase", "proverb": "phrase",
       "name": "name"}
LOW_TAGS = {"obsolete", "archaic", "rare", "dialectal", "nonstandard", "misspelling",
            "alternative", "dated", "pronunciation-spelling", "eye-dialect"}
FORM_SKIP = {"table-tags", "inflection-template", "class", "romanization", "auxiliary"}
ACCENTS = {"General-American": "US", "US": "US", "American": "US",
           "Received-Pronunciation": "UK", "UK": "UK", "British": "UK",
           "Australia": "AU", "General-Australian": "AU", "Canada": "CA", "Canadian": "CA",
           "Paris": "FR", "Europe": "FR", "Quebec": "CA"}
LABEL_TAGS = {"informal", "formal", "slang", "colloquial", "vulgar", "offensive", "derogatory",
              "humorous", "literary", "figuratively", "idiomatic", "countable", "uncountable",
              "transitive", "intransitive", "British", "US", "Australia", "Canada", "archaic",
              "dated", "rare", "obsolete", "technical", "euphemistic", "childish", "poetic"}
REGISTER_SLANG = {"slang", "vulgar", "offensive", "derogatory", "nonstandard",
                  "eye-dialect", "pronunciation-spelling"}
REGISTER_SPOKEN = {"informal", "colloquial", "conversational", "childish"}
REGISTER_WRITTEN = {"formal", "literary", "poetic", "technical", "academic"}
REGISTER_LABELS = {"neutral": "中性／通用", "written": "書面語", "spoken": "口語", "slang": "俚語"}
AFFIX_TEMPLATES = {"affix", "af", "prefix", "pre", "suffix", "suf", "compound", "com",
                   "confix", "con", "surf", "blend"}
ORIGIN_TEMPLATES = {"inh", "inh+", "der", "der+", "bor", "bor+", "lbor", "slbor", "uder"}
LANG_NAMES = {"ang": "Old English", "enm": "Middle English", "fro": "Old French",
              "frm": "Middle French", "xno": "Anglo-Norman", "la": "Latin", "LL.": "Late Latin",
              "ML.": "Medieval Latin", "grc": "Ancient Greek", "non": "Old Norse",
              "gem-pro": "Proto-Germanic", "gmw-pro": "Proto-West Germanic",
              "ine-pro": "Proto-Indo-European", "fr": "French", "it": "Italian",
              "es": "Spanish", "pt": "Portuguese", "de": "German", "nl": "Dutch", "dum": "Middle Dutch",
              "ar": "Arabic", "fa": "Persian", "hi": "Hindi", "sa": "Sanskrit", "ja": "Japanese",
              "zh": "Chinese", "cmn": "Mandarin", "yue": "Cantonese", "ga": "Irish",
              "cy": "Welsh", "gd": "Scottish Gaelic", "sv": "Swedish", "da": "Danish",
              "no": "Norwegian", "is": "Icelandic", "ru": "Russian", "tr": "Turkish",
              "he": "Hebrew", "ota": "Ottoman Turkish", "nah": "Nahuatl", "en": "English",
              "osx": "Old Saxon", "goh": "Old High German", "gmh": "Middle High German",
              "VL.": "Vulgar Latin", "itc-pro": "Proto-Italic", "frk": "Frankish"}

# IPA → ARPAbet for General American transcriptions (Kaikki has no ARPAbet).
IPA_ARPA = [("aɪ", "AY"), ("aʊ", "AW"), ("eɪ", "EY"), ("oʊ", "OW"), ("ɔɪ", "OY"), ("tʃ", "CH"),
            ("dʒ", "JH"), ("ɝ", "ER"), ("ɚ", "ER"), ("ɑ", "AA"), ("æ", "AE"), ("ɔ", "AO"),
            ("ɛ", "EH"), ("ɪ", "IH"), ("i", "IY"), ("ʊ", "UH"), ("u", "UW"), ("ʌ", "AH"),
            ("ə", "AH"), ("b", "B"), ("d", "D"), ("ð", "DH"), ("f", "F"), ("ɡ", "G"), ("g", "G"),
            ("h", "HH"), ("k", "K"), ("l", "L"), ("m", "M"), ("n", "N"), ("ŋ", "NG"), ("p", "P"),
            ("ɹ", "R"), ("r", "R"), ("s", "S"), ("ʃ", "SH"), ("t", "T"), ("θ", "TH"), ("v", "V"),
            ("w", "W"), ("j", "Y"), ("z", "Z"), ("ʒ", "ZH")]
VOWEL_ARPA = {"AY", "AW", "EY", "OW", "OY", "ER", "AA", "AE", "AO", "EH", "IH", "IY", "UH", "UW",
              "AH"}


def ipa_to_arpabet(ipa: str) -> str | None:
    s = ipa.strip("/").replace("ː", "").replace(".", "").replace("ɾ", "t").replace("ɫ", "l")
    s = s.replace("l̩", "əl").replace("n̩", "ən").replace("ɚ", "ɚ")
    out, stress = [], "0"
    i = 0
    while i < len(s):
        ch = s[i]
        if ch in "ˈˌ":
            stress = "1" if ch == "ˈ" else "2"
            i += 1
            continue
        if ch in " ()‿͡":
            i += 1
            continue
        for sym, arpa in IPA_ARPA:
            if s.startswith(sym, i):
                if arpa in VOWEL_ARPA:
                    out.append(arpa + stress)
                    stress = "0"
                else:
                    out.append(arpa)
                i += len(sym)
                break
        else:
            return None
    vowels = [k for k, p in enumerate(out) if p[-1].isdigit()]
    if len(vowels) == 1:
        out[vowels[0]] = out[vowels[0]][:-1] + "1"
    return " ".join(out) or None


def _pos(e: dict) -> str | None:
    # 問題回報 #1720: French particles (ne 「not」, the negation) were dropped
    # because POS has no particle key. English particles stay out (not in scope).
    if e.get("pos") == "particle" and e.get("lang_code") == "fr":
        return "particle"
    return POS.get(e.get("pos", ""))


_ETY_REF = re.compile(r"\s*\(etymology \d+(?:\.\d+)?(?P<rest>(?:,[^()]*)?)\)", re.I)


def strip_etymology_ref(text: str) -> str:
    """Wiktionary cross-reference notes ("(etymology 1, noun sense 3)",
    "(etymology 1, time unit, all same senses)") are editor markup, not part of
    the definition (card #1232). Keep a meaningful middle part: "(time unit)"."""
    def sub(m):
        parts = [p.strip() for p in m.group("rest").split(",") if p.strip()]
        parts = [p for p in parts if not re.fullmatch(r"(?:\w+ )?sense [\d.]+|all same senses", p)]
        return f" ({', '.join(parts)})" if parts else ""
    return _ETY_REF.sub(sub, text).strip()


def _gloss(s: dict) -> str:
    return strip_etymology_ref((s.get("glosses") or s.get("raw_glosses") or [""])[-1].strip())


RARE_FORM_TAGS = {"dialectal", "obsolete", "archaic", "rare", "nonstandard", "eye-dialect",
                  "pronunciation-spelling", "misspelling", "nonce-word"}


def _is_form_of(s: dict) -> bool:
    """Another word's inflection / spelling, or bound to one phrase — by
    Kaikki's metadata or, when a French sense lacks it, by the gloss
    (aimez 「second-person plural … of aimer」, 問題回報 #504)."""
    return is_form_sense(s)


CONJUGATION_TAGS = {"infinitive", "indicative", "subjunctive", "imperative", "conditional",
                    "first-person", "second-person", "third-person"}


def _own_forms(e: dict) -> list[dict]:
    """The entry's own conjugation (a real verb always has one). A participle's
    agreement forms (accusé: accusée, accusés) are not a conjugation."""
    return [fo for fo in e.get("forms", [])
            if set(fo.get("tags", [])) & CONJUGATION_TAGS
            and not (set(fo.get("tags", [])) & FORM_SKIP)]


def _form_entry_bases(e: dict, word: str) -> list[str]:
    """The words whose inflection table this entry shares: a headword that is
    only a form (grated, aimez) — or a verb entry with a form-of sense and no
    conjugation of its own (permettant 「allowing」 is still permettre's
    participle, doutes douter's; ought keeps nothing: its 「past of owe」 is
    obsolete). Empty for a word with its own table or a dialect / old form
    (book as the Northern English past of bake, 問題回報 #504)."""
    senses = e.get("senses", [])
    if not senses:
        return []
    rare = all(RARE_FORM_TAGS & set(s.get("tags", [])) for s in senses)
    if rare:
        return []
    of = [b for s in senses for b in form_bases(s) if b and b.lower() != word.lower()]
    if not of:
        return []
    if all(_is_form_of(s) for s in senses):
        return list(dict.fromkeys(of))
    if _pos(e) == "verb" and not _own_forms(e):
        live = [b for s in senses if not (RARE_FORM_TAGS & set(s.get("tags", [])))
                for b in form_bases(s) if b and b.lower() != word.lower()]
        return list(dict.fromkeys(live))
    return []


# Form-only parts of speech the owner keeps as an entry of their own, with the
# gloss shown instead of 「feminine of le」 (問題回報 #1516 A, 卡 #993): a
# learner looking up la / une must find the article, not only 「the note A」 /
# 「front page」. lang_code → word → part of speech → gloss.
KEPT_FORM_POS = {"fr": {
    "la": {"det": "the (feminine singular definite article)"},
    "une": {"det": "a, an (feminine singular indefinite article)"}}}


def kept_form_pos(entries) -> dict[str, str]:
    e0 = entries[0] if entries else {}
    return KEPT_FORM_POS.get(e0.get("lang_code") or "", {}).get(e0.get("word") or "", {})


def inflection_only_pos(entries) -> set[str]:
    """Parts of speech that are only another word's form (lying the verb:
    lie's participle) while the word means something of its own elsewhere
    (lying 說謊的). They get no entry: the app finds lie through its forms
    (問題回報 #51). Empty when every part of speech is a form (runs: the
    whole word is run's, see adapters.base.inflection_bases). KEPT_FORM_POS
    are never dropped."""
    real, form, kept = set(), set(), set(kept_form_pos(entries))
    for e in entries:
        p = _pos(e)
        if not p or p == "name":
            continue
        if any(_gloss(s) and not _is_form_of(s) for s in e.get("senses", [])):
            real.add(p)
        else:
            form.add(p)
    return form - real - kept if real else set()


OUT_OF_USE_TAGS = {"obsolete", "archaic"}

# Out-of-use parts of speech the owner keeps (問題回報 #514 A, 卡 #504): they
# have pictures, another source (OEWN) lists them, or dropping them moved
# examples to the wrong entry (mine). lang_code → word → parts of speech.
KEPT_OUT_OF_USE = {"en": {
    "amiss": {"noun"}, "arise": {"noun"}, "bestow": {"noun"}, "cheap": {"noun", "verb"},
    "communicate": {"adj"}, "confuse": {"adj"}, "controversial": {"noun"},
    "disparage": {"noun"}, "efficient": {"noun"}, "fade": {"adj"}, "integrate": {"adj"},
    "necessary": {"noun"}, "outlandish": {"noun"}, "quaint": {"noun"}, "settle": {"noun"},
    "state": {"adj"}, "sudden": {"noun"},
    "consist": {"verb"}, "nothing": {"adv"}, "opponent": {"adj"}, "plain": {"verb"},
    "powerful": {"adv"}, "mine": {"det"}}}


def out_of_use_pos(entries) -> set[str]:
    """Parts of speech whose every meaning is obsolete / archaic (consist the
    verb is current, consist the noun only 「(obsolete) consistence」) while
    another part of speech of the word is current. They get no entry: an old
    part of speech should not take a card (問題回報 #512). Empty when no part
    of speech has a current meaning (the word keeps what it has)."""
    real, current, old = set(), set(), set()
    for e in entries:
        p = _pos(e)
        if not p or p == "name":
            continue
        for s in e.get("senses", []):
            if not _gloss(s):
                continue
            if OUT_OF_USE_TAGS & set(s.get("tags", [])):
                old.add(p)
            else:
                current.add(p)  # a current form (dried: past of dry) is #51's case
                if not _is_form_of(s):
                    real.add(p)
    if not real:
        return set()
    e0 = entries[0] if entries else {}
    kept = KEPT_OUT_OF_USE.get(e0.get("lang_code") or "", {}).get(e0.get("word") or "", set())
    return old - current - kept


def dropped_pos(entries) -> set[str]:
    """Parts of speech the adapter imports nothing for: another word's form
    (問題回報 #51) or out of use beside a current one (#512)."""
    return inflection_only_pos(entries) | out_of_use_pos(entries)


NOT_AGREEMENT_TAGS = {"alt-of", "alternative", "abbreviation", "dialectal", "misspelling",
                      "obsolete", "archaic"}


def agreement_form_pos(entries) -> set[str]:
    """Determiner / adjective uses dropped as another word's gender or number
    form while the headword keeps a homograph (卡 #993, 問題回報 #1514): la
    the article is 「feminine of le」 beside la the note A, une 「feminine of
    un」 beside la une, fine 「feminine of fin」 beside the noun fine. A
    sentence showing that use belongs to le / un / fin, not to the homograph.
    Not a dialect spelling (maire 「alternative form of maigre」)."""
    out = set()
    for p in inflection_only_pos(entries) & {"det", "adj", "verb"}:
        senses = [s for e in entries if _pos(e) == p for s in e.get("senses", []) if _gloss(s)]
        if senses and all(form_bases(s) and not (NOT_AGREEMENT_TAGS & set(s.get("tags", [])))
                          for s in senses):
            out.add(p)
    return out


def fr_agreement_form_pos(word: str) -> frozenset[str]:
    """agreement_form_pos of a French headword from the local index (no
    network; empty without the index)."""
    w = normalize_lemma(word, "fr")
    entries = [e for e in kaikki_index.lookup("fr", w) or []
               if e.get("lang_code") == "fr" and normalize_lemma(e.get("word", ""), "fr") == w]
    return frozenset(agreement_form_pos(entries))


# Recording file names say the accent when the tags don't
# (en-uk-London-bottle.ogg, EN-AU ck1 bench.ogg, en-us-bird.ogg).
FILE_ACCENTS = {"uk": "UK", "gb": "UK", "us": "US", "au": "AU", "ca": "CA", "nz": "NZ",
                "ie": "IE", "in": "IN", "za": "ZA"}


FR_FILE_ACCENTS = {"ca": "CA", "be": "BE", "ch": "CH", "fr": "FR"}


def file_accent(name: str | None) -> list[str]:
    m = re.match(r"(?i)en[-_ ]([a-z]{2})[-_ ]", name or "")
    a = FILE_ACCENTS.get(m.group(1).lower()) if m else None
    if not a:
        # French recordings (card #325): Fr-Paris--chat.ogg, Fr-ca-chat.ogg,
        # LL-Q150 (fra)-Lyokoï-chat.wav (speaker named, accent not: "other").
        fm = re.match(r"(?i)fr[-_ ](paris|[a-z]{2})[-_ ]", name or "")
        if fm:
            a = "FR" if fm.group(1).lower() == "paris" else FR_FILE_ACCENTS.get(fm.group(1).lower())
    return [a] if a else []


def audio_slot(accent: list[str]) -> str:
    """The pronunciation slot a recording fills: UK, US, another accent, or
    "other" when nobody said (Lingua Libre speakers)."""
    for a in ("UK", "US"):
        if a in accent:
            return a
    return accent[0] if accent else "other"


def _accents(tags) -> list[str]:
    out = []
    for t in tags or []:
        a = ACCENTS.get(t)
        if a and a not in out:
            out.append(a)
    return out


FR_GENDER_HEAD = {"m": "m", "f": "f", "mf": "m/f", "m-p": "m", "f-p": "f", "mf-p": "m/f",
                  "mfbysense": "m/f"}


def fr_gender(noun_entries) -> str | None:
    """The noun's gender (card #367): the Wiktionary head template first
    (fr-noun 「m」「f」「mf」), else the sense tags. 'm/f' = epicene.
    Homographs of both genders (livre m 'book' / f 'pound') take the first,
    main entry's (card #429). Plural-only nouns (tag plural-only) get 'pl'."""
    head, tags = [], set()
    for e in noun_entries:
        for h in e.get("head_templates", []):
            g = FR_GENDER_HEAD.get((h.get("args") or {}).get("1", ""))
            if g:
                head.append(g)
        for s in e.get("senses", []):
            tags |= set(s.get("tags", []))
        tags |= set(e.get("tags", []))
    if head:
        return head[0]
    if "epicene" in tags or {"masculine", "feminine"} <= tags:
        return "m/f"
    if "masculine" in tags:
        return "m"
    if "feminine" in tags:
        return "f"
    if "plural-only" in tags:
        return "pl"
    return None


FR_ELIDED = re.compile(r"^(?:[mtsl]['’]|(?:me|te|se|nous|vous)\s)", re.I)


def _fr_has_plain_forms(entry, owner):
    """True when the entry lists any person form (parle, acquiers) without a clitic pronoun
    (acquérir: acquiers). False = its table is only pronoun forms (card #1336)."""
    for fo in entry.get("forms", []):
        form = (fo.get("form") or "").strip()
        if (form and form != owner and not form.startswith("-") and not FR_ELIDED.match(form)
                and " " not in form and "-" not in form
                and {"first-person", "second-person", "third-person"} & set(fo.get("tags", []))):
            return True
    return False


FR_PERSON_TAGS = (("first-person", "1"), ("second-person", "2"), ("third-person", "3"))
# Letters no French spelling has: Wiktionary's table sometimes carries an IPA
# transcription as a form (parler: «paʁl» tagged first-person singular, card #1219).
FR_NOT_SPELLING = re.compile(r"[ʁɛɔɑəɲŋʃʒɥʔˈˌ.ɡ/\[\]]|[0-9]")


def fr_person(tags: set[str]) -> str | None:
    person = next((n for p, n in FR_PERSON_TAGS if p in tags), None)
    number = "s" if "singular" in tags else "p" if "plural" in tags else None
    return f"{person}{number}" if person and number else None


def fr_tense(tags: set[str]) -> str | None:
    """The field's tense name for a simple-tense form of a French verb (card #1219);
    compound tenses («avoir + past participle») are skipped by the caller."""
    if "imperative" in tags:
        return "imperative"
    if "subjunctive" in tags:
        # present subjunctive only; the imperfect (que je parlasse) is literary
        return "subjunctive" if "present" in tags and "imperfect" not in tags else None
    if "conditional" in tags:
        return None if "perfect" in tags else "conditional"
    if "indicative" not in tags:
        return None
    if "imperfect" in tags:
        return "imperfect"
    if "future" in tags:
        return None if "perfect" in tags else "future"
    if {"historic", "past"} <= tags and "anterior" not in tags:
        return "passe_simple"
    if "present" in tags and "perfect" not in tags:
        return "present"
    return None


def fr_spelling_ok(form: str) -> bool:
    return bool(form) and not FR_NOT_SPELLING.search(form)


def fr_auxiliaries(verb_entries) -> list[str]:
    """avoir / être for the compound tenses, from the conjugation table's
    «être + past participle» infinitive (card #429). Both for passer, monter."""
    out = []
    for e in verb_entries:
        for fo in e.get("forms", []):
            tags = set(fo.get("tags", []))
            m = re.match(r"(avoir|être)\s*\+", fo.get("form") or "")
            if m and {"infinitive", "multiword-construction"} <= tags and m[1] not in out:
                out.append(m[1])
    return out


def degree_form_implausible(lemma: str, form: str) -> bool:
    """A -er / -est form that English does not use (card #463, issue #455): comfortabler,
    wonderfuller, absolutest. Words of 3+ syllables take more / most, so their -er/-est forms
    tagged "comparative" by Wiktionary are junk. Vowel groups count the syllables (trailing
    silent e dropped); -ly words keep theirs (likelier, lovelier)."""
    if " " in form or not form.endswith(("er", "est")) or lemma.endswith("ly"):
        return False
    if lemma.lower() in ("unique",):  # absolute adjective: no degrees (2 syllables, so not counted)
        return True
    syllables = len(re.findall(r"[aeiouy]+", lemma.lower()))
    if lemma.endswith("e") and not lemma.endswith("le") and syllables > 1:
        syllables -= 1
    return syllables >= 3


# Card #465 (issue #459): reviewed exceptions to degree_entry_unused / degree_pos_minor.
# orange (#472): the colour adjective is real although the noun has 7× the senses.
DEGREE_KEEP = {"common", "opaque", "base", "brief", "pink", "choice", "minute", "fancy",
               "fit", "trim", "rad", "remote", "orange"}
DEGREE_DROP = {"awful", "male", "country", "dusk", "left", "lying", "trick", "well",
               "gold", "swear", "shadow"}


def _degree_reviewed_keep(owner: str) -> bool:
    w = owner.lower()
    return bool(w.endswith("ly") and re.search(r"[aeiouy]", w[:-2])) or w in DEGREE_KEEP


def degree_pos_minor(owner: str, entry: dict, entries: list[dict]) -> bool:
    """True when the word is not really an adjective, so it gets no degree forms at all —
    not even more / most (card #472, issue #470: more tea, most tomato, more street):
    - every sense of the adjective entry is dialectal / obsolete (trig → trigger), or
    - the adjective is a minor sense of a noun / verb (≤ 1/4 of that POS's senses):
      tea 1 adj sense vs 8 noun senses, game → gamer, stick → sticker, fool → fooler.
    The reviewed DEGREE_KEEP words (fit, minute, orange…) keep theirs. The -ly exemption
    of degree_entry_unused is not applied: apply / supply are verbs with a stray adjective
    entry (more apply), while likely / early have adjective senses enough to pass."""
    if owner.lower() in DEGREE_KEEP:
        return False
    if entry.get("senses") and all(set(s.get("tags", [])) & RARE_FORM_TAGS
                                   for s in entry["senses"]):
        return True  # trig → trigger: every sense dialectal / obsolete
    senses: dict[str, int] = {}
    for e in entries:
        if e.get("pos") != "name":
            senses[e.get("pos")] = senses.get(e.get("pos"), 0) + len(e.get("senses", []))
    other = max((n for p, n in senses.items() if p != "adj"), default=0)
    return senses.get("adj", 0) * 4 <= other


def degree_entry_unused(owner: str, entry: dict, entries: list[dict]) -> bool:
    """True when this adjective entry's -er / -est forms are not real English (card #465,
    issue #459). Wiktionary tags them "comparative" anyway:
    - it lists more / most first (anxious: more anxious, anxiouser) — curiouser, okayer;
    - the entry is not comparable (head "-": perfect → perfecter, middle → middlest);
    - the adjective is a minor sense of a noun / verb (degree_pos_minor): game → gamer,
      stick → sticker, fool → fooler, mug → mugger, trig → trigger, fly → flier.
    -ly words keep theirs (likelier, card #463). Only one-word forms are meant; the
    more / most forms of a minor adjective go through degree_pos_minor (card #472)."""
    w = owner.lower()
    if _degree_reviewed_keep(w):
        return False
    if w in DEGREE_DROP:
        return True
    heads = [(h.get("args") or {}).get("1") for h in entry.get("head_templates", [])
             if h.get("name") in ("en-adj", "en-adjective")]
    heads = [h for h in heads if h]
    if "-" in heads or (heads and all(h.split(",")[0] == "more" for h in heads)):
        return True
    return degree_pos_minor(owner, entry, entries)


def form_field(pos: str, tags: set[str], target: str) -> str | None:
    if tags & LOW_TAGS or tags & FORM_SKIP:
        return None
    if target == "en":
        if pos == "verb":
            if {"participle", "past"} <= tags:
                return "verb_past_participle"
            if {"participle", "present"} <= tags:
                return "verb_present_participle"
            if {"third-person", "singular", "present"} <= tags:
                return "verb_third_person"
            if "past" in tags and "participle" not in tags:
                return "verb_past"
        if pos == "noun" and "plural" in tags and "possessive" not in tags:
            return "noun_plural"
        if pos == "adj":
            if "comparative" in tags:
                return "adj_comparative"
            if "superlative" in tags:
                return "adj_superlative"
    if target == "fr":
        if pos == "verb":
            # «ayant + past participle», «futur antérieur»: compound tenses
            if "multiword-construction" in tags:
                return None
            if {"participle", "past"} <= tags and not tags & {"feminine", "plural"}:
                return "fr_past_participle"
            if {"participle", "present"} <= tags:
                return "fr_present_participle"
            tense = fr_tense(tags)
            person = fr_person(tags)
            if tense == "imperative":
                return f"fr_imperative_{person}" if person in ("2s", "1p", "2p") else None
            if tense and person:
                return f"fr_{tense}_{person}"
        if pos in ("adj", "noun"):
            if {"before-vowel", "masculine", "singular"} <= tags:
                return "fr_masculine_before_vowel"
            if {"feminine", "plural"} <= tags:
                return "fr_feminine_plural"
            if "feminine" in tags and "plural" not in tags:
                return "fr_feminine"
            if "plural" in tags and "feminine" not in tags:
                return "fr_plural"
    return None


class Kaikki(SourceAdapter):
    key = "kaikki"

    def url(self, target: str, word: str) -> str:
        w = word.strip()
        q = urllib.parse.quote
        return (f"https://kaikki.org/dictionary/{DICT_NAME[target]}/meaning/"
                f"{q(w[0])}/{q(w[:2])}/{q(w)}.jsonl")

    def _fr_grammar(self, f, entries, word, ctx, add):
        """Grammar notes of a French verb / noun (card #1219), from the dump only."""
        verbs = [e for e in entries if _pos(e) == "verb"]
        if f == "fr_h_aspire":
            if fr_conj.h_aspire([e for e in entries if _pos(e) in ("noun", "adj")]):
                add({"form": "yes"}, "yes", rid=f"{word}#noun")
            return
        if not verbs:
            return
        if f == "fr_pronominal":
            if fr_conj.is_pronominal(verbs, word):
                add({"form": "yes"}, "yes", rid=f"{word}#verb")
            return

        def lookup(w):
            return self.other(ctx, w)
        values = fr_conj.verb_values(verbs, word)
        if f in fr_conj.PARTICIPLE_FIELDS:
            pp = (values.get("fr_past_participle") or [""])[0]
            for form in fr_conj.participle_agreement(pp, lookup).get(f, []) if pp else []:
                add({"form": form}, form.lower(), rid=f"{word}#verb")
            return
        group = fr_conj.verb_group(word, values)
        val = group if f == "fr_verb_group" else fr_conj.conj_model(word, values, group, lookup)
        if val:
            add({"form": val}, val, rid=f"{word}#verb")

    def download_snapshot(self, language, snapshot_dir):
        # The full dumps are multi-GB; this project reads per-headword JSONL
        # (identical records) and records what it has cached.
        folder = http.CACHE / "kaikki"
        files = list(folder.glob("*.json")) if folder.exists() else []
        index = kaikki_index.index_path(language)
        indexed = kaikki_index.wordlist_snapshot(language) is not None
        return {"version": "local SQLite index" if indexed else "per-headword JSONL (on demand)",
                "url": f"https://kaikki.org/dictionary/{DICT_NAME.get(language, 'English')}/",
                "path": str(folder), "row_count": len(files),
                "details": {"mode": "local_index" if indexed else "on_demand",
                            "index": str(index) if indexed else None,
                            "cached_headwords": len(files),
                            "note": "全量 JSONL 資料包 2–3 GB；逐字 JSONL 內容相同，隨查隨存。"}}

    def fetch(self, ctx: Context):
        word = ctx.display or ctx.lemma
        data = kaikki_index.lookup(ctx.target, word)
        if data is None:
            data, status = http.get("kaikki", word, self.url(ctx.target, word),
                                    timeout=ctx.timeout, retries=ctx.retries,
                                    refresh=ctx.refresh, lines=True)
        code = LANG_CODE[ctx.target]
        entries = [e for e in (data or []) if e.get("lang_code") == code
                   and normalize_lemma(e.get("word", ""), ctx.target) == ctx.lemma]
        return entries

    def other(self, ctx: Context, word: str) -> list[dict]:
        """Another headword's entries (for related words' native meanings)."""
        k = ("kaikki-other", ctx.target, word)
        if k not in ctx.memo:
            sub = Context(ctx.target, ctx.native, normalize_lemma(word, ctx.target), word,
                          refresh=ctx.refresh, timeout=ctx.timeout, retries=ctx.retries)
            try:
                ctx.memo[k] = self.fetch(sub)
            except http.SourceError:
                ctx.memo[k] = None
        return ctx.memo[k] or []

    def prefetch(self, ctx: Context, words: list[str]):
        """Fetch several other headwords at once (kaikki.org answers slowly,
        ~1–4 s per word; the rate limiter still spaces the requests)."""
        todo = [w for w in dict.fromkeys(words) if ("kaikki-other", ctx.target, w) not in ctx.memo]
        if len(todo) > 1:
            with ThreadPoolExecutor(max_workers=4) as pool:
                list(pool.map(lambda w: self.other(ctx, w), todo))

    # ── normalize ──

    def senses(self, entries, ctx) -> list[dict]:
        out, seen = [], set()
        forms_only = dropped_pos(entries)
        kept = kept_form_pos(entries)
        # Homographs can occupy separate entries. A fallback is needed only
        # when the entire part of speech lacks independent meanings.
        real_pos = {_pos(e) for e in entries
                    if any(_gloss(s) and not _is_form_of(s)
                           for s in e.get("senses", []))}
        for e in entries:
            pos = _pos(e)
            if not pos or pos in forms_only:
                continue
            real = [s for s in e.get("senses", []) if _gloss(s) and not _is_form_of(s)]
            selected = real if pos in real_pos else [
                s for s in e.get("senses", []) if _gloss(s)][:1]
            for s in selected:
                g = kept.get(pos) or _gloss(s)
                k = sense_key(pos, g)
                if k in seen:
                    continue
                seen.add(k)
                tags = set(s.get("tags", []))
                out.append({"pos": pos, "gloss": g, "sense_key": k, "sense": s, "entry": e,
                            "low": bool(tags & LOW_TAGS),
                            "form_of": _is_form_of(s) and pos not in kept})
        return out

    def normalize(self, f: str, entries, ctx: Context) -> list[Candidate]:
        if not entries:
            return []
        t = ctx.target
        C = []

        def add(value, key, slot="", conf=1.0, rid="", lang=None, raw=None):
            C.append(Candidate(f, lang or t, value, key, slot=slot, confidence=conf,
                               source_record_id=rid, raw_value=raw))

        word = entries[0].get("word", ctx.lemma)
        if f == "pos":
            forms_only = dropped_pos(entries)
            for e in entries:
                p = _pos(e)
                if p and p != "name" and p not in forms_only:
                    add({"pos": p}, p, slot=p, rid=f"{word}#{e.get('pos')}")
        elif f == "definition":
            gloss_lang = "en"  # English Wiktionary glosses are English
            for s in self.senses(entries, ctx):
                if s["pos"] == "name":
                    continue
                # A later etymology (sofa 2: a Mali Empire soldier) is a
                # different word that happens to share the spelling; the
                # label lets the app keep it off the card's main meaning.
                # Not when the sense is established (card #539, 問題回報 #579):
                # second 「unit of time」, tip 「gratuity」, school 「group of
                # fish」 are everyday meanings that only share a spelling by
                # accident of etymology; Wiktionary's translation table of
                # such a sense is large, an obscure one's is empty.
                ety = str(s["entry"].get("etymology_number") or "")
                labels = sorted(set(s["sense"].get("tags", [])) & LABEL_TAGS)
                if ety.isdigit() and int(ety) > 1 and not (
                        not s["low"] and established_sense(s["entry"], s["sense"])):
                    labels.append(f"etymology-{ety}")
                add({"pos": s["pos"], "gloss": s["gloss"], "sense_key": s["sense_key"],
                     "labels": labels,
                     # Domain of the sense (nautical, finance …): sense_order
                     # puts an unconfirmed domain sense after the plain ones.
                     "topics": sorted(set(s["sense"].get("topics") or [])),
                     "gloss_language": gloss_lang},
                    s["sense_key"], slot=s["pos"], conf=0.5 if s["low"] or s["form_of"] else 1.0,
                    rid=s["sense"].get("senseid", [""])[0] if isinstance(
                        s["sense"].get("senseid"), list) else "", lang=gloss_lang,
                    raw={"glosses": s["sense"].get("glosses"), "tags": s["sense"].get("tags")})
        elif f == "native_definition":
            self._native_definitions(entries, ctx, add)
        elif f == "usage_labels":
            for s in self.senses(entries, ctx):
                for tag in sorted(set(s["sense"].get("tags", [])) & LABEL_TAGS):
                    add({"label": tag, "sense_key": s["sense_key"]}, f"{tag}", slot="")
        elif f == "register":
            for s in self.senses(entries, ctx):
                tags = set(s["sense"].get("tags", []))
                if tags & REGISTER_SLANG:
                    register, evidence = "slang", tags & REGISTER_SLANG
                elif tags & REGISTER_SPOKEN:
                    register, evidence = "spoken", tags & REGISTER_SPOKEN
                elif tags & REGISTER_WRITTEN:
                    register, evidence = "written", tags & REGISTER_WRITTEN
                else:
                    register, evidence = "neutral", set()
                add({"register": register, "label": REGISTER_LABELS[register],
                     "sense_key": s["sense_key"], "pos": s["pos"],
                     "evidence": sorted(evidence)},
                    s["sense_key"], slot=s["sense_key"],
                    conf=1.0 if evidence else 0.8)
        elif f in ("ipa", "accent_labels", "audio", "homophones", "phonemes"):
            self._sounds(f, entries, ctx, add)
        elif f == "syllables":
            for e in entries:
                for h in e.get("hyphenations") or []:
                    parts = h.get("parts") or []
                    if parts:
                        add({"syllables": parts, "count": len(parts)}, "·".join(parts))
                if isinstance(e.get("hyphenation"), list) and e["hyphenation"]:
                    parts = e["hyphenation"]
                    add({"syllables": parts, "count": len(parts)}, "·".join(parts))
        elif f == "verb_base":
            for e in entries:
                if _pos(e) != "verb":
                    continue
                bases = _form_entry_bases(e, word)
                if bases:
                    for b in bases:
                        add({"form": b}, b.lower(), conf=0.9, rid=f"{word}#verb")
                else:
                    add({"form": word}, word.lower(), rid=f"{word}#verb")
        elif f == "fr_gender":
            g = fr_gender([e for e in entries if _pos(e) == "noun"])
            if g:
                add({"form": g}, g, rid=f"{word}#noun")
        elif f == "fr_auxiliary":
            for aux in fr_auxiliaries([e for e in entries if _pos(e) == "verb"]):
                add({"form": aux}, aux, rid=f"{word}#verb")
        elif f in ("fr_verb_group", "fr_conj_model", "fr_pronominal", "fr_h_aspire",
                   *fr_conj.PARTICIPLE_FIELDS) and t == "fr":
            self._fr_grammar(f, entries, word, ctx, add)
        elif f in catalog.FORM_FIELDS:
            # A headword that is itself a form (grated, ate, eaten, apples,
            # better) shares its base word's whole table: eat, ate and eaten
            # all show eat / ate / eaten / eating / eats.
            # Only the same part of speech: "grated" (verb form of grate) takes
            # grate's verb forms, never grate's adjective or noun forms.
            sources, bases = [], []
            for e in entries:
                senses = e.get("senses", [])
                # Not a dialect / old form (book as the Northern English past of
                # bake would give book baked / baking).
                rare = bool(senses) and all(RARE_FORM_TAGS & set(s.get("tags", [])) for s in senses)
                shared_from = _form_entry_bases(e, word)
                if shared_from:
                    bases += [(b, _pos(e)) for b in shared_from]
                elif rare:
                    continue
                else:
                    sources.append((e, word, False))
            for base, pos in dict.fromkeys(bases):
                # Not a dialect / old verb's table either: run's past participle
                # "of rin" (Scots "To run") would add rins / rinning (card #1100).
                sources += [(be, base, True) for be in self.other(ctx, base) if _pos(be) == pos
                            and not (be.get("senses") and all(
                                RARE_FORM_TAGS & set(s.get("tags", [])) for s in be["senses"]))]
            for e, owner, shared in sources:
                pos = _pos(e)
                for fo in e.get("forms", []):
                    form = (fo.get("form") or "").strip()
                    if not form or form.startswith("-") or (form == owner):
                        continue
                    # The pronominal table (m'acquiers, s'acquérant) is not
                    # acquérir's own conjugation (card #429).
                    # Unless every form in the entry is pronominal (bichonner,
                    # emparer, fier: Kaikki writes only se bichonneront), then
                    # the pronoun forms are the whole table (card #1336).
                    if (t == "fr" and FR_ELIDED.match(form) and not FR_ELIDED.match(owner)
                            and _fr_has_plain_forms(e, owner)):
                        continue
                    if t == "fr" and (not fr_spelling_ok(form) or (pos == "verb" and "-" in form)):
                        continue  # an IPA transcription (paʁl) or an imperative with its pronoun
                    if form_field(pos or "", set(fo.get("tags", [])), t) == f:
                        if f in ("adj_comparative", "adj_superlative") and (
                                degree_form_implausible(word, form) or
                                (degree_entry_unused if " " not in form else degree_pos_minor)(
                                    owner, e, entries if owner == word
                                    else self.other(ctx, owner))):
                            continue
                        add({"form": form, **({"base": owner} if shared else {})}, form.lower(),
                            conf=(0.6 if " " in form else 1.0) * (0.95 if shared else 1),
                            rid=f"{owner}#{e.get('pos')}", raw=fo)
            if f in ("adj_comparative", "adj_superlative") and any(
                    " " not in c.value["form"] for c in C):
                # One degree system per word (card #587, issue #637): happier / happiest
                # beat more happy / most happy.
                C[:] = [c for c in C if " " not in c.value["form"]]
            C.sort(key=lambda c: -c.confidence)
        elif f in ("synonyms", "antonyms", "hypernyms", "hyponyms", "related"):
            senses = self.senses(entries, ctx)
            for s in senses:
                for r in s["sense"].get(f, []):
                    self._relation(add, r, s["pos"], s["sense_key"])
            for e in entries:
                for r in e.get(f, []):
                    self._relation(add, r, _pos(e), self._match_sense(senses, r.get("sense"),
                                                                       _pos(e)))
            C[:] = by_frequency(C, t)
        elif f == "derived_terms":
            for e in entries:
                for d in e.get("derived", []):
                    dw = (d.get("word") or "").strip()
                    if dw and " " not in dw and "-" not in dw and dw.lower() != word.lower():
                        add({"word": dw}, dw.lower(), rid=f"{word}#{e.get('pos')}")
            C[:] = by_frequency(C, t)
        elif f in ("root", "prefix", "suffix"):
            for part, kind in self._morphemes(entries):
                if kind == f:
                    add({"morpheme": part}, part.lower())
        elif f == "morphemes":
            bd = self._breakdown(entries, ctx)
            if bd:
                add(bd, bd["summary"], conf=0.95, rid=f"{word}#etymology")
        elif f == "morphemes_native":
            from .morph import part_slot
            missing = ctx.memo.get(("missing_slots", f))
            for bd in ctx.items("morphemes")[:1]:
                todo = [(i, p) for i, p in enumerate(bd.get("parts", [])) if p.get("free")
                        and (missing is None or part_slot(i, p) in missing)]
                self.prefetch(ctx, [p["part"] for _, p in todo if p["part"].lower() != ctx.lemma])
                for i, p in todo:
                    w = p["part"]
                    if w.lower() == ctx.lemma:
                        # The word itself (one whole part): its own first
                        # meaning, not a translation-table guess (leaf ≠
                        # 植物最顯著器官, apply ≠ 蘋果).
                        own = next((i.get("text") for i in ctx.items("native_definition")
                                    if i.get("text")), None)
                        text = "、".join(re.split(r"[、，,；;]", own)[:2]) if own else \
                            self._word_meaning(entries, ctx)
                    else:
                        text = self._word_meaning(self.other(ctx, w), ctx)
                    if text:
                        slot = part_slot(i, p)
                        add({"slot": slot, "part": w, "text": text}, slot, slot=slot, conf=0.8,
                            lang=ctx.native, rid=w)
        elif f in ("origin_language", "original_form"):
            for lang_code, lang_name, term in self._origins(entries):
                if f == "origin_language":
                    add({"language": lang_name, "code": lang_code}, lang_code)
                else:
                    add({"form": term, "language": lang_name, "code": lang_code},
                        f"{lang_code}:{term}")
        elif f == "etymology_text":
            for e in entries:
                text = _clean_etymology(e.get("etymology_text", ""))
                if text and not is_junk_etymology(text):
                    # How many affix templates: 0 means Wiktionary saw no English
                    # word formation here (used by 本機構詞分析).
                    add({"text": text, "affix_templates": len(_affix_templates(e))},
                        fold(text)[:80], lang="en")
        elif f in ("example_sentences", "example_sense"):
            for s in self.senses(entries, ctx):
                for ex in s["sense"].get("examples", []):
                    text = (ex.get("text") or "").strip()
                    if not text or ex.get("type") == "quotation" or ex.get("ref"):
                        continue
                    k = example_key(text)
                    if f == "example_sentences":
                        add({"text": text, "sense_key": s["sense_key"],
                             "translation": ex.get("english") or ex.get("translation")},
                            k, rid=f"{word}#{s['sense_key']}")
                    else:
                        add({"example_key": k, "sense_key": s["sense_key"]}, k, slot=k)
            if f == "example_sense":
                wanted = {i.get("key") or example_key(i.get("text", ""))
                          for i in ctx.items("example_sentences")}
                C[:] = [c for c in C if c.slot in wanted]
        elif f == "derived_native_meaning" or f in catalog.RELATION_NATIVE:
            rel = "derived_terms" if f == "derived_native_meaning" else catalog.RELATION_NATIVE[f]
            missing = ctx.memo.get(("missing_slots", f))
            items = [i for i in ctx.items(rel) if i.get("word")
                     and (missing is None or i["word"].lower() in missing)]
            self.prefetch(ctx, [i["word"] for i in items])
            # A relation word without its own part of speech (Datamuse) is
            # read in the headword's: ample's related "big" is 大, not 大人.
            head_pos = [i["pos"] for i in ctx.items("pos") if i.get("pos")]
            for item in items:
                w = item.get("word", "")
                text = (self._word_meaning(self.other(ctx, w), ctx, item["pos"])
                        if item.get("pos") else
                        self._word_meaning(self.other(ctx, w), ctx, head_pos, loose=True))
                if text:
                    add({"word": w, "text": text}, w.lower(), slot=w.lower(), conf=0.8,
                        lang=ctx.native, rid=w)
        return C

    # ── helpers ──

    def _relation(self, add, r: dict, pos, skey):
        w = (r.get("word") or "").strip()
        if not w or w.startswith("Thesaurus:") or len(w.split()) > 3:
            return
        add({"word": w, "pos": pos, "sense_key": skey, "note": r.get("sense") or ""},
            w.lower(), conf=0.9 if skey else 0.8)

    def _match_sense(self, senses, text, pos=None, head=None, dis1=None):
        """The sense whose gloss best matches a translation / relation
        table's sense label. The [head] word counts half: 「numeral first」
        is not 「Of or belonging to a first family」, 「electrical
        resistance」 still is 「Electrical resistance」 (card #1593).
        A tie goes, in turn, to the senses that name the matched words
        themselves (birch 「tree」 is 「Any of various trees」, not 「wood
        taken from the birch tree」), to a clear _dis1 winner among them
        ([dis1]: sense key → weight; affection 「any emotion」 is 「An
        emotion」 59, not 「The state of being affected…」 25), else to the
        first (card #1595)."""
        if not text:
            return None
        want = {_stem(t) for t in tokens(text)} - STOP
        head = _stem(head.lower()) if head else None
        weight = {t: 0.5 if t == head else 1.0 for t in want}
        best, score = [], 0.0
        for s in senses:
            if pos and s["pos"] != pos:
                continue
            # plants ~ plant: leaf's 「part of a plant」 table is the first
            # sense (…features of most vegetative plants), not 「anything
            # resembling the leaf of a plant」.
            have = {_stem(t) for t in tokens(" ".join(s["sense"].get("glosses") or [s["gloss"]]))} - STOP
            if not want or not have:
                continue
            sc = sum(weight[t] for t in want & have) / sum(weight.values())
            if sc > score:
                best, score = [(s, want & have)], sc
            elif sc == score and best:
                best.append((s, want & have))
        if score < 0.34:
            return None
        if len(best) > 1:
            named = [(s, hit) for s, hit in best if hit - _mentions(s, head)]
            best = named or best
        if len(best) > 1 and dis1:
            w = sorted(((dis1.get(s["sense_key"], 0), i) for i, (s, _) in enumerate(best)), reverse=True)
            if w[0][0] >= 50 and w[0][0] >= 2 * w[1][0]:
                return best[w[0][1]][0]["sense_key"]
        return best[0][0]["sense_key"]

    def native_translations(self, entries, senses, native) -> list[tuple[str, str, float]]:
        """(native word, sense key, confidence) of every translation of the
        word into [native] (問題回報 #341, card #381). A table goes to the
        sense its title matches, else to the part of speech's first sense
        (Wiktionary's tables follow its senses), except when
          · Kaikki's _dis1 weights are all but certain about another sense
            (≥ 90 of 100: moment's 「moment of force」 力矩 → the physics
            sense) — weaker weights are often wrong (first's 「numeral」
            第一 has 80 on 「of a first family」);
          · the title starts with a domain or register that some sense of
            the entry is tagged with but the first sense is not (top 「gay
            sexual slang: …」 主動、一, hot 「slang: …」 帥呆了, point
            「typography: unit of size」 磅): the table goes to the sense
            _dis1 favours clearly, else nowhere.
        Kaikki's placement of a table inside a sense is not used: with
        several entries in one part of speech it is often the wrong one
        (bad's 「unfavorable」 壞 sits under 「Good, superlative, excellent」)."""
        out = []
        for e in entries:
            pos = _pos(e)
            home = {id(s["sense"]): s["sense_key"] for s in senses if s["entry"] is e}
            raw = e.get("senses", [])
            trs = list(e.get("translations", []))
            for s in raw:
                trs += [dict(t, sense=t.get("sense") or _gloss(s)) for t in s.get("translations", [])]
            first = next((s for s in senses if s["pos"] == pos), None)
            for tr in trs:
                text = _native_word(tr, native)
                if not text:
                    continue
                k, c = self.place_translation(tr, senses, raw, home, first, pos)
                if k:
                    out.append((text, k, c))
        return out

    def place_translation(self, tr, senses, raw, home, first, pos) -> tuple[str | None, float]:
        """(sense key or None, confidence) for one translation (see
        native_translations)."""
        k = self._match_sense(senses, _SEE_ALSO.sub("", tr.get("sense") or ""), pos,
                              head=(first or {}).get("entry", {}).get("word"),
                              dis1=_dis1_weights(tr, raw, home))
        if k or not first:
            return k, 0.9
        hit = _dis1_index(tr, raw, 90, 3)
        if hit is not None:
            # (None: a sense not kept, such as moment's 「Ellipsis of moment of force」)
            return home.get(id(raw[hit])), 0.7
        domain = _title_domain(tr.get("sense") or "")
        if domain and domain in _labels_of(raw) and domain not in _first_labels(first):
            hit = _dis1_index(tr, raw, 40, 2)
            return (home.get(id(raw[hit])) if hit is not None else None), 0.7
        # A guess (問題回報 #1913, card #1593): dirt's 「unclean matter」 汙垢
        # lands on 「Soil or earth」. Kept, because of the 400 such rows in the
        # DB 9 in 10 were right (anus 肛門, hip 髖, adverb 副詞) and looser title
        # matches or weaker _dis1 weights moved about as many good tables away
        # as bad ones; _native_definitions shows these words last, at 0.5.
        return first["sense_key"], 0.5

    def _native_definitions(self, entries, ctx: Context, add):
        native = ctx.native
        wanted = {i.get("sense_key") for i in ctx.items("definition")} or None
        senses = self.senses(entries, ctx)
        if ctx.target != "en":
            # English Wiktionary glosses of French / Chinese words are English.
            if native == "en":
                for s in senses:
                    if wanted is None or s["sense_key"] in wanted:
                        add({"sense_key": s["sense_key"], "text": s["gloss"]}, s["sense_key"],
                            slot=s["sense_key"], lang="en")
            return
        by_sense: dict[str, list[str]] = {}
        word_conf: dict[tuple[str, str], float] = {}
        word_at: dict[tuple[str, str], int] = {}  # place in its best table
        for i, (text, k, c) in enumerate(self.native_translations(entries, senses, native)):
            if wanted is not None and k not in wanted:
                continue
            lst = by_sense.setdefault(k, [])
            if text not in lst:
                lst.append(text)
            if c > word_conf.get((k, text), 0):
                word_conf[(k, text)], word_at[(k, text)] = c, i
        for k, words in by_sense.items():
            # Title-matched words first: a guessed table must not push them out
            # of the three shown (dirt 「Soil or earth」 泥土, not 汙垢、穢物).
            # The confidence is the shown words' lowest, so a guess shows as
            # 0.5 in field_candidates (it used to take the best word's 0.9),
            # and raw.guessed lists the guessed words for review.
            words = _without_erhua(sorted(words, key=lambda w: (-word_conf[(k, w)], word_at[(k, w)])))
            guessed = [w for w in words if word_conf[(k, w)] <= 0.5]
            add({"sense_key": k, "text": "、".join(words[:3])}, k, slot=k,
                conf=min(word_conf[(k, w)] for w in words[:3]), lang=native,
                raw={"words": words, **({"guessed": guessed} if guessed else {})})

    def _word_meaning(self, entries, ctx: Context, pos=None, loose=False) -> str | None:
        """A short native meaning for another word: the translations of its
        first translated sense (big → 大, not also the "adult" sense's 大人),
        from its entries in [pos] (one part of speech or several). A [loose]
        guess uses every entry only when none has that part of speech; an
        entry in the right part of speech without translations gives nothing
        rather than another part of speech's meaning (major ≠ 少校)."""
        wanted = {pos} if isinstance(pos, str) else set(pos or ())
        if wanted and len(entries) > 1:
            matching = [e for e in entries if _pos(e) in wanted]
            entries = matching if matching or not loose else entries
        if ctx.target != "en" and ctx.native == "en":
            # A French / Chinese word's English meaning is its first gloss
            # in the English Wiktionary (no translation tables there; card #325).
            for e in entries:
                for s in e.get("senses", []):
                    if _is_form_of(s):
                        continue
                    g = _gloss(s)
                    if g:
                        return g[:80]
            return None
        for e in entries:
            words, first_sense = [], None
            for tr in e.get("translations", []):
                w = _native_word(tr, ctx.native)
                if not w:
                    continue
                sense = tr.get("sense") or ""
                if first_sense is None:
                    first_sense = sense
                elif sense != first_sense:
                    break
                if w not in words:
                    words.append(w)
            if words:
                return "、".join(_without_erhua(words)[:2])
        return None

    def _sounds(self, f, entries, ctx, add):
        for e in entries:
            for snd in e.get("sounds", []):
                acc = _accents(snd.get("tags"))
                ipa = snd.get("ipa")
                if f == "ipa" and ipa:
                    phonemic = ipa.startswith("/")
                    value = {"ipa": ipa, "accent": acc, "pos": e.get("pos")}
                    # wind (風) /wɪnd/ vs wind (纏繞) /waɪnd/: another
                    # etymology's sound is never the default.
                    ety = str(e.get("etymology_number") or "")
                    if ety.isdigit() and int(ety) > 1:
                        value["etymology"] = int(ety)
                    add(value, f"{ipa}:{e.get('pos') or ''}:{ety}",
                        conf=1.0 if phonemic else 0.7)
                elif f == "phonemes" and ipa and ipa.startswith("/") and "US" in acc:
                    arpa = ipa_to_arpabet(ipa)
                    if arpa:
                        add({"phonemes": arpa, "system": "ARPAbet", "from_ipa": ipa,
                             "pos": e.get("pos")}, f"{arpa}:{e.get('pos') or ''}", conf=0.6)
                elif f == "accent_labels":
                    for a in acc:
                        add({"accent": a}, a)
                elif f == "audio":
                    url = snd.get("mp3_url") or snd.get("ogg_url")
                    if url:
                        acc = acc or file_accent(snd.get("audio"))
                        add({"url": url, "file": snd.get("audio"), "accent": acc,
                             "pos": e.get("pos"),
                             "fallback_url": snd.get("ogg_url")},
                            f"{url}:{e.get('pos') or ''}", slot=audio_slot(acc),
                            rid=snd.get("audio") or url)
                elif f == "homophones" and snd.get("homophone") and \
                        zipf(snd["homophone"], ctx.target) >= 2.0:
                    h = snd["homophone"]
                    add({"word": h, "note": "同音"}, h.lower())

    def _morphemes(self, entries):
        seen = set()
        for e in _main_etymology(entries):
            for tpl in _affix_templates(e):
                for p in parts_from_affix_template(tpl.get("args", {}), tpl["name"]) or []:
                    kind = "prefix" if p.endswith("-") and not p.startswith("-") else \
                        "suffix" if p.startswith("-") else "root"
                    if (p, kind) not in seen:
                        seen.add((p, kind))
                        yield p, kind

    def _breakdown(self, entries, ctx):
        """構詞拆解 from Wiktionary's affix markup, in order; English-word
        parts are split further where that says more (unhappy → un- + happy)."""
        from .morph import breakdown_value
        word = entries[0].get("word", ctx.lemma)
        origin = next((code for code, _, _ in self._origins(entries)), None)
        for e in _main_etymology(entries):
            for tpl in _affix_templates(e):
                args, name = normalize_affix_args(tpl.get("args", {}), tpl["name"])
                cleaned = parts_from_affix_template(args, name)
                if not cleaned or len(cleaned) < 2:
                    continue
                raws = [v for k, v in sorted(((k, v) for k, v in args.items()
                                              if k.isdigit() and int(k) >= 2),
                                             key=lambda kv: int(kv[0]))
                        if v and not v.startswith(":")]
                parts = []
                for n, c in enumerate(cleaned):
                    gloss = template_gloss(raws[n]) if n < len(raws) else None
                    rest = "".join(x.strip("-") for x in cleaned[n + 1:])
                    parts.append(_part(c, gloss, rest))
                parts = expand(parts, Evidence(origin))
                bd = breakdown_value(parts, "wiktionary")
                return _fr_part_meanings(bd, _pos(entries[0])) if ctx.target == "fr" else bd
        return None

    def _origins(self, entries):
        for e in _main_etymology(entries):
            for tpl in e.get("etymology_templates", []):
                name, args = tpl.get("name"), tpl.get("args", {})
                if name in ORIGIN_TEMPLATES and args.get("2") and args.get("3"):
                    code, term = args["2"], re.sub(r"<[^>]*>", "", args["3"])
                    yield code, LANG_NAMES.get(code, code), term
                    return
                if name == "etymon" and ":" in args.get("3", ""):
                    code, term = args["3"].split(":", 1)
                    term = re.sub(r"<[^>]*>", "", term)
                    yield code, LANG_NAMES.get(code, code), term
                    return


FR_POS_WORD = {"adv": "adverb", "adj": "adjective", "noun": "noun", "verb": "verb"}


def _fr_glosses(word: str, affix: bool) -> list[str]:
    """First glosses of a French headword's current senses; an inflected form
    (lente) reads as its base (lent 「slow」), not as a homograph (lente 「nit」)."""
    ents = [e for e in (kaikki_index.lookup("fr", word) or [])
            if e.get("lang_code") == "fr" and e.get("word") == word
            and (e.get("pos") in ("prefix", "suffix")) == affix]
    if not affix:
        # a feminine / plural adjective only (analyse the noun is not 「to analyse」)
        base = next((b for e in ents if e.get("pos") == "adj" for se in e.get("senses", [])
                     for b in form_bases(se) if b and b != word), None)
        if base:
            return _fr_glosses(base, False)
    out = [g.strip() for e in ents for se in e.get("senses", [])
           if not _is_form_of(se) and not set(se.get("tags", [])) & LOW_TAGS
           for g in se.get("glosses", [])[:1]]
    # 「re-」 or 「-ist, -istic」 only names the English affix: no meaning in it
    return [g for g in out if not all("-" in t for t in re.split(r"[\s,;/]+", g.strip(" ,;/")))]


def _fr_part_meanings(bd: dict, pos: str | None) -> dict:
    """French parts take their meaning from the French Wiktionary entries
    (card #429): the English affix table reads -ment as 「result, act」, but
    rapidement's -ment makes an adverb, classement's a noun (the gloss naming
    the word's part of speech wins). Prefixes keep the table's meaning (in-
    not, re- again) unless it has none; a root without one takes its word's."""
    for p in bd["parts"]:
        affix = p.get("kind") in ("prefix", "suffix")
        if p.get("meaning") and p.get("kind") != "suffix":
            continue
        glosses = _fr_glosses(p.get("part") or "", affix)
        if not glosses:
            continue
        # Another reading only when the first one is about another part of
        # speech (-ment 「…adverb」 for classement), not -erie's 「a shop」.
        hint, top = FR_POS_WORD.get(pos or ""), glosses[0].lower()
        other = hint and hint not in top and any(w in top for w in FR_POS_WORD.values())
        first = glosses[0] if hint and hint in top else             next((g for g in glosses if affix and other and hint in g.lower()), None)
        p["meaning"] = (first or "; ".join(glosses[:2] if affix else glosses[:1]))[:80]
    return bd


def _stem(token: str) -> str:
    """A plural or third-person -s off, for matching glosses."""
    return token[:-1] if len(token) > 3 and token.endswith("s") and not token.endswith("ss") else token


# A sense whose Wiktionary translation table lists at least this many
# translations is an established meaning, whatever etymology it sits under
# (card #539): second 「unit of time」 214, tip 「gratuity」 115, school 「group
# of fish」 71, down 「feathers」 70 — against 0 for and 「breath」, a 「ace」,
# tip 「a tram for coal」. Senses with 5–9 are mostly obscure (yard 「spar」).
ESTABLISHED_TRANSLATIONS = 10


def translation_counts(entry: dict) -> list[int]:
    """Per sense of the entry: how many translations Wiktionary lists for
    it — its own table plus the entry-level tables attached to it (by the
    table's title, else Kaikki's _dis1 weights)."""
    senses = entry.get("senses") or []
    counts = [len(s.get("translations") or []) for s in senses]
    tables = entry.get("translations") or []
    if tables and senses:
        from ..sense_order import _attached_senses
        for t in tables:
            for i in _attached_senses(t, senses) or ():
                if i < len(senses):
                    counts[i] += 1
    return counts


def established_sense(entry: dict, sense: dict) -> bool:
    """Is ``sense`` (one of ``entry``'s) an established meaning: a
    translation table of ESTABLISHED_TRANSLATIONS or more?"""
    senses = entry.get("senses") or []
    for i, s in enumerate(senses):
        if s is sense:
            return translation_counts(entry)[i] >= ESTABLISHED_TRANSLATIONS
    return False


def _main_etymology(entries: list[dict]) -> list[dict]:
    """The entries of the spelling's first etymology. A later one is another
    word spelt the same (flower 2 「one who flows」 = flow + -er; apply 2 =
    apple + -y), so its word formation and origin are not this word's."""
    if not entries:
        return entries
    main = str(entries[0].get("etymology_number") or "")
    return [e for e in entries if str(e.get("etymology_number") or "") in ("", main)]


def _affix_templates(entry: dict) -> list[dict]:
    """The entry's word-formation templates (affix, prefix, suffix,
    compound, … and {{ety|en|:af|…}})."""
    out = []
    for tpl in entry.get("etymology_templates", []):
        name, args = tpl.get("name"), tpl.get("args", {})
        if name in AFFIX_TEMPLATES and name != "blend":
            out.append(tpl)
        elif name == "ety" and str(args.get("2", "")).lstrip(":") in (
                "af", "affix", "pre", "prefix", "suf", "suffix", "com", "compound", "surf"):
            out.append(tpl)
    return out


def _part(c: str, gloss: str | None, rest: str) -> Part:
    """One part of a Wiktionary affix analysis, described from the table."""
    c = c.strip()
    if c.endswith("-") and not c.startswith("-"):
        kind, text = "prefix", c.rstrip("-")
    elif c.startswith("-"):
        kind, text = "suffix", c.lstrip("-").rstrip("-")
    else:
        kind, text = "root", c
    options = md.lookup(kind, text)
    if kind == "prefix":
        probe = Part(rest, "root", rest, free=True)
        options = [e for e in options if _prefix_meaning(e, rest, probe)] or options
    e = options[0] if options else None
    free = kind == "root" and (" " in text or en_zipf(text.lower()) >= 2.5)
    shown = {"prefix": f"{text}-", "suffix": f"-{text}"}.get(kind, text)
    return Part(text, kind, shown, gloss or (e.en if e and not free else None), None,
                e.origin if e else None, free)


STOP = {"a", "an", "the", "of", "to", "or", "and", "in", "on", "for", "with", "by", "as", "be",
        "is", "that", "which", "something", "someone", "one", "any", "used", "from", "at"}


def _without_erhua(words: list[str]) -> list[str]:
    """Taiwan usage has no Beijing 兒化: 門兒 goes when 門 is listed, 叉兒
    when 叉子 is (女兒, 嬰兒 stay — no 女 or 嬰 beside them)."""
    out = []
    for w in words:
        base = w[:-1]
        if len(w) >= 2 and w.endswith("兒") and any(
                o != w and (o == base or o.startswith(base)) for o in words):
            continue
        out.append(w)
    return out


_GRAMMAR_PREFIX = {"transitive", "intransitive", "ambitransitive", "reflexive", "countable",
                   "uncountable", "attributive", "predicative", "plural", "singular"}


def _title_domain(title: str) -> str | None:
    """The domain or register a translation table's title starts with:
    「typography: unit of size」 → typography, 「gay sexual slang: …」 →
    slang; None for a grammatical note (「intransitive: be finished」)."""
    m = re.match(r"\s*\(?([a-z][a-z ,]{1,30}?)\)?:\s", title.lower())
    if not m or m.group(1).strip() in _GRAMMAR_PREFIX:
        return None
    words = m.group(1).replace(",", " ").split()
    return words[-1] if words else None


# 「be of the opinion that — see also believe, opine」: a cross reference
# in a table title is not part of the sense (think, card #1593).
_SEE_ALSO = re.compile(r"\s*(?:[—–]\s*see\b|\bsee also\b).*$", re.I)


def _first_labels(first: dict) -> set[str]:
    s = first.get("sense") or {}
    return {str(x).lower() for x in [*s.get("tags", []), *s.get("topics", []),
                                     *(r.get("name", "") for r in s.get("raw_tags", []) if isinstance(r, dict))]} \
        | {w.lower() for w in re.findall(r"[a-z]+", first.get("gloss", "").lower())}


def _labels_of(raw: list[dict]) -> set[str]:
    """Every tag and topic of an entry's senses (the domains it knows)."""
    return {str(x).lower() for s in raw for x in [*s.get("tags", []), *s.get("topics", []),
                                                  *s.get("raw_tags", [])]}


def _dis1_weights(tr: dict, raw: list[dict], home: dict) -> dict:
    """{sense key: Kaikki's _dis1 weight} of a translation (empty when the
    weights are missing or do not line up with the raw senses)."""
    try:
        weights = [int(x) for x in str(tr.get("_dis1") or "").split()]
    except ValueError:
        return {}
    if len(weights) != len(raw):
        return {}
    return {home[id(s)]: w for s, w in zip(raw, weights) if id(s) in home}


# 「the fruit of this tree」, 「wood of a cherry tree」: the gloss only points
# back at the word's other sense (card #1595).
_REFERENCE = re.compile(r"\b(?:this|these)\s+([a-z'-]+)", re.I)


def _mentions(s: dict, head: str | None) -> set[str]:
    """Stemmed words a sense's gloss uses only as a reference to another
    sense (「this tree」, 「<word> tree」), never on their own."""
    text = " ".join(s["sense"].get("glosses") or [s["gloss"]]).lower()
    ref = [m.group(1) for m in _REFERENCE.finditer(text)]
    word = (s.get("entry") or {}).get("word", "").lower()
    if word:
        ref += re.findall(r"\b" + re.escape(word) + r"\s+([a-z'-]+)", text)
    seen = {_stem(t) for t in tokens(text)}
    # a word also used freely (「trees or shrubs」) is not just a reference
    free = {_stem(t) for t in tokens(_REFERENCE.sub(" ", re.sub(r"\b" + re.escape(word) + r"\s+[a-z'-]+", " ", text) if word else _REFERENCE.sub(" ", text)))}
    return {_stem(r) for r in ref} & seen - free


def _dis1_index(tr: dict, raw: list[dict], floor: int, ratio: float) -> int | None:
    """The raw sense Kaikki's _dis1 weights (one per raw sense, 0–100)
    point to with at least [floor] and [ratio] × the runner-up, else None."""
    try:
        weights = [int(x) for x in str(tr.get("_dis1") or "").split()]
    except ValueError:
        return None
    if len(weights) < 2 or len(weights) != len(raw):
        return None
    top = max(weights)
    if top < floor or sorted(weights)[-2] * ratio > top:
        return None
    return weights.index(top)


# Wiktionary lists archaic multiplied-component variants beside the ordinary
# word (fresh's 鮮 / 鱻); nobody learns them (問題回報 #905, card #764).
_RARE_ZH = re.compile("[鱻驫麤猋羴贔皕靐龘厵嚞鸙飝]")


def _native_word(tr: dict, native: str) -> str | None:
    word = (tr.get("word") or "").strip()
    if not word and native == "zh-TW":
        # A translation with a gloss sits in the note: 「電腦 /电脑 (diànnǎo,
        # literally "electric brain")」 is computer's 電腦 (問題回報 #103).
        m = re.match(r"\s*([㐀-鿿]+(?:\s*/\s*[㐀-鿿]+)?)\s*\(", tr.get("note") or "")
        word = m.group(1) if m else ""
    if not word:
        return None
    if native == "zh-TW":
        lang, tags = tr.get("lang", ""), set(tr.get("tags", []))
        mandarin = lang in ("Chinese Mandarin", "Mandarin") or (
            lang == "Chinese" and "Mandarin" in tags)
        if not mandarin:
            return None
        trad, _, simp = word.partition("/")
        trad = trad.strip()
        if not simp and trad:
            conv = opencc("s2twp", trad)
            trad = conv or trad
        # A note that is not a word: across 「but see 從一邊到另一邊」.
        if not re.search(r"[㐀-鿿]", trad) or re.search(r"[A-Za-z]{2}", trad):
            return None
        if _RARE_ZH.search(trad):
            return None
        return trad or None
    if native == "fr":
        return word if tr.get("lang_code", tr.get("code")) == "fr" else None
    if native == "en":
        return word if tr.get("lang_code", tr.get("code")) == "en" else None
    return None


_TREE_TAG = re.compile(r"(?:der|bor|inh|lbor|slbor|cal|uder|influ|deverb|redup)\.\??$")
# Opens an etymology sentence (card #1243), not a tree node: no language name starts a node.
_PROSE_START = re.compile(
    r"^(?:Inherited|Borrowed|Learned|Derived|Deverbal|Blend|Compound|Back-formation|Clipping|"
    r"Calque|Onomatopoei[ac]|From|Ultimately|Possibly|Probably|Coined|Formed|Shortening|"
    r"Semi-learned|Doublet|Rebracketing|Univerbation|Reduplication|Abbreviation|Named)\b")
_PROSE_WORDS = re.compile(r"\b(?:of|from|the|and|in|with)\b")


def _is_prose(line: str) -> bool:
    """An etymology sentence: opens like prose, or has four or more words with
    a function word (「Present participle of commander.」)."""
    return bool(_PROSE_START.match(line)) or (
        len(line.split()) >= 4 and bool(_PROSE_WORDS.search(line)))


_JUNK_ETYMOLOGY = re.compile(
    r"^(?:abbreviations?\.?|pie word|\]|etymology tree|various origins:?|non-lemma form\.?)$"
    r"|^[A-Z][\w\- ]*? [\*\-][^ ]*?(?:influ|nom|redup)\.$|^\w+ \w+redup\.$", re.I)


def is_junk_etymology(text: str) -> bool:
    """card #1104: a section heading or leftover tree node, not an etymology
    (par's first item was 「Abbreviations」; 「Latin -ereinflu.」 is a tree label)."""
    t = (text or "").strip()
    return not t or bool(_JUNK_ETYMOLOGY.match(t))


def _clean_etymology(text: str) -> str:
    """The first paragraph of the etymology, without the 「Etymology tree」
    lines (short "Language form" nodes) wiktextract puts before it."""
    lines = [ln.strip() for ln in (text or "").strip().split("\n")]
    # The 「PIE word」 box: a heading and the root ("*dwóh₁").
    if lines and lines[0] == "PIE word":
        lines = lines[2:] if len(lines) > 1 and lines[1].startswith("*") else lines[1:]
    if lines and lines[0] == "Etymology tree":
        # The tree ends with the headword's own node ("English green");
        # earlier nodes can end in a relation tag ("Latin pannabor.?") and
        # look like sentences.
        # A derived word's tree also has its base's node ("English crumble"
        # before "English crumbly"), so the last one before the text.
        end = next((j for j, ln in enumerate(lines) if len(ln.split()) > 6), len(lines))
        last = max((j for j, ln in enumerate(lines[1:end], 1)
                    if ln.startswith("English ") and len(ln.split()) <= 6
                    and not ln.endswith((".", ","))), default=None)
        if last is not None:
            lines = lines[last + 1:]
        else:
            i = 1
            # Tree nodes ("Old English æppel", "▲") are short and have no
            # final punctuation or end in a relation tag; the text is a
            # sentence. A node may end in a transliteration ("Sanskrit -इक
            # (-ika)", card #1243): ")" is not sentence end.
            # A sentence that ends in a word like "commander." is not a
            # relation tag, so a line that opens like prose stops the walk.
            while i < len(lines) and len(lines[i].split()) <= 6 and not _is_prose(
                    lines[i]) and (
                    not lines[i].rstrip().endswith((".", "”", "\""))
                    or _TREE_TAG.search(lines[i])
                    or _JUNK_ETYMOLOGY.match(lines[i])):
                i += 1
            lines = lines[i:]
    first = next((ln for ln in lines if ln), "")
    return first[:500]
