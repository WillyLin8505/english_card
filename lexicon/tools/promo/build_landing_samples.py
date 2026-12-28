"""Demo cards for the deck landing page (docs/deck_landing, board card #1681).

Copies a few real notes out of a built .apkg into docs/deck_landing/samples/ so the page can show a
working card (both word recordings, 10 examples with audio, synonyms, etymology ...) and the mascot's
animations. Run again after a new deck build or when the mascot changes:

    python lexicon/tools/promo/build_landing_samples.py --anki-collection "<Anki2>/User 1/collection.anki2"
        --anki-media "<Anki2>/User 1/collection.media" [--apkg <deck.apkg> for the card CSS] --anim-dir <dir with .webp>
        --anim-map <guid_animation.json> [--audio2 <audio2_by_guid.json> --audio2-media <dir>]
        [--words manger,porter,lire] [--gallery manger,aimer,...] [--mascot hamster]

Writes samples/cards.js (window.DECK_SAMPLES), samples/card.css (the note type's CSS without its page
background rules), samples/audio/*.mp3 and mascots/<mascot>/*.webp. The page itself reads which mascot and
which words to show from config/site.js, so this script only has to supply the files.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sqlite3
import tempfile
import unicodedata
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LANDING = ROOT / "docs" / "deck_landing"
SOUND = re.compile(r"\[sound:([^\]]+)\]")
AUDIO_SRC = re.compile(r'<audio[^>]*src="([^"]+)"[^>]*></audio>')
EXAMPLE = re.compile(r'<div class="ex"><div class="fr">(.*?)</div><div class="tr">(.*?)</div></div>', re.S)


def ascii_name(word: str) -> str:
    """écouter → ecouter: plain file names, so no server has to decode %C3%A9 in the path."""
    return unicodedata.normalize("NFKD", word).encode("ascii", "ignore").decode() or "x"


def clean_css(css: str) -> str:
    """The deck CSS paints html/body; on the landing page only the card may be painted."""
    css = re.sub(r"html,body\{[^}]*\}", "", css)
    css = re.sub(r"\.nightMode[^{]*\{[^}]*\}", "", css)
    return css


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apkg", help="a built deck (also gives the card CSS); or use --anki-collection")
    ap.add_argument("--anki-collection", help="the owner's Anki collection.anki2 (copied to a temp folder, only read)")
    ap.add_argument("--anki-media", help="its collection.media folder (only read)")
    ap.add_argument("--notetype", default="French Top (layout A)")
    ap.add_argument("--anim-dir", required=True)
    ap.add_argument("--anim-map", required=True)
    ap.add_argument("--audio2")
    ap.add_argument("--audio2-media")
    ap.add_argument("--words", default="manger,porter,lire")
    ap.add_argument("--gallery", default="manger,aimer,porter,lire,ouvrir,écouter,soleil,chercher,courir,fraise,heureux,acheter")
    ap.add_argument("--mascot", default="hamster")
    a = ap.parse_args()

    words = [w for w in a.words.split(",") if w]
    gallery = [w for w in a.gallery.split(",") if w]
    anim = {x["lemma"]: x["media"] for x in json.loads(Path(a.anim_map).read_text(encoding="utf-8"))}
    audio2 = json.loads(Path(a.audio2).read_text(encoding="utf-8")) if a.audio2 else {}

    out_samples = LANDING / "samples"
    out_audio = out_samples / "audio"
    out_mascot = LANDING / "mascots" / a.mascot
    for d in (out_audio, out_mascot):
        d.mkdir(parents=True, exist_ok=True)

    if not (a.apkg or a.anki_collection):
        raise SystemExit("give --apkg or --anki-collection")
    z = zipfile.ZipFile(a.apkg) if a.apkg else None
    by_name = {v: k for k, v in json.loads(z.read("media")).items()} if z else {}
    notes = []      # (guid, {field: value})
    css = None
    with tempfile.TemporaryDirectory() as tmp:
        if a.anki_collection:
            # Never open the live file: Anki may hold it. A copy, opened read-only.
            shutil.copy(a.anki_collection, Path(tmp) / "col.anki2")
            db = sqlite3.connect(f"file:{(Path(tmp) / 'col.anki2').as_posix()}?mode=ro", uri=True)
            db.create_collation("unicase", lambda x, y: (x.lower() > y.lower()) - (x.lower() < y.lower()))  # Anki's own
            ntid = db.execute("select id from notetypes where name = ?", (a.notetype,)).fetchone()[0]
            names = [r[0] for r in db.execute("select name from fields where ntid = ? order by ord", (ntid,))]
            notes = [(g, dict(zip(names, fl.split("\x1f"))))
                     for g, fl in db.execute("select guid, flds from notes where mid = ?", (ntid,))]
            db.close()
        if z:
            col = "collection.anki21" if "collection.anki21" in z.namelist() else "collection.anki2"
            z.extract(col, tmp)
            db = sqlite3.connect(Path(tmp) / col)
            models = json.loads(db.execute("select models from col").fetchone()[0])
            model = next(m for m in models.values() if m["name"] == a.notetype)
            css = clean_css(model["css"])
            if not notes:
                notes = [(g, dict(zip([x["name"] for x in model["flds"]], fl.split("\x1f"))))
                         for g, fl in db.execute("select guid, flds from notes where mid = ?", (int(model["id"]),))]
            db.close()

    def copy_audio(name: str) -> str:
        if (out_audio / name).exists():
            return "samples/audio/" + name
        if a.anki_media and (Path(a.anki_media) / name).exists():
            shutil.copy(Path(a.anki_media) / name, out_audio / name)
        elif name in by_name:
            (out_audio / name).write_bytes(z.read(by_name[name]))
        elif a.audio2_media and (Path(a.audio2_media) / name).exists():
            shutil.copy(Path(a.audio2_media) / name, out_audio / name)
        else:
            raise SystemExit(f"audio file not found: {name}")
        return "samples/audio/" + name

    cards = []
    for guid, f in notes:
        if f.get("Word") not in words:
            continue
        audios = [copy_audio(m) for m in SOUND.findall(f.get("Audio", "") + f.get("Audio2", ""))]
        if "Audio2" not in f and guid in audio2:   # older decks without the Audio2 field
            audios += [copy_audio(m) for m in SOUND.findall(audio2[guid]["Audio2"])]
        examples = []
        for fr, tr in EXAMPLE.findall(f.get("Examples", "")):
            src = AUDIO_SRC.search(fr)
            examples.append({"fr": AUDIO_SRC.sub("", fr).strip(), "tr": tr,
                             "audio": copy_audio(src.group(1)) if src else ""})
        cards.append({
            "word": f["Word"], "article": f.get("Article", ""), "pos": f.get("POS", ""), "ipa": f.get("IPA", ""),
            "rank": f.get("Rank", ""), "audio": audios, "meaning": f.get("Meaning", ""),
            "english": f.get("English", ""), "french": f.get("French", ""), "examples": examples,
            "conjugation": f.get("Conjugation", ""), "forms": f.get("Forms", ""), "synonyms": f.get("Synonyms", ""),
            "antonyms": f.get("Antonyms", ""), "homophones": f.get("Homophones", ""),
            "derived": f.get("Derived", ""), "etymology": f.get("Etymology", ""),
        })
    cards.sort(key=lambda c: words.index(c["word"]))

    for w in dict.fromkeys(words + gallery):
        if w not in anim:
            raise SystemExit(f"no animation for {w}")
        shutil.copy(Path(a.anim_dir) / anim[w], out_mascot / f"{ascii_name(w)}.webp")

    if css is not None:   # without --apkg the CSS from the last run stays
        (out_samples / "card.css").write_text(css, encoding="utf-8")
    (out_samples / "cards.js").write_text(
        "// Generated by lexicon/tools/promo/build_landing_samples.py — real notes from the deck.\n"
        "window.DECK_SAMPLES = " + json.dumps(cards, ensure_ascii=False, indent=1) + ";\n", encoding="utf-8")
    print(f"{len(cards)} cards, {len(list(out_audio.iterdir()))} audio files, mascot files in {out_mascot}")


if __name__ == "__main__":
    main()
