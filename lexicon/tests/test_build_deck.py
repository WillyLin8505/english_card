"""lexicon/tools/deck/build_deck.py (card #1646): stable GUIDs, licence filter, unchanged notes keep mod,
release.py reads the deck."""
import importlib.util
import sqlite3
import sys
import zipfile
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "tools" / "deck"
sys.path.insert(0, str(TOOLS))


def _load(name, file):
    spec = importlib.util.spec_from_file_location(name, TOOLS / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


bd = _load("deck_build", "build_deck.py")
release = _load("deck_release_for_build", "release.py")


def test_guid_formula_is_frozen():
    # a released GUID must never change: this is sha1("fr\x1fmaison\x1fnoun\x1f1")[:20]
    assert bd.note_guid("maison", "noun", 1) == "52e93d15936436717aba"
    assert bd.note_guid("maison", "noun", 2) != bd.note_guid("maison", "noun", 1)
    assert bd.note_guid("bien", "adv") != bd.note_guid("bien", "adj")


def test_audio_licence_filter():
    ok = bd.audio_license_ok
    assert ok({"license": "CC BY-SA 4.0", "speaker": "X"})
    assert ok({"license": "CC BY 2.0 fr", "source_page": "https://commons.wikimedia.org/wiki/File:a.ogg"})
    assert ok({"license": "CC0"}) and ok({"license": "Public domain"})
    assert ok({"license": "Azure Speech 合成語音"})
    assert not ok({"license": None, "speaker": "X"})
    assert not ok({"license": "", "speaker": "X"})
    assert not ok({"license": "CC BY-NC 4.0", "speaker": "X"})   # non-commercial: never in the paid deck
    assert not ok({"license": "CC BY-SA 3.0"})                    # nobody to credit


def test_speaker_name_cleanup():
    assert bd.speaker_name({"speaker": "Speaker: GrandCelinien Recorder: GrandCelinien"}) == "GrandCelinien"
    assert bd.speaker_name({"speaker": "No machine-readable author provided. Labé assumed (based on copyright claims)."}) == "Labé"
    assert bd.speaker_name({"speaker": "Vion Nicolas"}) == "Vion Nicolas"


def _note(lemma, word_text):
    v = {f: "" for f in bd.FIELDS}
    v.update(Word=word_text, Rank="1", Level="A1")
    return {"lemma": lemma, "pos": "noun", "sense": 1, "guid": bd.note_guid(lemma, "noun"), "level": "A1", "values": v}


def _mods(path):
    with zipfile.ZipFile(path) as z:
        raw = z.read("collection.anki2")
    db = path.with_suffix(".sqlite")
    db.write_bytes(raw)
    con = sqlite3.connect(db)
    rows = dict(con.execute("select guid, mod from notes"))
    con.close()
    return rows


def test_unchanged_notes_keep_mod_and_ids(tmp_path):
    a, b = _note("maison", "maison"), _note("eau", "eau")
    m1 = bd.write_apkg(tmp_path / "v1.apkg", [a, b], {}, 1000, "d", {})
    b2 = _note("eau", "eau!")  # content changed
    m2 = bd.write_apkg(tmp_path / "v2.apkg", [a, b2], m1, 2000, "d", {})
    mods = _mods(tmp_path / "v2.apkg")
    assert mods[a["guid"]] == 1000 and mods[b["guid"]] == 2000
    assert m2["notes"][a["guid"]]["nid"] == m1["notes"][a["guid"]]["nid"]
    assert m2["notes"][b["guid"]]["status"] == "changed" and m2["notes"][a["guid"]]["status"] == "same"
    assert m2["model_mod"] == 1000  # templates unchanged → note type keeps its mod
    deck = release.read_deck(tmp_path / "v2.apkg")
    assert set(deck["notes"]) == {a["guid"], b["guid"]}


def test_changelog_counts(tmp_path):
    a, b = _note("maison", "maison"), _note("eau", "eau")
    m1 = bd.write_apkg(tmp_path / "v1.apkg", [a], {}, 1000, "d", {})
    m2 = bd.write_apkg(tmp_path / "v2.apkg", [a, b], m1, 2000, "d", {})
    text = bd.changelog(m1, m2, [a, b], "v2027.01")
    assert "新增 1 字" in text and "eau" in text and "其餘 1 字" in text


def test_main_pos_uses_frequency_per_part_of_speech():
    defs = [{"pos": "noun", "sense_key": "a"}, {"pos": "verb", "sense_key": "b"}]
    assert bd.main_pos("devoir", defs, {"devoir": {"noun": 10.0, "verb": 900.0}}) == "verb"
    assert bd.main_pos("xyz", defs, {}) == "noun"  # no frequency → first definition
    assert bd.POS_FIX["peu"] == "adv"
