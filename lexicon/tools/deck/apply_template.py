"""Push lexicon/tools/anki_templates/french_top_a into the owner's Anki note type "French Top (layout A)"
(owner 12/22: card layout fixes go through this, never by hand in Anki).

Layout of the folder:
    style.css                 shared CSS
    templates.json            [{"dir": ..., "name": ...}, ...] — one card type per entry, in order
    <dir>/front.html, back.html

Card types are matched by position: the n-th entry updates the note type's n-th template (renaming it if needed),
entries beyond the existing templates are added (Anki then generates the new cards for every note; this script moves
them into the deck the note's other cards are in). Templates are never deleted here.

    .ankienv\\Scripts\\python.exe lexicon/tools/deck/apply_template.py [--dry-run]

Refuses while Anki runs; backs up collection.anki2 first.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

NOTETYPE = "French Top (layout A)"
TDIR = Path(__file__).resolve().parents[1] / "anki_templates" / "french_top_a"


def load_templates() -> list[dict]:
    out = []
    for e in json.loads((TDIR / "templates.json").read_text(encoding="utf-8")):
        d = TDIR / e["dir"]
        out.append({"name": e["name"], "qfmt": (d / "front.html").read_text(encoding="utf-8"),
                    "afmt": (d / "back.html").read_text(encoding="utf-8")})
    return out


def main(argv=None) -> int:
    dry = "--dry-run" in (argv or sys.argv[1:])
    real = Path(os.environ["APPDATA"]) / "Anki2" / "User 1" / "collection.anki2"
    css = (TDIR / "style.css").read_text(encoding="utf-8")
    wanted = load_templates()
    if "anki.exe" in subprocess.run(["tasklist", "/FI", "IMAGENAME eq anki.exe"], capture_output=True, text=True).stdout.lower():
        print("Anki is running — close it first", file=sys.stderr)
        return 2
    from anki.collection import Collection
    if not dry:
        bak = Path(str(real) + f".before-template-{time.strftime('%Y%m%d-%H%M')}")
        shutil.copy2(real, bak)
        print("backup", bak)
    col = Collection(str(real))
    try:
        m = col.models.by_name(NOTETYPE)
        if not m:
            print("note type not found", file=sys.stderr)
            return 2
        if len(m["tmpls"]) > len(wanted):
            print(f"note type has {len(m['tmpls'])} templates but templates.json lists {len(wanted)}; not deleting", file=sys.stderr)
            return 2
        nids = col.find_notes(f'"note:{NOTETYPE}"')
        cards_before = len(col.find_cards(f'"note:{NOTETYPE}"'))
        changes = {"css": m["css"] != css}
        for i, w in enumerate(wanted):
            if i < len(m["tmpls"]):
                t = m["tmpls"][i]
                diff = [k for k in ("name", "qfmt", "afmt") if t[k] != w[k]]
                if diff:
                    changes[f"template {i + 1} ({w['name']})"] = diff
            else:
                changes[f"template {i + 1} ({w['name']})"] = ["new"]
        print("changes:", {k: v for k, v in changes.items() if v} or "none")
        if dry or not any(changes.values()):
            return 0
        m["css"] = css
        for i, w in enumerate(wanted):
            if i < len(m["tmpls"]):
                m["tmpls"][i].update(w)
            else:
                t = col.models.new_template(w["name"])
                t["qfmt"], t["afmt"] = w["qfmt"], w["afmt"]
                col.models.add_template(m, t)
        col.models.update_dict(m)
        print("note type updated")
        # new cards go to the deck of the note's other cards (owner 12/16: everything in 5法文)
        moved = Counter()
        for nid in nids:
            cards = col.get_note(nid).cards()
            home = Counter(c.did for c in cards if c.ord == 0).most_common(1)
            if not home:
                continue
            did = home[0][0]
            stray = [c.id for c in cards if c.did != did]
            if stray:
                col.set_deck(stray, did)
                moved[col.decks.name(did)] += len(stray)
        cards_after = len(col.find_cards(f'"note:{NOTETYPE}"'))
        print(f"cards {cards_before} → {cards_after}; moved into note's deck: {dict(moved) or 0}")
        print("per template:", Counter(col.get_card(cid).ord for cid in col.find_cards(f'"note:{NOTETYPE}"')))
    finally:
        col.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
