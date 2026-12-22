"""Card #1677: per-word quality check (lexicon/tools/deck/word_check.py)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "deck"))
import word_check as wc  # noqa: E402


def full_word(**over):
    ex = "".join(f'<li>phrase {i} <audio src="ex{i}.mp3"></audio></li>' for i in range(10))
    f = {"Word": "boire", "POS": "verbe", "IPA": "/bwaʁ/", "Meaning": "喝", "English": "to drink",
         "French": "avaler", "Examples": ex, "Etymology": "latin bibere", "Audio": "[sound:a.mp3]",
         "Audio2": "[sound:b.mp3]", "Animation": '<img src="boire.webp">',
         "Conjugation": "je bois · tu bois", "Forms": ""}
    f.update(over)
    return f


MEDIA = {"a.mp3", "b.mp3", "boire.webp", *(f"ex{i}.mp3" for i in range(10))}


def kinds(f, media=MEDIA, no_anim=frozenset()):
    return sorted({c for c, _ in wc.check_word(f, set(media), set(no_anim))})


def test_complete_word_passes():
    assert kinds(full_word()) == []


def test_empty_field_and_missing_audio_files():
    assert kinds(full_word(Etymology="<br>")) == ["fields"]
    assert kinds(full_word(), media=MEDIA - {"a.mp3"}) == ["audio"]
    assert kinds(full_word(Audio2="")) == ["audio2"]


def test_examples_need_ten_recordings():
    few = "".join(f'phrase <audio src="ex{i}.mp3"></audio>' for i in range(7))
    assert kinds(full_word(Examples=few)) == ["examples"]


def test_animation_or_no_animation_list():
    assert kinds(full_word(Animation="")) == ["anim"]
    assert kinds(full_word(Animation=""), no_anim={"boire"}) == []
    assert kinds(full_word(), media=MEDIA - {"boire.webp"}) == ["anim"]


def test_protobuf_media_names():
    def entry(name):
        b = name.encode()
        inner = bytes([0x0A, len(b)]) + b + bytes([0x10, 5])
        return bytes([0x0A, len(inner)]) + inner
    assert wc._media_names_protobuf(entry("x.mp3") + entry("y.webp")) == ["x.mp3", "y.webp"]


def test_pronunciation_heard_as_something_else():
    pron = {"a.mp3": (True, "boire"), "b.mp3": (False, "voir")}
    probs = wc.check_word(full_word(), set(MEDIA), set(), pron)
    assert [c for c, _ in probs] == ["pron"] and "voir" in probs[0][1]
    assert wc.check_word(full_word(), set(MEDIA), set(), {}) == []  # never heard: not judged


def test_derived_items_need_an_english_gloss():
    ok = ('<div class="lab">apparentés</div><div>d’abord <span class="gloss">— first, at first</span></div>'
          '<div>bel et bien <span class="gloss ai">— well and truly</span></div><span class="aib">AI</span>')
    assert kinds(full_word(Derived=ok)) == []
    assert kinds(full_word(Derived="")) == []  # no derived words at all: nothing to translate
    bad = ok + '<div>avec ceinture et bretelles</div><div>x <span class="gloss">— </span></div>'
    probs = wc.check_word(full_word(Derived=bad), set(MEDIA), set())
    assert [c for c, _ in probs] == ["derived"] and "2 個" in probs[0][1] and "avec ceinture et bretelles" in probs[0][1]
    assert wc.derived_without_gloss(bad) == ["avec ceinture et bretelles", "x —"]


def test_whitelisted_recording_passes_the_pron_check(tmp_path, monkeypatch):
    cache = tmp_path / "pron_check.json"
    cache.write_text(json.dumps({"words": {"boire": {"Audio2": {"file": "b.mp3", "heard": "voir", "ok": False}}}}), encoding="utf-8")
    wl = tmp_path / "pron_whitelist.json"
    monkeypatch.setattr(wc, "PRON_WHITELIST", wl)
    assert wc.pron_verdicts(cache)["b.mp3"] == (False, "voir")
    wl.write_text(json.dumps({"files": {"b.mp3": {"word": "boire", "reason": "test"}}}), encoding="utf-8")
    assert wc.pron_verdicts(cache)["b.mp3"] == (True, "voir")
    assert not wc.check_word(full_word(), set(MEDIA), set(), wc.pron_verdicts(cache))


def test_every_whitelisted_file_has_a_reason():
    for f, v in wc.pron_whitelist().items():
        assert v.get("reason") and v.get("word"), f


FOUR = ("masculin singulier : <b>bon</b> · masculin pluriel : <b>bons</b> · "
        "féminin singulier : <b>bonne</b> · féminin pluriel : <b>bonnes</b>")


def test_forms_must_be_complete_for_the_pos():
    # owner 12/22「formes 形容詞變化都要完整」
    assert kinds(full_word(Conjugation="")) == ["forms"]  # verb without conjugation
    assert kinds(full_word(POS="adjectif", Conjugation="", Forms=FOUR)) == []
    assert kinds(full_word(POS="adjectif", Conjugation="", Forms="pluriel : <b>bons</b>")) == ["forms"]
    assert kinds(full_word(POS="déterminant", Conjugation="", Forms=FOUR)) == []
    assert kinds(full_word(POS="nom · masculin", Conjugation="", Forms="singulier : <b>fil</b> · pluriel : <b>fils</b>")) == []
    assert kinds(full_word(POS="nom · masculin", Conjugation="", Forms="pluriel : <b>fils</b>")) == ["forms"]
    assert kinds(full_word(POS="nom · masculin", Conjugation="", Forms="pluriel : <b>gens</b> · toujours au pluriel")) == []
    assert kinds(full_word(POS="numéral", Conjugation="", Forms="singulier : <b>million</b> · pluriel : <b>millions</b>")) == []
    assert kinds(full_word(POS="adverbe", Conjugation="", Forms="invariable")) == []
    assert kinds(full_word(POS="pronom", Conjugation="", Forms="")) == ["forms"]
