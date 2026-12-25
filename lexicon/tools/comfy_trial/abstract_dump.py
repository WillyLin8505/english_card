"""Dump the French Top notes (guid, word, POS, meaning, Animation state) from a COPY of the owner's Anki (read only),
for the abstract-word static-picture plan (card #1717). Writes out2/abstract_plan/notes_dump.json."""
import json, shutil, sqlite3, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'deck'))
import word_check as W

def main():
    out = HERE / 'out2' / 'abstract_plan'
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        db = Path(t) / 'c.anki2'
        shutil.copy(W.owner_collection(), db)
        for ext in ('-wal', '-shm'):
            p = Path(str(W.owner_collection()) + ext)
            if p.exists():
                shutil.copy(p, str(db) + ext)
        con = sqlite3.connect(db)
        con.create_collation('unicase', lambda a, b: (a.lower() > b.lower()) - (a.lower() < b.lower()))
        ntid = W.notetype_id(con)
        names = W.field_names(con, ntid)
        rows = con.execute('select guid, flds from notes where mid=?', (ntid,)).fetchall()
        con.close()
    no_anim, reasons = W.no_anim_words(), W.anim_reasons()
    res = []
    for guid, flds in rows:
        f = dict(zip(names, flds.split('\x1f')))
        w = W.TAG.sub('', f.get('Word', '')).strip()
        a = f.get('Animation', '')
        src = W.SRC.findall(a)
        state = ('marked' if 'anim-fail' in a else 'have') if src else ('no_list' if w.lower() in no_anim else 'none')
        res.append({'guid': guid, 'word': w, 'rank': W.text(f.get('Rank', '')), 'pos': W.text(f.get('POS', ''))[:40],
                    'en': W.text(f.get('English', ''))[:80], 'zh': W.text(f.get('Meaning', ''))[:60], 'state': state,
                    'media': src[0] if src else None, 'fail_why': reasons.get(w.lower())})
    json.dump({'fields': names, 'notes': res}, open(out / 'notes_dump.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    from collections import Counter
    print(len(res), Counter(r['state'] for r in res), names)

main()
