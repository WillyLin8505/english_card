"""Card #1595 (問題回報 #1917): a translation table whose title matches several
senses equally goes to the senses that name the matched words themselves, then
to a clear _dis1 winner (≥ 50 and ≥ 2 × the runner-up), else to the first."""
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
        v["sense_key"], v["text"]))
    gloss = {s["sense_key"]: s["gloss"] for s in ad.senses([entry], ctx)}
    return {gloss[k]: t for k, t in out.items()}


def test_tie_goes_to_a_clear_dis1_winner():
    entry = {"word": "affection", "pos": "noun", "lang_code": "en",
             "senses": [{"glosses": ["The state of being affected, especially an emotion."]},
                        {"glosses": ["An emotion; a feeling."]}],
             "translations": [_zh("感情", "any emotion", "25 59")]}
    assert _native(entry) == {"An emotion; a feeling.": "感情"}


def test_close_dis1_weights_keep_the_first():
    entry = {"word": "ceramic", "pos": "noun", "lang_code": "en",
             "senses": [{"glosses": ["A hard, brittle, nonmetallic material."]},
                        {"glosses": ["An object made of this material."]}],
             "translations": [_zh("陶瓷", "material", "47 53")]}
    assert _native(entry) == {"A hard, brittle, nonmetallic material.": "陶瓷"}


def test_a_word_only_pointed_at_does_not_win_a_tie():
    entry = {"word": "birch", "pos": "noun", "lang_code": "en",
             "senses": [{"glosses": ["A hard wood taken from the birch tree."]},
                        {"glosses": ["Any of various trees of the genus Betula."]}],
             "translations": [_zh("樺樹", "tree", "57 22")]}
    assert _native(entry) == {"Any of various trees of the genus Betula.": "樺樹"}

    entry = {"word": "mulberry", "pos": "noun", "lang_code": "en",
             "senses": [{"glosses": ["Any of several trees, of the genus Morus."]},
                        {"glosses": ["The fruit of this tree."]}],
             "translations": [_zh("桑樹", "the tree", "32 68")]}
    assert _native(entry) == {"Any of several trees, of the genus Morus.": "桑樹"}


def test_a_clear_title_match_ignores_dis1():
    entry = {"word": "leaf", "pos": "noun", "lang_code": "en",
             "senses": [{"glosses": ["The green and flat organ of most vegetative plants."]},
                        {"glosses": ["A sheet of a book."]}],
             "translations": [_zh("葉子", "part of a plant", "9 91")]}
    assert _native(entry) == {"The green and flat organ of most vegetative plants.": "葉子"}
