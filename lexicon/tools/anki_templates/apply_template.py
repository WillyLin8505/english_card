"""Apply a template folder (front.html / back.html / style.css) to one note type of an Anki collection.

Only the card template text and CSS change: no field, card type or note is touched, so the change needs no
one-way sync and keeps every review schedule (card #1639, lexicon/docs/research/anki_template_review.md).

Run with an interpreter that has the `anki` package (an ankivenv):
  python apply_template.py --collection COPY.anki2 --notetype "French Top (layout A)" \
      --dir french_top_a --preview OUTDIR              # try on a copy and write preview pages
  python apply_template.py --collection REAL.anki2 ... --apply   # real collection: Anki must be closed,
                                                                 # a backup is written next to it first
"""
from __future__ import annotations

import argparse
import html
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path


def anki_running() -> bool:
    try:
        out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq Anki.exe"], capture_output=True, text=True).stdout
    except OSError:
        return True
    return "Anki.exe" in out


def preview_page(title: str, body: str, css: str, media: Path, out: Path, night: bool) -> str:
    body = re.sub(r"\[anki:play:[qa]:\d+\]", '<span style="display:inline-block;width:30px;height:30px;'
                  'border-radius:50%;background:#3d68a8;color:#fff;text-align:center;line-height:30px">▶</span>', body)
    cls = "card card1" + (" nightMode night_mode" if night else "")
    for ref in set(re.findall(r'src="([^"/:]+)"', body)):  # copy referenced media next to the page
        src = media / html.unescape(ref)
        if src.exists() and not (out / src.name).exists():
            shutil.copy2(src, out / src.name)
    return (f'<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,'
            f'initial-scale=1"><title>{html.escape(title)}</title><style>{css}</style></head>'
            f'<body class="{cls}">{body}</body></html>')


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--collection", required=True)
    ap.add_argument("--notetype", required=True)
    ap.add_argument("--dir", required=True, help="folder with front.html, back.html, style.css")
    ap.add_argument("--template-index", type=int, default=0)
    ap.add_argument("--preview", help="write preview pages for a few notes here")
    ap.add_argument("--words", default="", help="comma list of first-field values to preview")
    ap.add_argument("--key-field", default="Word", help="field the --words values are matched against")
    ap.add_argument("--media", help="media folder for previews (default: the collection's own)")
    ap.add_argument("--apply", action="store_true", help="needed when the collection is the real one")
    a = ap.parse_args()

    col_path = Path(a.collection)
    real = "Anki2" in str(col_path) and "Temp" not in str(col_path)
    if real:
        if not a.apply:
            print("refusing: this looks like the real collection; pass --apply"); return 2
        if anki_running():
            print("refusing: Anki is running; close it first"); return 3
        backup = col_path.with_name(col_path.name + ".before-template-" + time.strftime("%Y%m%d-%H%M%S"))
        shutil.copy2(col_path, backup)
        print("backup:", backup)

    tdir = Path(a.dir)
    front = (tdir / "front.html").read_text(encoding="utf-8").strip()
    back = (tdir / "back.html").read_text(encoding="utf-8").strip()
    css = (tdir / "style.css").read_text(encoding="utf-8")

    from anki.collection import Collection
    col = Collection(str(col_path))
    try:
        nt = col.models.by_name(a.notetype)
        if not nt:
            print("no such note type:", a.notetype); return 4
        fields_before = [f["name"] for f in nt["flds"]]
        tmpl_names = [t["name"] for t in nt["tmpls"]]
        t = nt["tmpls"][a.template_index]
        t["qfmt"], t["afmt"], nt["css"] = front, back, css
        col.models.update_dict(nt)
        nt2 = col.models.by_name(a.notetype)
        assert [f["name"] for f in nt2["flds"]] == fields_before, "fields changed"
        assert [t["name"] for t in nt2["tmpls"]] == tmpl_names, "card types changed"
        t2 = nt2["tmpls"][a.template_index]
        assert t2["qfmt"] == front and t2["afmt"] == back and nt2["css"] == css, "read-back differs"
        print(f"updated '{a.notetype}': {len(fields_before)} fields, card types {tmpl_names} unchanged; read-back ok")

        if a.preview:
            out = Path(a.preview); out.mkdir(parents=True, exist_ok=True)
            media = Path(a.media or col.media.dir())
            nids = []
            for w in [x for x in a.words.split(",") if x]:
                nids += col.find_notes(f'"note:{a.notetype}" "{a.key_field}:{w}"')[:1]
            if not nids:
                nids = col.find_notes(f'"note:{a.notetype}"')[:3]
            links = []
            for nid in nids:
                card = col.get_note(nid).cards()[a.template_index]
                q, ans = card.question(), card.answer()
                name = re.sub(r"\W+", "_", col.get_note(nid)[a.key_field]) or str(nid)
                for night in (False, True):
                    suffix = "_night" if night else ""
                    for side, body in (("front", q), ("back", ans)):
                        p = out / f"{name}_{side}{suffix}.html"
                        p.write_text(preview_page(name, body, css, media, out, night), encoding="utf-8")
                        links.append(p.name)
            (out / "index.html").write_text("<meta charset=utf-8>" + "".join(
                f'<div><a href="{l}">{l}</a></div>' for l in links), encoding="utf-8")
            print("preview:", out / "index.html")
    finally:
        col.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
