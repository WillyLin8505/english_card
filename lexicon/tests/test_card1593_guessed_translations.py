"""Card #1593 (問題回報 #1913): a translation table whose title matches no sense
still goes to the first sense, but as a guess — its words come after the
title-matched ones and the item's confidence is 0.5; a 「— see also …」 tail
is not part of a title, and the headword counts half when matching."""
from app.adapters.base import Context
from app.adapters.kaikki import Kaikki


def _zh(word, title, dis1=""):
    return {"lang": "Chinese Mandarin", "lang_code": "zh", "word": word, "sense": title, "_dis1": dis1}


def _native(entry):
    ad = Kaikki()
    lemma = entry["word"]
    ctx = Context("en", "zh-TW", lemma, lemma)
    out = {}
    ad._native_definitions([entry], ctx, lambda v, k, conf=None, raw=None, **kw: out.__setitem__(
        v["sense_key"], (v["text"], conf, (raw or {}).get("guessed"))))
    gloss = {s["sense_key"]: s["gloss"] for s in ad.senses([entry], ctx)}
    return {gloss[k]: t for k, t in out.items()}


def test_guessed_words_come_after_title_matched_ones():
    entry = {"word": "dirt", "pos": "noun", "lang_code": "en",
             "senses": [{"glosses": ["Soil or earth."]},
                        {"glosses": ["A stain or spot (on clothes etc)."]}],
             "translations": [_zh("汙垢", "unclean matter"), _zh("穢物", "unclean matter"),
                              _zh("泥土", "soil or earth"), _zh("灰塵", "soil or earth"),
                              _zh("汙點", "stain or spot")]}
    got = _native(entry)
    assert got["Soil or earth."] == ("泥土、灰塵、汙垢", 0.5, ["汙垢", "穢物"])
    assert got["A stain or spot (on clothes etc)."] == ("汙點", 0.9, None)


def test_only_title_matched_words_keep_full_confidence():
    entry = {"word": "hot", "pos": "adj", "lang_code": "en",
             "senses": [{"glosses": ["Having or giving off a high temperature."]},
                        {"glosses": ["Feverish."]}],
             "translations": [_zh("熱 /热", "high temperature")]}
    assert _native(entry)["Having or giving off a high temperature."] == ("熱", 0.9, None)


def test_see_also_tail_and_headword_do_not_decide_the_sense():
    entry = {"word": "think", "pos": "verb", "lang_code": "en",
             "senses": [{"glosses": ["To ponder, to go over in one's mind."]},
                        {"glosses": ["To be of the opinion (that); to consider, judge."]}],
             "translations": [_zh("認為 /认为", "be of the opinion that — see also believe, opine"),
                              _zh("想", "to ponder")]}
    got = _native(entry)
    assert got["To be of the opinion (that); to consider, judge."][0] == "認為"
    assert got["To ponder, to go over in one's mind."][0] == "想"

    entry = {"word": "first", "pos": "adj", "lang_code": "en",
             "senses": [{"glosses": ["Preceding all others of a series or kind."]},
                        {"glosses": ["Of or belonging to a first family."]}],
             "translations": [_zh("第一", "numeral first — see also 1st")]}
    got = _native(entry)
    assert got == {"Preceding all others of a series or kind.": ("第一", 0.5, ["第一"])}
