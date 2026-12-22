"""Push lexicon/tools/anki_templates/french_top_a (front.html, back.html, style.css) into the owner's Anki note type
"French Top (layout A)" (owner 12/22: card layout fixes go through this, never by hand in Anki).

    .ankienv\\Scripts\\python.exe lexicon/tools/deck/apply_template.py [--dry-run]

Refuses while Anki runs; backs up collection.anki2 first; changes only the note type's CSS and the two templates.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

NOTETYPE = "French Top (layout A)"
TDIR = Path(__file__).resolve().parents[1] / "anki_templates" / "french_top_a"


def main(argv=None) -> int:
    dry = "--dry-run" in (argv or sys.argv[1:])
    real = Path(os.environ["APPDATA"]) / "Anki2" / "User 1" / "collection.anki2"
    front = (TDIR / "front.html").read_text(encoding="utf-8")
    back = (TDIR / "back.html").read_text(encoding="utf-8")
    css = (TDIR / "style.css").read_text(encoding="utf-8")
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
        if not m or len(m["tmpls"]) != 1:
            print("note type not found or has more than one card template", file=sys.stderr)
            return 2
        t = m["tmpls"][0]
        changed = {"css": m["css"] != css, "front": t["qfmt"] != front, "back": t["afmt"] != back}
        print("changes:", {k: v for k, v in changed.items() if v} or "none")
        if not dry and any(changed.values()):
            m["css"], t["qfmt"], t["afmt"] = css, front, back
            col.models.update_dict(m)
            print("note type updated")
    finally:
        col.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
