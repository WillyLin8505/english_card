"""Import a delivery folder into the owner's Anki — the one fixed import script (owner 12/22, card #1692 item 3).

Manager used to hand-write a new import script for every delivery (4 near-copies on 12/15–16). From now on every
side session delivers a folder in this format and Manager runs this script; nothing else writes the owner's Anki.

Delivery folder contents (any subset):
  guid_animation.json   [{guid, lemma, Animation, media?, replaces?}]      set the Animation field
  guid_fields.json      {guid: {Field: value, ...}}                        set any fields by GUID
  notes_*.json          [{guid, fields: {Field: value, ...}, lemma}]       create notes that do not exist yet
                                                                           (existing GUIDs are updated instead)
  clear.json            [{guid, lemma, why, removes?}]                     empty the Animation field
  media/                files to copy into collection.media (never overwrites an existing file)

    python lexicon/tools/deck/import_delivery.py <folder> [--deck 5法文] [--dry-run] [--no-check]

Steps: refuse while Anki runs → back up collection.anki2 → apply → copy media → compare card / revlog counts →
run word_check on the collection → print a one-paragraph summary. Run it with the Anki venv
(scratchpad ankienv314) or any Python that has the `anki` package.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

NOTETYPE = "French Top (layout A)"
HERE = Path(__file__).resolve().parent


def owner_collection() -> Path:
    return Path(os.environ["APPDATA"]) / "Anki2" / "User 1" / "collection.anki2"


def anki_running() -> bool:
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq anki.exe"], capture_output=True, text=True).stdout
    return "anki.exe" in out.lower()


def load(folder: Path, name: str, default):
    p = folder / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder")
    ap.add_argument("--deck", default="5法文", help="deck for new notes (owner 12/16: all French cards live here)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-check", action="store_true", help="skip word_check afterwards")
    a = ap.parse_args(argv)
    folder = Path(a.folder)
    if not folder.is_dir():
        print(f"not a folder: {folder}", file=sys.stderr)
        return 2
    anim = load(folder, "guid_animation.json", [])
    fields = load(folder, "guid_fields.json", {})
    clear = load(folder, "clear.json", [])
    new_notes = []
    for p in sorted(folder.glob("notes_*.json")):
        new_notes += json.loads(p.read_text(encoding="utf-8"))
    media_dir = folder / "media"
    media_files = sorted(os.listdir(media_dir)) if media_dir.is_dir() else []
    print(f"delivery: animation {len(anim)}, field sets {len(fields)}, clear {len(clear)}, new notes {len(new_notes)}, media {len(media_files)}")

    # merge everything into one {guid: {Field: value}} map; a GUID may appear once only
    want: dict[str, dict[str, str]] = collections.defaultdict(dict)
    for r in anim:
        want[r["guid"]]["Animation"] = r["Animation"]
    # 12/22 bench pitfall: a redo that failed must not wipe an animation the card already has. A clear entry only
    # empties a note whose Animation is already empty, unless it says "force": true (owner-approved removal, #1679).
    soft_clear = set()
    for r in clear:
        if "Animation" in want.get(r["guid"], {}):
            print(f"GUID {r['guid']} ({r.get('lemma')}) is both replaced and cleared", file=sys.stderr)
            return 2
        want[r["guid"]]["Animation"] = ""
        if not r.get("force"):
            soft_clear.add(r["guid"])
    for g, fs in fields.items():
        want[g].update(fs)
    creates = {n["guid"]: n for n in new_notes}

    # media referenced by the new field values must exist in the delivery or already in collection.media
    real = owner_collection()
    mdir = real.parent / "collection.media"
    have = set(os.listdir(mdir)) if mdir.exists() else set()
    import re
    refs = set()
    for fs in list(want.values()) + [n["fields"] for n in new_notes]:
        for v in fs.values():
            refs |= set(re.findall(r'src="([^"]+)"', v)) | set(re.findall(r"\[sound:([^\]]+)\]", v))
    missing = sorted(r for r in refs if r not in have and r not in set(media_files))
    if missing:
        print(f"media missing ({len(missing)}): {missing[:10]}", file=sys.stderr)
        return 2
    if a.dry_run:
        print("dry run: nothing written")
        return 0
    if anki_running():
        print("Anki is running — close it first (CloseMainWindow, wait for exit)", file=sys.stderr)
        return 2

    from anki.collection import Collection  # noqa: E402  (Anki venv)

    stamp = time.strftime("%Y%m%d-%H%M")
    bak = Path(str(real) + f".before-{folder.name}-{stamp}")
    shutil.copy2(real, bak)
    print("backup", bak)
    col = Collection(str(real))
    try:
        cards0, rev0 = col.card_count(), col.db.scalar("select count() from revlog")
        model = col.models.by_name(NOTETYPE)
        if not model:
            print(f"note type {NOTETYPE} not found", file=sys.stderr)
            return 2
        names = [f["name"] for f in model["flds"]]
        c = collections.Counter()
        seen = set()
        for nid in col.find_notes(f'"note:{NOTETYPE}"'):
            n = col.get_note(nid)
            g = n.guid
            if g in creates:  # delivered as new but already exists → update its fields
                want[g].update(creates[g]["fields"])
                creates.pop(g)
                c["exists_updated"] += 1
            if g not in want:
                continue
            seen.add(g)
            changed = False
            for k, v in want[g].items():
                if k not in names:
                    print(f"unknown field {k}", file=sys.stderr)
                    return 2
                if k == "Animation" and v == "" and g in soft_clear and n[k].strip():
                    c["kept_existing_animation"] += 1
                    continue
                if n[k] != v:
                    n[k] = v
                    changed = True
            if changed:
                col.update_note(n)
                c["updated"] += 1
            else:
                c["same"] += 1
        not_found = [g for g in want if g not in seen]
        if not_found:
            print(f"WARNING: {len(not_found)} guid(s) not in the deck (lemma used as guid? must be frt+sha1(lemma)[:12])",
                  file=sys.stderr)
        did = col.decks.id(a.deck)
        for g, spec in creates.items():
            n = col.new_note(model)
            n.guid = g
            for k, v in spec["fields"].items():
                if k not in names:
                    print(f"unknown field {k}", file=sys.stderr)
                    return 2
                n[k] = v
            col.add_note(n, did)
            c["created"] += 1
        cards1, rev1 = col.card_count(), col.db.scalar("select count() from revlog")
    finally:
        col.close()
    added = 0
    for f in media_files:
        dst = mdir / f
        if not dst.exists():
            shutil.copy2(media_dir / f, dst)
            added += 1
    print(f"result: {dict(c)} | guid not found: {len(not_found)} {not_found[:5]} | media added {added}")
    print(f"cards {cards0} → {cards1}, revlog {rev0} → {rev1}" + ("  (revlog changed!)" if rev0 != rev1 else ""))
    if not a.no_check:
        r = subprocess.run([sys.executable, str(HERE / "word_check.py"), "--quiet", "--report",
                            str(folder / "word_check_after.json")], capture_output=True, text=True)
        try:
            rep = json.loads((folder / "word_check_after.json").read_text(encoding="utf-8"))
            print("word_check:", rep["pass"], "/", rep["notes"], "pass;", rep["rates"])
        except Exception as e:  # noqa: BLE001
            print("word_check failed:", e, r.stderr[-300:])
    return 0


if __name__ == "__main__":
    sys.exit(main())
